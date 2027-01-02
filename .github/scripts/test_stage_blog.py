import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from stage_blog import REQUIRED, stage


class BlogArtifactTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.src, self.dist, self.out = base / "src", base / "dist", base / "package"
        self.sha = "0123456789abcdef" * 2 + "01234567"
        self.image = "https://img.hailuo4ever.com/cover/abc%20def.png"
        self.file = "https://files.hailuo4ever.com/music/music.mp3"
        self.src.mkdir()
        (self.src / "article.md").write_text(f"![]({self.image})\n![]({self.image})")
        (self.src / "config.ts").write_text(f'const song = "{self.file}"')
        for name in REQUIRED:
            path = self.dist / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"built content")

    def package(self):
        stage(self.src, self.dist, self.out, self.sha)

    def test_layout_and_manifest(self):
        for name in ("_headers", "_routes.json", ".assetsignore"):
            (self.dist / name).write_text("cloudflare")
        self.package()
        self.assertEqual({f.name for f in self.out.iterdir()}, {"site.json", "blog"})
        blog = self.out / "blog"
        self.assertEqual({f.relative_to(blog).as_posix() for f in blog.rglob("*") if f.is_file()}, set(REQUIRED))
        self.assertEqual((blog / "index.html").read_bytes(), b"built content")
        self.assertEqual(json.loads((self.out / "site.json").read_text(encoding="utf-8")), {
            "schema": 1, "site": "blog", "sha": self.sha, "references": [self.file, self.image],
        })
        with self.assertRaises(FileExistsError):
            self.package()

    def test_rejects_incomplete_build(self):
        (self.dist / "pagefind/pagefind.js").unlink()
        with self.assertRaisesRegex(ValueError, "pagefind"):
            self.package()

    def test_rejects_hidden_files(self):
        (self.dist / ".env").touch()
        with self.assertRaisesRegex(ValueError, "Unexpected"):
            self.package()

    def test_rejects_short_commit_id(self):
        self.sha = "1234567"
        with self.assertRaisesRegex(ValueError, "SHA"):
            self.package()

    def test_requires_both_resource_hosts(self):
        (self.src / "config.ts").unlink()
        with self.assertRaisesRegex(ValueError, "files.hailuo4ever.com"):
            self.package()
