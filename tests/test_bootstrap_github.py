"""Offline unit tests for tools/bootstrap_github.py (uses fake runners only)."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from typing import Sequence

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from tools import bootstrap_github as bg  # noqa: E402


class TestBootstrapGithub(unittest.TestCase):
    def test_default_is_dry_run_and_never_calls_runner(self) -> None:
        called = False

        def boom(argv: Sequence[str], stdin: str | None) -> tuple[int, str]:
            nonlocal called
            called = True
            return 1, "should not be called"

        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bg.main(["--repo", "acme/demo", "--topic", "python", "--protect", "--json"], runner=boom)
        self.assertEqual(code, 0)
        self.assertFalse(called)
        payload = json.loads(buf.getvalue())
        self.assertTrue(payload["dry_run"])
        self.assertEqual(payload["repo"], "acme/demo")
        self.assertTrue(all(s["status"] == "planned" for s in payload["steps"]))

    def test_build_plan_with_create_topics_and_protect(self) -> None:
        plan = bg.build_plan(
            "acme",
            "demo",
            create=True,
            visibility="public",
            push=True,
            description="Demo repo",
            topics=["python", "cli"],
            protect=True,
            required_reviews=1,
        )
        ids = [s.id for s in plan]
        self.assertEqual(ids[0], "repo.create")
        self.assertIn("--public", plan[0].argv)
        self.assertIn("--push", plan[0].argv)
        self.assertIn("repo.settings", ids)
        self.assertIn("branch.protect", ids)

        protect = next(s for s in plan if s.id == "branch.protect")
        self.assertIsNotNone(protect.stdin)
        body = json.loads(protect.stdin or "{}")
        self.assertEqual(body["required_pull_request_reviews"]["required_approving_review_count"], 1)
        self.assertEqual(len(body["required_status_checks"]["contexts"]), 8)

    def test_apply_stops_on_missing_repo_without_create(self) -> None:
        def fake(argv: Sequence[str], stdin: str | None) -> tuple[int, str]:
            if argv[:3] == ("gh", "repo", "view"):
                return 1, "Could not resolve to a Repository"
            return 0, "ok"

        plan = bg.build_plan("acme", "missing")
        pre, results, code = bg.run_bootstrap(plan, "acme", "missing", apply=True, create=False, runner=fake)
        self.assertEqual(code, 1)
        self.assertEqual(pre[0].status, "ok")
        self.assertEqual(pre[2].status, "failed")
        self.assertTrue(all(r.status == "skipped" for r in results))

    def test_apply_skips_create_when_repo_exists_and_runs_optional_failures(self) -> None:
        seen: list[tuple[str, ...]] = []

        def fake(argv: Sequence[str], stdin: str | None) -> tuple[int, str]:
            seen.append(tuple(argv))
            if "private-vulnerability-reporting" in argv[-1]:
                return 1, "HTTP 403"
            return 0, "ok"

        plan = bg.build_plan("acme", "demo", create=True, topics=["python"])
        _, results, code = bg.run_bootstrap(plan, "acme", "demo", apply=True, create=True, runner=fake)
        self.assertEqual(code, 0)
        by_id = {r.id: r for r in results}
        self.assertEqual(by_id["repo.create"].status, "skipped")
        self.assertEqual(by_id["repo.settings"].status, "ok")
        self.assertEqual(by_id["security.private-vulnerability-reporting"].status, "failed")
        self.assertFalse(any(cmd[:3] == ("gh", "repo", "create") for cmd in seen))

    def test_apply_stops_on_required_step_failure(self) -> None:
        def fake(argv: Sequence[str], stdin: str | None) -> tuple[int, str]:
            if argv[:3] == ("gh", "repo", "edit"):
                return 1, "HTTP 500"
            return 0, "ok"

        plan = bg.build_plan("acme", "demo", topics=["python"])
        _, results, code = bg.run_bootstrap(plan, "acme", "demo", apply=True, runner=fake)
        self.assertEqual(code, 1)
        by_id = {r.id: r for r in results}
        self.assertEqual(by_id["repo.settings"].status, "failed")
        self.assertEqual(by_id["label.bug"].status, "skipped")

    def test_invalid_repo_slug_returns_2(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = bg.main(["--repo", "not-a-slug", "--json"])
        self.assertEqual(code, 2)
        self.assertIn("error", json.loads(buf.getvalue()))


if __name__ == "__main__":
    unittest.main()
