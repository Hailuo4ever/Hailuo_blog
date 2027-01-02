"""Offline checks for blog/profile Actions ZIPs and public R2 references."""
import json
import os
from pathlib import Path
import stat
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import warnings
from zipfile import ZIP_BZIP2, ZIP_DEFLATED, ZipFile, ZipInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import payload

SHA = "ab" * 20
IMG = "https://img.hailuo4ever.com/test/%E5%9B%BE%20a+.png?version=3"
FILE = "https://files.hailuo4ever.com/guide.pdf"


class PayloadTest(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.stage = self.root / "stage"
        self.stage.mkdir()
        self.archive = self.root / "build.zip"

    def bundle(self, site="blog", *, edit=None, extras=(), skip=None, raw=None):
        info = {"schema": 1, "site": site, "sha": SHA}
        if site == "blog":
            info["references"] = [IMG, FILE]
        info.update(edit or {})
        with ZipFile(self.archive, "w", compression=ZIP_DEFLATED) as archive:
            archive.writestr("site.json", raw if raw is not None else json.dumps(info))
            archive.writestr(f"{site}/", b"")
            for name in payload.REQUIRED[site]:
                if name != skip:
                    # Standard permission-only external_attr without S_IFREG.
                    archive.writestr(f"{site}/{name}", b"content")
            for name, data in extras:
                archive.writestr(name, data)
        return info

    def unpack(self, site="blog"):
        return payload.unpack(self.archive, self.stage, site, SHA)

    def reject(self, **options):
        self.bundle(**options)
        with self.assertRaises(ValueError):
            self.unpack()
        self.assertEqual(list(self.stage.iterdir()), [])

    def test_combined_release_does_not_expose_manifest_or_overwrite(self):
        for site in ("profile", "blog"):
            info = self.bundle(site, extras=[(f"{site}/extra/", b""), (f"{site}/extra/图.png", b"test")])
            self.assertEqual(self.unpack(site), info)
            self.assertEqual((self.stage / site / "extra/图.png").read_bytes(), b"test")
            with self.assertRaises(ValueError):
                self.unpack(site)
        self.assertEqual({p.name for p in self.stage.iterdir()}, {"blog", "profile"})
        for site in ("profile", "blog"):
            payload.check_site(self.stage / site, site)
            (self.stage / site / "index.html").write_bytes(b"")
            with self.assertRaises(ValueError):
                payload.check_site(self.stage / site, site)

    def test_bad_manifest(self):
        for change in (dict(schema=True), dict(sha="c" * 40), dict(site="profile"), dict(extra=True),
                       dict(references=[]), dict(references=[IMG, IMG]), dict(references="bad")):
            with self.subTest(change=change):
                self.reject(edit=change)
        self.reject(raw='{"site":"blog","site":"profile"}')

    def test_rejects_outside_paths_and_file_directory_collisions(self):
        for name in ("../other", "/blog/test", "blog/..", "blog/a/../b", "blog//bad",
                     "blog/C:/bad", "blog/.env", "blog/test.pem", "profile/index.html",
                     "release.json", "blog/index.html/other", "blog/pagefind"):
            with self.subTest(name=name):
                self.reject(extras=[(name, b"unexpected")])
        # ZipFile.writestr normalizes Windows separators on write. Supply the raw name on disk.
        self.bundle(extras=[("blog/bad", b"test")])
        self.archive.write_bytes(self.archive.read_bytes().replace(b"blog/bad", b"blog\\bad"))
        with self.assertRaises(ValueError):
            self.unpack()
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", UserWarning)
            self.reject(extras=[("blog/index.html", b"duplicate")])

    def test_invalid_types_and_compression(self):
        for mode in (stat.S_IFLNK, stat.S_IFIFO, stat.S_IFDIR):
            entry = ZipInfo("blog/unexpected")
            entry.external_attr = (mode | 0o644) << 16
            self.reject(extras=[(entry, b"anything")])
        entry = ZipInfo("blog/unsupported")
        entry.compress_type = ZIP_BZIP2
        self.reject(extras=[(entry, b"compressed")])

    def test_bounds_and_missing_required_files(self):
        for limit in ("MAX_ARCHIVE", "MAX_TOTAL", "MAX_FILE", "MAX_MANIFEST", "MAX_FILES"):
            with self.subTest(limit=limit), patch.object(payload, limit, 2):
                self.reject()
        self.reject(skip="index.html")

    def test_checks_local_resources_and_decodes_url_paths(self):
        path = self.root / "img/test/图 a+.png"
        path.parent.mkdir(parents=True)
        path.write_bytes(b"img")
        (self.root / "files").mkdir()
        (self.root / "files/guide.pdf").write_bytes(b"pdf")
        payload.check_references(self.root, [IMG, FILE])
        path.unlink()
        with self.assertRaises(ValueError):
            payload.check_references(self.root, [IMG, FILE])

    def test_invalid_remote_resources(self):
        for url in ("https://bad.example/p.png", "http://img.hailuo4ever.com/test.png",
                    "https://someone@img.hailuo4ever.com/test.png",
                    "https://files.hailuo4ever.com:99/foo.pdf", FILE + "/%2e%2e/a",
                    FILE + "/%2Fbad", FILE + "/%5Cbad", FILE + "/.hidden", FILE + "/%00", FILE + "/%ZZ"):
            with self.subTest(url=url):
                self.reject(edit={"references": [url]})

    def test_rejects_symlinked_directories_and_files(self):
        (self.root / "outside").mkdir()
        (self.root / "outside/guide.pdf").write_bytes(b"pdf")
        folder = self.root / "files"
        try:
            folder.symlink_to("outside", target_is_directory=True)
        except OSError as error:
            if os.name == "nt" and error.winerror == 1314:
                self.skipTest("Windows account cannot create symlinks")
            raise
        with self.assertRaises(ValueError):
            payload.check_references(self.root, [FILE])
        folder.unlink()
        folder.mkdir()
        (folder / "guide.pdf").symlink_to("../outside/guide.pdf")
        with self.assertRaises(ValueError):
            payload.check_references(self.root, [FILE])
