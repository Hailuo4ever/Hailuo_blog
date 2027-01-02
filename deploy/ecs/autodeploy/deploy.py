"""Publish static GitHub Actions artifacts from a trusted checkout on Debian 13."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from getpass import getpass
import json
import os
from pathlib import Path
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from uuid import uuid4

from github_source import Source, REPOS
from payload import check_references, check_site, unpack

ROOT = Path("/website")
TOKEN = Path.home() / ".config/hailuo-deploy/token"
VERSION = re.compile(r"[0-9]{8}-[0-9]{6}-[0-9a-f]{6}")
ICP = re.compile(r"[\u4e00-\u9fff]{1,4}ICP备[0-9]+号(?:-[0-9]+)?")


def footer(data, name, icp):
    if not icp or not name.endswith(".html"):
        return data
    link = f'<a href="https://beian.miit.gov.cn/" target="_blank" rel="noopener noreferrer">{icp}</a>'
    html = data.decode("utf-8")
    if "beian.miit.gov.cn" in html:
        if icp not in html:
            raise ValueError(f"{name} 已有其他备案信息，请先核对。")
        return data
    if name.startswith("blog/"):
        if 'http-equiv="refresh"' in html and 'id="copyright-year"' not in html:
            return data  # Astro 自动生成的跳转页
        marker = '<span id="copyright-year">'
        if marker not in html:
            raise ValueError(f"{name} 未找到博客页脚，请核对模板。")
        # 在版权行前添加一行，保留主题署名。
        i = html.rindex("<div ", 0, html.index(marker))
        html = html[:i] + f'<div style="margin:0.5rem auto">{link}</div>' + html[i:]
    else:
        if "</body>" not in html:
            raise ValueError(f"{name} 缺少 body 结束标签。")
        style = ("position:fixed;left:50%;transform:translateX(-50%);bottom:max(5px,env(safe-area-inset-bottom));"
                 "z-index:90;white-space:nowrap;font:12px/1.7 system-ui;color:white;background:#081628b8;"
                 "border-radius:4px;padding:0 8px")
        link = link.replace("<a ", f'<a style="{style}" ')
        html = html.replace("</body>", link + "\n</body>", 1)
    return html.encode("utf-8")


def configure():
    if not sys.stdin.isatty():
        raise ValueError("请在 VS Code 远程终端中交互输入令牌。")
    value = getpass("GitHub 只读令牌（粘贴后按回车，屏幕不会显示）：").strip()
    if not re.fullmatch(r"github_pat_[A-Za-z0-9_]+", value):
        raise ValueError("请使用 GitHub fine-grained personal access token。")
    TOKEN.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    if TOKEN.parent.is_symlink() or TOKEN.parent.stat().st_uid != os.getuid():
        raise ValueError("凭据目录必须属于当前用户，不能是软链接。")
    TOKEN.parent.chmod(0o700)
    with tempfile.NamedTemporaryFile(dir=TOKEN.parent, mode="w", delete=False) as f:
        f.write(value + "\n")
    Path(f.name).replace(TOKEN)
    print("令牌已保存在用户私有目录。下一步运行 python3 deploy.py plan 验证访问。")


def source():
    if (TOKEN.is_symlink() or not TOKEN.is_file() or TOKEN.stat().st_mode & 0o077
            or TOKEN.stat().st_uid != os.getuid()):
        raise ValueError("令牌缺失或权限不正确，请用 web 运行 python3 deploy.py configure。")
    return Source(TOKEN.read_text(encoding="ascii"))


@contextmanager
def lock(root):
    import fcntl
    with (root / ".hailuo-deploy.lock").open("a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("有部署正在运行，请稍后再试。") from None
        yield


def current(root):
    releases = root / "releases"
    link = root / "current"
    path = link.resolve(strict=True)
    if (releases.is_symlink() or not link.is_symlink() or not VERSION.fullmatch(path.name)
            or path.parent != releases or (path / "release.json").is_symlink()):
        raise ValueError("请检查 /website/current 及 releases 的目录结构。")
    for site in REPOS:
        if ((root / site).readlink() != Path("current") / site
                or (path / site).is_symlink() or not (path / site).is_dir()):
            raise ValueError(f"{site} 未按预期指向 current 下的目录。")
    data = json.loads((path / "release.json").read_text(encoding="utf-8"))
    if data["icp"] is not None and not ICP.fullmatch(data["icp"]):
        raise ValueError("请核对当前 release.json 里的备案号。")
    if not isinstance(data["references"], list) or not isinstance(data.setdefault("sources", {}), dict):
        raise ValueError("当前版本的资源清单或来源信息异常。")
    return path, data


def smoke(path, live):
    # Check the actual bytes served by Caddy. No redirects, DNS, proxies or public traffic.
    for host, site in (("hailuo4ever.com", "profile"), ("www.hailuo4ever.com", "profile"),
                       ("blog.hailuo4ever.com", "blog")):
        args = ["curl", "-q", "--noproxy", "*", "--max-time", "8", "-fsS"]
        if live:
            args.extend(["--resolve", f"{host}:443:127.0.0.1", f"https://{host}/"])
        else:
            port = 18080 if site == "profile" else 18081
            args.extend(["-H", "Host: " + host, f"http://127.0.0.1:{port}/"])
        if subprocess.check_output(args) != (path / site / "index.html").read_bytes():
            raise ValueError(f"Caddy 返回的 {host} 首页与版本文件不一致。")


def is_live():
    try:
        with socket.create_connection(("127.0.0.1", 18080), timeout=3):
            return False
    except ConnectionRefusedError:
        return True


def switch(root, old, new):
    tmp = root / (".switch-" + uuid4().hex)
    tmp.symlink_to(new.relative_to(root), target_is_directory=True)
    try:
        if (root / "current").resolve(strict=True) != old:
            raise RuntimeError("其他进程切换了版本，已停止本次操作。")
        tmp.replace(root / "current")
    finally:
        tmp.unlink(missing_ok=True)


def prepare(stage, old, data, site):
    for name in REPOS:
        folder = stage / name
        if name != site:
            shutil.copytree(old / name, folder, symlinks=True)
            if any(p.is_symlink() for p in folder.rglob("*")):
                raise ValueError("原站点含软链接，已停止发布。")
        check_site(folder, name)
        if data["icp"]:
            for page in folder.rglob("*.html"):
                original = page.read_bytes()
                updated = footer(original, page.relative_to(stage).as_posix(), data["icp"])
                if updated != original:
                    page.write_bytes(updated)
            html = (folder / "index.html").read_text(encoding="utf-8")
            if data["icp"] not in html or "https://beian.miit.gov.cn/" not in html:
                raise ValueError(f"{name} 首页缺少备案链接。")
    (stage / "release.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                                        encoding="utf-8")
    stage.chmod(0o755)


def publish(root, old, data, *, client=None, info=None, icp=None):
    """Update one site, or add the approved ICP number to both. Never edit an old version."""
    if icp is not None and (not ICP.fullmatch(icp) or data["icp"]):
        raise ValueError("只允许首次填写已获批的完整备案号。")
    if shutil.disk_usage(root).free < 2 * 1024**3:
        raise ValueError("可用空间不足 2 GiB。已停止更新，请检查磁盘。")
    live = is_live()
    if live and not data["icp"]:
        raise ValueError("没有检测到预览服务且当前无备案号，请检查 Caddy。")
    smoke(old, live)
    versions = root / "releases"
    name = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S-") + uuid4().hex[:6]
    new = versions / name
    site = None
    with tempfile.TemporaryDirectory(prefix=".stage-", dir=versions) as tmp:
        stage = Path(tmp) / "version"
        stage.mkdir()
        if info is not None:
            site = info["site"]
            archive = Path(tmp) / "artifact.zip"
            client.download(site, info, archive)
            manifest = unpack(archive, stage, site, info["sha"])
            if site == "blog":
                data["references"] = manifest["references"]
            data["sources"][site] = info
        elif icp:
            data["icp"] = icp
        else:
            raise ValueError("缺少构建信息或备案号。")
        if site != "profile":
            check_references(root, data["references"])
        prepare(stage, old, data, site)
        if site and client.head(site) != info["sha"]:
            raise RuntimeError("构建期间分支发生变化，等待下一轮。")
        stage.rename(new)
    switch(root, old, new)
    try:
        smoke(new, live)
    except BaseException:
        switch(root, new, old)
        print(f"新版本检查失败，已恢复 {old.name}。", file=sys.stderr)
        # Discard only the failed candidate created here. Keep every successful release.
        if new.parent == versions and not new.is_symlink() and (root / "current").resolve() == old:
            shutil.rmtree(new)
        raise
    print(f"已切换 {old.name} -> {name}，本机{' HTTPS' if live else '预览'}检查通过。")


def run(root, client, *, plan):
    errors = 0
    for site, (repo, branch) in REPOS.items():
        try:
            old, data = current(root)
            installed = data["sources"].get(site, {}).get("sha")
            if installed and client.head(site) == installed:
                print(f"{site} {branch} {installed[:10]} 已是当前版本。")
                continue
            info = client.latest(site)
            if info is None:
                print(f"{site} {branch} 暂无当前提交的成功构建包，请检查 Actions。保留当前版本。")
                continue
            print(f"{site} {branch} {info['sha'][:10]} 待更新 "
                  f"({info['size_in_bytes'] / 1024**2:.1f} MiB) "
                  f"https://github.com/{repo}/actions/runs/{info['run_id']}")
            if not plan:
                publish(root, old, data, client=client, info=info)
        except Exception as exc:
            print(f"{site} 检查或部署失败：{exc}", file=sys.stderr)
            errors += 1
    return int(errors > 0)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("configure", "plan", "sync", "icp"))
    action = parser.parse_args().action
    if sys.platform != "linux" or os.geteuid() == 0:
        raise ValueError("请在 Debian ECS 上以 web 用户执行，不要加 sudo。")
    os.umask(0o022)
    if action == "configure":
        configure()
    elif action == "plan":
        return run(ROOT, source(), plan=True)
    else:
        with lock(ROOT):
            if action == "sync":
                return run(ROOT, source(), plan=False)
            old, data = current(ROOT)
            icp = input("仅在两站均获批后输入完整网站备案号（回车取消）：").strip()
            if icp:
                publish(ROOT, old, data, icp=icp)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as error:
        sys.exit(str(error))
