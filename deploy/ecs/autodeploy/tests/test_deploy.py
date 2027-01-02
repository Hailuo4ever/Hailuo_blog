"""Tests run in a temporary website tree. No server, GitHub or credentials required."""
from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import deploy
from payload import REQUIRED

OLD = "20270101-120000-000aaa"
REFS = ["https://img.hailuo4ever.com/a%20b.png", "https://files.hailuo4ever.com/a.pdf"]
ICP = "津ICP备00000000号-1"


def content(site, name, label):
    html = '<body><div class="copy"><span id="copyright-year"></span></div></body>'
    return (label + site + name + html).encode()


class Source:
    def __init__(self):
        self.branches = {"blog": "a" * 40, "profile": "b" * 40}
        self.downloads = []

    def head(self, site):
        return self.branches[site]

    def latest(self, site):
        if self.branches.get(site):
            return dict(site=site, sha=self.branches[site], run_id=1, size_in_bytes=100)

    def download(self, site, info, archive):
        self.downloads.append(site)
        manifest = dict(schema=1, site=site, sha=info["sha"])
        if site == "blog":
            manifest["references"] = REFS
        with zipfile.ZipFile(archive, "x") as z:
            z.writestr("site.json", json.dumps(manifest))
            for name in REQUIRED[site]:
                z.writestr(site + "/" + name, content(site, name, "new"))


class ConfigTest(unittest.TestCase):
    def test_footer(self):
        for site in ("blog", "profile"):
            page = site + "/index.html"
            initial = content(site, "index.html", "old")
            data = deploy.footer(initial, page, ICP)
            self.assertEqual(data.count(ICP.encode()), 1)
            self.assertEqual(deploy.footer(data, page, ICP), data)
            self.assertEqual(deploy.footer(initial, page, None), initial)
            with self.assertRaises(ValueError):
                deploy.footer(data, page, "津ICP备00000001号-1")

    def test_credential_mode(self):
        if os.name != "posix":
            self.skipTest("Unix file permissions")
        with TemporaryDirectory() as temp:
            token = Path(temp) / "cfg/token"
            with (patch.object(deploy, "TOKEN", token), patch.object(sys.stdin, "isatty", return_value=True),
                  patch.object(deploy, "getpass", return_value="github_pat_" + "test"), redirect_stdout(io.StringIO())):
                deploy.configure()
                self.assertEqual(token.stat().st_mode & 0o777, 0o600)
                self.assertEqual(token.parent.stat().st_mode & 0o777, 0o700)
                self.assertIsInstance(deploy.source(), deploy.Source)
                token.chmod(0o644)
                with self.assertRaises(ValueError):
                    deploy.source()


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.old = self.root / "releases" / OLD
        self.old.mkdir(parents=True)
        try:
            (self.root / "current").symlink_to(Path("releases") / OLD, target_is_directory=True)
        except OSError as exc:
            if os.name == "nt" and exc.winerror == 1314:
                self.skipTest("Windows account cannot create symlinks")
            raise
        for site in REQUIRED:
            (self.root / site).symlink_to(Path("current") / site, target_is_directory=True)
            for name in REQUIRED[site]:
                path = self.old / site / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(content(site, name, "old"))
        for name in ("img/a b.png", "files/a.pdf"):
            path = self.root / name
            path.parent.mkdir()
            path.write_bytes(b"asset")
        (self.old / "release.json").write_text(json.dumps(dict(icp=None, references=REFS)), encoding="utf-8")
        self.client = Source()
        self.enterContext(redirect_stdout(io.StringIO()))
        self.enterContext(redirect_stderr(io.StringIO()))
        self.smoke = self.enterContext(patch.object(deploy, "smoke"))
        self.live = self.enterContext(patch.object(deploy, "is_live", return_value=False))
        self.enterContext(patch.object(deploy.shutil, "disk_usage", return_value=type("Disk", (), {"free": 2**34})))

    def run_sync(self, plan=False):
        return deploy.run(self.root, self.client, plan=plan)

    def test_first_sync_and_no_repeat(self):
        self.assertEqual(self.run_sync(plan=True), 0)
        self.assertEqual(self.client.downloads, [])
        self.assertEqual(self.run_sync(), 0)
        self.assertEqual(self.run_sync(), 0)
        self.assertCountEqual(self.client.downloads, ["blog", "profile"])
        now, data = deploy.current(self.root)
        self.assertNotEqual(now, self.old)
        self.assertEqual(data["references"], REFS)
        self.assertIsNone(data["icp"])
        self.assertEqual(set(data["sources"]), {"blog", "profile"})
        for site in REQUIRED:
            self.assertTrue((self.root / site / "index.html").read_bytes().startswith(b"new"))
            self.assertTrue((self.old / site / "index.html").read_bytes().startswith(b"old"))
        self.assertEqual((self.root / "files/a.pdf").read_bytes(), b"asset")
        self.assertEqual((self.root / "img/a b.png").read_bytes(), b"asset")

    def test_missing_resource_only_blocks_blog(self):
        (self.root / "img/a b.png").unlink()
        self.assertEqual(self.run_sync(), 1)
        self.assertEqual(set(deploy.current(self.root)[1]["sources"]), {"profile"})
        self.assertTrue((self.root / "blog/index.html").read_bytes().startswith(b"old"))
        (self.root / "img/a b.png").write_bytes(b"image")
        self.assertEqual(self.run_sync(), 0)
        self.assertEqual(self.client.downloads.count("profile"), 1)

    def test_postcheck_restores_previous_release(self):
        self.client.branches.pop("profile")
        self.smoke.side_effect = [None, ValueError("wrong page")]
        self.assertEqual(self.run_sync(), 1)
        self.assertEqual(deploy.current(self.root)[0], self.old)
        self.assertEqual(self.smoke.call_count, 2)

    def test_new_push_during_download(self):
        self.client.head = lambda site: "c" * 40
        self.assertEqual(self.run_sync(), 1)
        self.assertEqual(deploy.current(self.root)[0], self.old)

    def test_no_live_without_icp(self):
        self.live.return_value = True
        self.assertEqual(self.run_sync(), 1)
        self.assertEqual(self.client.downloads, [])
        self.assertEqual(deploy.current(self.root)[0], self.old)

    def test_icp_is_inherited_across_updates(self):
        deploy.publish(self.root, *deploy.current(self.root), icp=ICP)
        self.live.return_value = True
        self.assertEqual(self.run_sync(), 0)
        self.assertEqual(deploy.current(self.root)[1]["icp"], ICP)
        for site in REQUIRED:
            html = (self.root / site / "index.html").read_bytes()
            self.assertEqual(html.count(ICP.encode()), 1)
            self.assertIn(b"https://beian.miit.gov.cn/", html)

    @unittest.skipUnless(sys.platform == "linux", "Linux file lock")
    def test_lock(self):
        with deploy.lock(self.root), self.assertRaises(RuntimeError), deploy.lock(self.root):
            pass


if __name__ == "__main__":
    unittest.main()
