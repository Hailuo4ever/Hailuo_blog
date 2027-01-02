"""Validate and unpack one GitHub Actions site artifact without touching the live release."""
import json
import os
from pathlib import Path
import re
import shutil
import stat
from tempfile import TemporaryDirectory
from urllib.parse import unquote, urlsplit
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

REQUIRED = {
    "blog": ("index.html", "404.html", "rss.xml", "sitemap-index.xml",
             "archive/index.html", "api/allPostMeta.json", "pagefind/pagefind.js"),
    "profile": ("index.html", "404.html", "assets/fv_intro_720p.mp4"),
}
HOSTS = {"img.hailuo4ever.com": "img", "files.hailuo4ever.com": "files"}
MAX_ARCHIVE = 256 * 1024 * 1024
MAX_FILES = 25_000
MAX_FILE = 128 * 1024 * 1024
MAX_TOTAL = 512 * 1024 * 1024
MAX_MANIFEST = 4 * 1024 * 1024


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _parts(key):
    pieces = key.split("/")
    _require(len(pieces) <= 128 and len(key.encode()) < 4096 and "\\" not in key and ":" not in key
             and not any(ord(c) < 32 or ord(c) == 127 for c in key)
             and all(p and not p.startswith(".") and len(p.encode()) <= 255 for p in pieces),
             f"路径不符合发布要求：{key!r}")
    return pieces


def _reference(url):
    _require(isinstance(url, str) and not any(c.isspace() or ord(c) < 32 for c in url),
             "资源 URL 格式无效。")
    parsed = urlsplit(url)
    _require(parsed.scheme == "https" and parsed.netloc in HOSTS
             and parsed.path.startswith("/") and not re.search(r"%(?![0-9a-fA-F]{2})|%2[fF]", parsed.path),
             f"资源地址或路径编码无效：{url!r}")
    # Decode the path once. A literal + is not a space in an object name.
    return [HOSTS[parsed.netloc], *_parts(unquote(parsed.path[1:], errors="strict"))]


def _directory(path):
    _require(not path.is_symlink() and path.is_dir()
             and not (hasattr(path, "is_junction") and path.is_junction()),
             f"站点目录不存在或为链接：{path}")


def _check_file(base, parts):
    path = base
    for part in parts[:-1]:
        path /= part
        _directory(path)
    path /= parts[-1]
    _require(not path.is_symlink() and path.is_file() and path.stat().st_mode & 0o444,
             f"文件缺失、不可读或为链接：{path}")
    with path.open("rb") as stream:
        _require(stream.read(1), f"文件为空：{path}")


def check_references(root: Path, refs: list) -> None:
    _directory(root)
    _require(isinstance(refs, list) and refs, "博客缺少资源引用清单。")
    for url in refs:
        _check_file(root, _reference(url))


def check_site(directory: Path, site: str) -> None:
    _require(site in REQUIRED, "未知站点。")
    _directory(directory)
    for name in REQUIRED[site]:
        _check_file(directory, name.split("/"))


def _unique_object(pairs):
    result = dict(pairs)
    _require(len(result) == len(pairs), "site.json 存在重复字段。")
    return result


def _manifest(bundle, site, sha):
    _require("site.json" in bundle.namelist() and bundle.getinfo("site.json").file_size <= MAX_MANIFEST,
             "缺少 site.json 或文件过大。")
    data = json.loads(bundle.read("site.json").decode("utf-8"), object_pairs_hook=_unique_object)
    fields = {"schema", "sha", "site"}
    if site == "blog":
        fields.add("references")
    _require(isinstance(data, dict) and set(data) == fields
             and type(data["schema"]) is int and data["schema"] == 1
             and data["site"] == site and data["sha"] == sha, "site.json 格式、站点或提交不匹配。")
    if site == "blog":
        refs = data["references"]
        _require(isinstance(refs, list) and refs, "博客缺少资源引用清单。")
        for url in refs:
            _reference(url)
        _require(len(refs) == len(set(refs)), "博客资源清单中有重复 URL。")
    return data


def _members(bundle, site):
    entries = bundle.infolist()
    _require(0 < len(entries) <= MAX_FILES, "ZIP 项数超出限制。")
    seen, files, dirs = set(), set(), set()
    total = 0
    for item in entries:
        name = item.filename
        folder = item.is_dir()
        kind = stat.S_IFMT(item.external_attr >> 16)
        _require(item.orig_filename == name and not item.flag_bits & 1
                 and item.compress_type in (ZIP_STORED, ZIP_DEFLATED)
                 and kind in (0, stat.S_IFDIR if folder else stat.S_IFREG)
                 and (folder or not item.external_attr & 0x10), f"不支持的 ZIP 项：{name!r}")
        total += item.file_size
        _require(item.file_size <= MAX_FILE and total <= MAX_TOTAL and (not folder or not item.file_size),
                 f"ZIP 项过大或目录包含数据：{name!r}")
        key = name.removesuffix("/")
        parts = _parts(key)
        _require((parts[0] == site and (folder or len(parts) > 1)) or name == "site.json",
                 f"ZIP 包含其他站点或根目录文件：{name!r}")
        _require(Path(key).suffix.lower() not in {".key", ".pem", ".map"},
                 f"拒绝发布非公开文件：{name!r}")
        parents = {"/".join(parts[:i]) for i in range(1, len(parts))}
        _require(key not in seen and not parents.intersection(files) and (folder or key not in dirs),
                 f"ZIP 条目重复或文件与目录冲突：{key!r}")
        seen.add(key)
        dirs.update(parents)
        if not folder:
            files.add(key)
    return entries


def unpack(archive: Path, stage: Path, site: str, sha: str) -> dict:
    _require(site in REQUIRED and re.fullmatch(r"[0-9a-f]{40}", sha), "站点或提交编号无效。")
    _directory(stage)
    destination = stage / site
    _require(not os.path.lexists(destination), f"版本中已存在 {site}，不会覆盖。")
    _require(not archive.is_symlink() and archive.is_file() and 0 < archive.stat().st_size <= MAX_ARCHIVE,
             "下载的 ZIP 文件缺失、无效或过大。")
    with ZipFile(archive) as bundle, TemporaryDirectory(dir=stage, prefix=".unpack-") as temp:
        entries = _members(bundle, site)
        metadata = _manifest(bundle, site, sha)
        for item in entries:
            if item.filename == "site.json":
                continue
            path = Path(temp) / item.filename
            if item.is_dir():
                path.mkdir(parents=True, exist_ok=True)
                continue
            path.parent.mkdir(parents=True, exist_ok=True)
            with bundle.open(item) as src, path.open("xb") as dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
                _require(dst.tell() == item.file_size, f"解压后的文件大小不匹配：{item.filename}")
            path.chmod(0o644)
        directory = Path(temp) / site
        check_site(directory, site)
        # A systemd service may run with UMask=0077. Caddy needs to traverse all site folders.
        for base, _, _ in os.walk(directory):
            Path(base).chmod(0o755)
        directory.rename(destination)
    return metadata
