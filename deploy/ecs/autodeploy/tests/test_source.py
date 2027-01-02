"""Offline API and archive transfer tests. No credentials or network required."""
import hashlib
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import github_source as gh

SHA = "a" * 40
PAYLOAD = b"example archive bytes"
DIGEST = "sha256:" + hashlib.sha256(PAYLOAD).hexdigest()


class SourceTests(unittest.TestCase):
    def setUp(self):
        mock = patch.object(gh, "build_opener", autospec=True)
        self.opener = mock.start().return_value.open
        self.addCleanup(mock.stop)
        self.source = gh.Source("mock-token")
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dest = Path(tmp.name) / "site.zip"
        self.set_site("blog")

    def set_site(self, site):
        self.repo, branch = gh.REPOS[site]
        self.site = site
        self.branch = {"name": branch, "commit": {"sha": SHA}}
        self.run = dict(id=33, status="completed", conclusion="success", event="push",
                        head_sha=SHA, head_branch=branch, path=".github/workflows/build.yml",
                        repository={"full_name": self.repo}, head_repository={"full_name": self.repo})
        self.artifact = dict(id=77, name=f"hailuo-{site}-{SHA}", expired=False,
                             expires_at="2099-01-01T00:00:00Z", size_in_bytes=len(PAYLOAD), digest=DIGEST,
                             workflow_run=dict(id=33, head_sha=SHA, head_branch=branch,
                                               repository_id=100, head_repository_id=100))
        self.info = dict(site=site, sha=SHA, run_id=33, artifact_id=77, digest=DIGEST, size_in_bytes=len(PAYLOAD))

    def reply(self, *items):
        def body(value):
            if isinstance(value, BaseException):
                return value
            return io.BytesIO(value if isinstance(value, bytes) else json.dumps(value).encode())
        self.opener.side_effect = [body(item) for item in items]

    def latest(self):
        self.reply(self.branch, {"workflow_runs": [self.run]}, {"artifacts": [self.artifact]})
        return self.source.latest(self.site)

    def test_successful_push_and_dispatch_in_both_repos(self):
        for site, event in (("blog", "push"), ("profile", "workflow_dispatch")):
            self.set_site(site)
            self.run.update(event=event, path=".github/workflows/build.yml@main")
            self.assertEqual(self.latest(), self.info)
            call = self.opener.call_args_list[-2]
            req = call.args[0]
            self.assertIn(f"/{self.repo}/actions/workflows/build.yml/runs?", req.full_url)
            self.assertIn("head_sha=" + SHA, req.full_url)
            self.assertEqual(req.get_header("Authorization"), "Bearer mock-token")
            self.assertGreater(call.kwargs["timeout"], 0)
            self.reply(self.branch, PAYLOAD)
            self.source.download(site, self.info, self.dest)
            self.assertEqual(self.dest.read_bytes(), PAYLOAD)
            self.dest.unlink()

    def test_untrusted_or_old_workflows_are_ignored(self):
        for update in (dict(head_sha="b" * 40), dict(head_branch="other"), dict(event="pull_request"),
                       dict(event="pull_request_target"), dict(conclusion="failure"), dict(status="in_progress"),
                       dict(repository={"full_name": "org/other"}), dict(path=".github/workflows/test.yml"),
                       dict(head_repository={"full_name": "fork/Hailuo_blog"})):
            with self.subTest(update=update):
                self.reply(self.branch, {"workflow_runs": [self.run | update]})
                self.assertIsNone(self.source.latest("blog"))

    def test_expiry_name_and_origin(self):
        for update in (dict(expired=True), dict(expires_at="2000-01-01T00:00:00Z"), dict(name="other"),
                       dict(workflow_run=self.artifact["workflow_run"] | {"head_repository_id": 42}),
                       dict(workflow_run=self.artifact["workflow_run"] | {"id": 34})):
            self.reply(self.branch, {"workflow_runs": [self.run]}, {"artifacts": [self.artifact | update]})
            self.assertIsNone(self.source.latest("blog"))

    def test_invalid_metadata(self):
        for update in (dict(size_in_bytes=gh.MAX_BYTES+1), dict(id=0), dict(digest=None)):
            self.reply(self.branch, {"workflow_runs": [self.run]}, {"artifacts": [self.artifact | update]})
            with self.assertRaises(RuntimeError):
                self.source.latest("blog")

    def test_head_changed_after_lookup(self):
        self.reply(dict(name="master", commit={"sha": "c" * 40}))
        with self.assertRaisesRegex(RuntimeError, "新提交"):
            self.source.download("blog", self.info, self.dest)
        self.assertFalse(self.dest.exists())

    def test_bad_downloads_cleanup_and_do_not_leak(self):
        signed = "https://storage.invalid?signature=not-for-logs"
        for body in (PAYLOAD[:-1], PAYLOAD+b"!", b"x"*len(PAYLOAD), URLError(signed),
                     HTTPError(signed, 403, "mock-token", {}, io.BytesIO())):
            self.reply(self.branch, body)
            with self.assertRaises(RuntimeError) as error:
                self.source.download("blog", self.info, self.dest)
            self.assertNotIn("mock-token", str(error.exception))
            self.assertNotIn("not-for-logs", str(error.exception))
            self.assertFalse(self.dest.exists())

    def test_never_overwrites_dest_or_downloads_wrong_site(self):
        self.dest.write_bytes(b"existing")
        for site in ("blog", "profile"):
            self.reply(self.branch)
            with self.assertRaises(RuntimeError):
                self.source.download(site, self.info, self.dest)
        self.assertEqual(self.dest.read_bytes(), b"existing")

    def test_redirect_drops_credentials_and_rejects_downgrades(self):
        old = Request("https://api.github.com/", headers={"Authorization": "Bearer mock-token"})
        follow = gh._Redirects(True).redirect_request
        req = follow(old, None, 302, "", {}, "https://storage.invalid/redirect")
        self.assertIsNone(req.get_header("Authorization"))
        for url in ("http://storage.invalid/", "https://a@b.invalid/", "file:///tmp/file"):
            with self.assertRaises(RuntimeError):
                follow(old, None, 302, "", {}, url)
        with self.assertRaises(RuntimeError):
            gh._Redirects(False).redirect_request(old, None, 302, "", {}, "https://storage.invalid/")


if __name__ == "__main__":
    unittest.main()
