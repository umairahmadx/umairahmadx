import unittest
from unittest.mock import patch

from refresh import build_status


def run(ref, result="success", event="push", sha="tip"):
    return dict(head_branch=ref, head_sha=sha, conclusion=result, event=event,
                status="completed" if result else "in_progress")


class BuildStatusTests(unittest.TestCase):
    def status(self, runs, project="telstorage", branch="main", tag=""):
        with patch("refresh.get", return_value={"workflow_runs": runs}) as get:
            result = build_status(project, branch, "tip", tag)
            if project == "telstorage":
                get.assert_called_once_with(
                    "repos/umairahmadx/telstorage/actions/workflows/flutter_ci.yml/runs?head_sha=tip"
                )
            return result

    def test_ignore_unrelated_failures(self):
        self.assertEqual(self.status([
            run("dependabot/test", "failure", "pull_request"),
            run("main", "failure", "pull_request"),
            run("dev", "failure"), run("main")
        ]), "success")

    def test_preserve_real_failure_and_pending_state(self):
        self.assertEqual(self.status([run("main", "failure"), run("main")]), "failure")
        self.assertEqual(self.status([run("main", None, "workflow_dispatch")]), "in_progress")

    def test_no_stale_success(self):
        self.assertEqual(self.status([run("main", sha="old")]), "no build")
        self.assertEqual(self.status([]), "no build")

    def test_release_must_match_default_branch_commit(self):
        args = ("flashshare", "master", "v1.2.0")
        self.assertEqual(self.status([run("v1.2.0")], *args), "success")
        self.assertEqual(self.status([run("v1.2.0", sha="old")], *args), "no build")
        self.assertEqual(self.status([run("v1.2.0")], "dexor", "main", "v1.2.0"), "no build")
