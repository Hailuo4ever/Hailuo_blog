"""Exercise the ECS download and unpack path in a clean job before marking this run successful."""
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "deploy/ecs/autodeploy"))
from github_source import Source
from payload import unpack


def verify():
    source = Source(os.environ["GH_TOKEN"])
    sha = os.environ["GITHUB_SHA"]
    artifact_id = int(os.environ["ARTIFACT_ID"])
    item = source._json("blog", f"actions/artifacts/{artifact_id}")
    if item["name"] != "hailuo-blog-" + sha or item["workflow_run"]["id"] != int(os.environ["GITHUB_RUN_ID"]):
        raise ValueError("Expected the blog artifact uploaded by this workflow")
    info = dict(site="blog", sha=sha, artifact_id=artifact_id, run_id=int(os.environ["GITHUB_RUN_ID"]),
                digest=item["digest"], size_in_bytes=item["size_in_bytes"])
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        archive = folder / "site.zip"
        source.download("blog", info, archive)
        manifest = unpack(archive, folder, "blog", sha)
        site = folder / "blog"
        posts = json.loads((site / "api/allPostMeta.json").read_text(encoding="utf-8"))
        print(f"Verified {info['digest']}, {len(manifest['references'])} URLs, {len(posts)} post metadata entries.")
        print(f"Extracted {sum(p.is_file() for p in site.rglob('*'))} files.")


if __name__ == "__main__":
    verify()
