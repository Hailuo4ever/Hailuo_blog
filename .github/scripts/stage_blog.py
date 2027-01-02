"""Prepare a blog artifact from the verified Astro build. No deployment credentials needed."""
import json
import os
from pathlib import Path
import re
import shutil
import sys

SOURCE_TYPES = {".md", ".mdx", ".ts", ".svelte", ".astro", ".json", ".js", ".html"}
RESOURCE = re.compile(r"""https://(?:img|files)\.hailuo4ever\.com/[^\s\x60"'<>\)\]]+""")
CLOUDFLARE = {".assetsignore", "_routes.json", "_headers", "_redirects", "_worker.js"}
REQUIRED = (
    "index.html", "404.html", "rss.xml", "sitemap-index.xml", "archive/index.html",
    "api/allPostMeta.json", "pagefind/pagefind.js",
)


def references(source):
    urls = set()
    for path in source.rglob("*"):
        if path.is_symlink():
            raise ValueError(f"Unexpected source symlink: {path}")
        if path.suffix.lower() in SOURCE_TYPES and path.is_file():
            urls.update(RESOURCE.findall(path.read_text(encoding="utf-8")))
    for host in ("img", "files"):
        if not any(url.startswith(f"https://{host}.hailuo4ever.com/") for url in urls):
            raise ValueError(f"No references found for {host}.hailuo4ever.com")
    return sorted(urls)


def copy_assets(source, destination, *, top=True):
    if source.is_symlink() or not source.is_dir():
        raise ValueError(f"Not a build directory: {source}")
    destination.mkdir()
    for src in source.iterdir():
        if top and src.name in CLOUDFLARE:
            continue
        if src.is_symlink() or src.name.startswith(".") or "\\" in src.name:
            raise ValueError(f"Unexpected build path: {src}")
        dest = destination / src.name
        if src.is_dir():
            copy_assets(src, dest, top=False)
            continue
        if not src.is_file() or src.suffix.lower() in {".pem", ".key", ".map"}:
            raise ValueError(f"Unexpected build file: {src}")
        with src.open("rb") as stream:
            if stream.read(64).startswith(b"version https://git-lfs.github.com/spec/v1"):
                raise ValueError(f"Unresolved Git LFS pointer: {src}")
        shutil.copyfile(src, dest)


def stage(source, dist, output, sha):
    if not re.fullmatch(r"[a-f0-9]{40}", sha):
        raise ValueError("Expected a full Git commit SHA")
    info = {"schema": 1, "site": "blog", "sha": sha, "references": references(source)}
    output.mkdir()  # Never reuse files from an older build.
    copy_assets(dist, output / "blog")
    for name in REQUIRED:
        path = output / "blog" / name
        if not path.is_file() or not path.stat().st_size:
            raise ValueError(f"Missing or empty blog file: {name}")
    (output / "site.json").write_text(json.dumps(info, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Staged blog {sha} with {len(info['references'])} distinct resource URLs.")


if __name__ == "__main__":
    repo = Path(__file__).resolve().parents[2]
    stage(repo / "src", repo / "dist", Path(sys.argv[1]), os.environ["GITHUB_SHA"])
