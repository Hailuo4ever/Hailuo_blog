"""Read-only GitHub Actions client. Fine-grained PAT: Actions + Contents read on both repos."""
from datetime import datetime, timezone
import hashlib
import http.client
import json
from pathlib import Path
import re
import time
from urllib.error import HTTPError
from urllib.parse import urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

REPOS = {
    "blog": ("Hailuo4ever/Hailuo_blog", "master"),
    "profile": ("Hailuo4ever/Hailuo_Profile", "main"),
}
MAX_BYTES = 256 * 1024 * 1024
MAX_JSON = 8 * 1024 * 1024
TIMEOUT = 40


class _Redirects(HTTPRedirectHandler):
    """Only the ZIP endpoint may redirect. Never pass API credentials to a signed download URL."""

    def __init__(self, download):
        self.download = download

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        url = urlsplit(newurl)
        if not self.download or url.scheme != "https" or not url.hostname or url.username is not None:
            raise RuntimeError("拒绝不安全或非预期的 GitHub 重定向。")
        return Request(newurl, headers={"User-Agent": "hailuo-ecs"})


def _repo(site):
    if site not in REPOS:
        raise RuntimeError("未知站点。")
    return REPOS[site]


def _id(value):
    return type(value) is int and value > 0


def _metadata(info):
    if not _id(info["artifact_id"]) or not _id(info["run_id"]):
        raise RuntimeError("GitHub 构建或产物编号无效。")
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", info.get("digest") or ""):
        raise RuntimeError("GitHub 未提供有效的产物 SHA256，停止下载。")
    if not _id(info["size_in_bytes"]) or info["size_in_bytes"] > MAX_BYTES:
        raise RuntimeError("GitHub 产物大小无效或超过 256 MiB。")


class Source:
    def __init__(self, token: str):
        self._token = token.strip()
        if not self._token or not self._token.isascii() or not self._token.isprintable():
            raise RuntimeError("请检查 GitHub 只读令牌。")

    def _open(self, site, path, download=False):
        repo, _ = _repo(site)
        request = Request(f"https://api.github.com/repos/{repo}/{path}", headers={
            "User-Agent": "hailuo-ecs",
            "Accept": "application/vnd.github+json",
            "X-GitHub-Api-Version": "2026-03-10",
        })
        request.add_unredirected_header("Authorization", "Bearer " + self._token)
        try:
            return build_opener(_Redirects(download)).open(request, timeout=TIMEOUT)
        except HTTPError as error:
            error.close()
            hint = {
                401: "请检查令牌是否已失效。",
                403: "请检查令牌权限和 API 调用额度。",
                404: "请检查分支、工作流、仓库授权和产物是否存在。",
                410: "产物可能已过期，请重新运行构建。",
                429: "API 请求过多，请稍后重试。",
            }.get(error.code, "请稍后重试。")
            raise RuntimeError(f"GitHub HTTP {error.code}。{hint}") from None
        except (OSError, ValueError, http.client.HTTPException):
            raise RuntimeError("连接 GitHub 失败，请检查网络、代理、证书和 DNS。") from None

    def _json(self, site, path):
        try:
            with self._open(site, path) as response:
                data = response.read(MAX_JSON + 1)
            if len(data) <= MAX_JSON:
                value = json.loads(data)
                if isinstance(value, dict):
                    return value
        except (OSError, ValueError, http.client.HTTPException):
            pass
        raise RuntimeError("读取 GitHub API 响应失败。")

    def head(self, site: str) -> str:
        repo, branch = _repo(site)
        data = self._json(site, f"branches/{branch}")
        sha = (data.get("commit") or {}).get("sha")
        if data.get("name") != branch or not re.fullmatch("[0-9a-f]{40}", sha or ""):
            raise RuntimeError(f"{repo} 正式分支信息异常。")
        return sha

    def latest(self, site: str) -> dict | None:
        repo, branch = _repo(site)
        sha = self.head(site)
        query = urlencode(dict(branch=branch, head_sha=sha, status="success", per_page=100))
        result = self._json(site, "actions/workflows/build.yml/runs?" + query)
        runs = result.get("workflow_runs")
        if not isinstance(runs, list):
            raise RuntimeError("GitHub 工作流列表异常。")
        for run in sorted(runs, key=lambda r: r.get("id", 0), reverse=True):
            if not (_id(run.get("id")) and run.get("head_branch") == branch and run.get("head_sha") == sha
                    and run.get("event") in ("push", "workflow_dispatch")
                    and run.get("status") == "completed" and run.get("conclusion") == "success"
                    and run.get("path", "").split("@")[0] == ".github/workflows/build.yml"
                    and all((run.get(key) or {}).get("full_name", "").lower() == repo.lower()
                            for key in ("repository", "head_repository"))):
                continue
            name = f"hailuo-{site}-{sha}"
            artifacts = self._json(site, f"actions/runs/{run['id']}/artifacts?name={name}&per_page=100")
            if not isinstance(artifacts.get("artifacts"), list):
                raise RuntimeError("GitHub 构建产物列表异常。")
            for item in sorted(artifacts["artifacts"], key=lambda a: a.get("id", 0), reverse=True):
                if item.get("name") != name or item.get("expired") is not False:
                    continue
                origin = item.get("workflow_run")
                if origin is not None and (
                        origin.get("id") != run["id"] or origin.get("head_sha") != sha
                        or origin.get("head_branch") != branch
                        or origin.get("head_repository_id") != origin.get("repository_id")):
                    continue
                try:
                    expires = datetime.fromisoformat(item["expires_at"])
                    if expires <= datetime.now(timezone.utc):
                        continue
                except (TypeError, KeyError, ValueError):
                    raise RuntimeError("无法确定 GitHub 产物过期时间。") from None
                info = dict(site=site, sha=sha, run_id=run["id"], artifact_id=item.get("id"),
                            size_in_bytes=item.get("size_in_bytes"), digest=item.get("digest"))
                _metadata(info)
                return info
        return None

    def download(self, site: str, info: dict, dest: Path) -> None:
        if info.get("site") != site:
            raise RuntimeError("站点和产物不匹配。")
        _metadata(info)
        if self.head(site) != info.get("sha"):
            raise RuntimeError("正式分支已有新提交，请在下一轮重新检查。")
        created = False
        try:
            with Path(dest).open("xb") as file:
                created = True
                with self._open(site, f"actions/artifacts/{info['artifact_id']}/zip", download=True) as response:
                    digest = hashlib.sha256()
                    remaining = info["size_in_bytes"]
                    deadline = time.monotonic() + 600
                    while chunk := response.read(min(1024 * 1024, remaining + 1)):
                        if time.monotonic() > deadline:
                            raise RuntimeError("下载 GitHub 构建产物超时。")
                        remaining -= len(chunk)
                        if remaining < 0:
                            raise RuntimeError("文件超过声明大小，已停止下载。")
                        digest.update(chunk)
                        file.write(chunk)
                    if remaining or info["digest"] != "sha256:" + digest.hexdigest():
                        raise RuntimeError("下载的 ZIP 大小或 SHA256 不匹配。")
            created = False
        except FileExistsError:
            raise RuntimeError("本地 ZIP 已存在，不会覆盖。") from None
        except (OSError, ValueError, http.client.HTTPException):
            raise RuntimeError("下载或写入 ZIP 失败，请检查网络和磁盘空间。") from None
        finally:
            if created:
                Path(dest).unlink(missing_ok=True)
