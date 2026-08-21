#!/usr/bin/env python3
"""使用 disposable Git Repo 验收 issue-worktree Skill。"""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("worktree.py")
REQUIRED_OUTPUT = {
    "status",
    "summary",
    "changed_targets",
    "evidence",
    "error",
    "next_action",
    "details",
}


class WorktreeSkillTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="issue-worktree-test-")
        self.base = Path(self.temporary.name)
        self.workspace = self.base / "workspace"
        self.repo = self.workspace / "repos" / "tiny-service"
        self.repo.mkdir(parents=True)
        (self.workspace / "worktrees").mkdir()
        self.git(self.workspace, "init")
        self.git(self.workspace, "config", "user.email", "local-test@example.invalid")
        self.git(self.workspace, "config", "user.name", "Local Test")
        (self.workspace / ".gitignore").write_text("/repos/*\n/worktrees/*\n", encoding="utf-8")
        (self.workspace / "README.md").write_text("workspace\n", encoding="utf-8")
        self.git(self.workspace, "add", ".gitignore", "README.md")
        self.git(self.workspace, "commit", "-m", "workspace initial")
        self.git(self.workspace, "branch", "-M", "master")
        self.workspace_base_sha = self.git(self.workspace, "rev-parse", "HEAD").stdout.strip()
        self.git(self.repo, "init")
        self.git(self.repo, "config", "user.email", "local-test@example.invalid")
        self.git(self.repo, "config", "user.name", "Local Test")
        (self.repo / "value.py").write_text("VALUE = 1\n", encoding="utf-8")
        (self.repo / "test_value.py").write_text(
            "import unittest\nfrom value import VALUE\n\n"
            "class ValueTest(unittest.TestCase):\n"
            "    def test_value(self):\n"
            "        self.assertEqual(VALUE, 1)\n",
            encoding="utf-8",
        )
        self.git(self.repo, "add", "value.py", "test_value.py")
        self.git(self.repo, "commit", "-m", "initial")
        self.git(self.repo, "branch", "-M", "main")
        self.repo_base_sha = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def git(self, cwd: Path, *args: str) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            ["git", "-C", str(cwd), *args],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc

    def base_race_env(self, alternate: str) -> dict:
        wrapper_dir = self.base / "git-wrapper-base-race"
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
matched=0
for argument in "$@"; do
  if [ "$argument" = "update-ref" ]; then matched=1; fi
done
if [ "$matched" -eq 1 ]; then
  "$REAL_GIT" -C "$RACE_REPO" update-ref refs/heads/main "$ALT_SHA" "$OLD_SHA"
fi
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git", "RACE_REPO": str(self.repo), "ALT_SHA": alternate, "OLD_SHA": self.repo_base_sha})
        return env

    def post_success_failure_env(self, mode: str) -> dict:
        wrapper_dir = self.base / "git-wrapper-post-success-{}".format(mode)
        wrapper_dir.mkdir(exist_ok=True)
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
matched=0
case "$FAIL_MODE:$*" in
  update-ref:*\ update-ref\ *) matched=1 ;;
  worktree-add:*\ worktree\ add\ *) matched=1 ;;
  worktree-remove:*\ worktree\ remove\ *) matched=1 ;;
esac
"$REAL_GIT" "$@"
status=$?
if [ "$status" -eq 0 ] && [ "$matched" -eq 1 ]; then
  if [ -n "$GIT_POST_SUCCESS_SLEEP" ]; then sleep "$GIT_POST_SUCCESS_SLEEP"; fi
  if [ "$GIT_POST_SUCCESS_FAIL" = "1" ]; then exit 42; fi
fi
exit "$status"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git", "FAIL_MODE": mode, "GIT_POST_SUCCESS_FAIL": "1", "GIT_POST_SUCCESS_SLEEP": ""})
        return env

    def post_success_timeout_env(self, mode: str) -> dict:
        env = self.post_success_failure_env(mode)
        env["GIT_POST_SUCCESS_FAIL"] = "0"
        env["GIT_POST_SUCCESS_SLEEP"] = "31"
        return env

    def branch_advance_after_remove_env(self, branch: str, new_sha: str) -> dict:
        wrapper_dir = self.base / "git-wrapper-branch-advance"
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
"$REAL_GIT" "$@"
status=$?
case "$*" in
  *\ worktree\ remove\ *)
    if [ "$status" -eq 0 ]; then "$REAL_GIT" -C "$RACE_REPO" update-ref "refs/heads/$RACE_BRANCH" "$NEW_SHA"; fi ;;
esac
exit "$status"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git", "RACE_REPO": str(self.repo), "RACE_BRANCH": branch, "NEW_SHA": new_sha})
        return env

    def invoke(
        self,
        action: str,
        work_item: str = "REQ-001",
        issue: str = "ISSUE-001-deliver-story",
        target_kind: str = "service",
        service: str = "tiny-service",
        base_branch: str = None,
        base_sha: str = None,
        env: dict = None,
    ) -> dict:
        if base_branch is None:
            base_branch = "master" if target_kind == "workspace" else "main"
        if base_sha is None:
            base_sha = self.workspace_base_sha if target_kind == "workspace" else self.repo_base_sha
        command = [
            sys.executable, str(SCRIPT), action,
            "--workspace-root", str(self.workspace),
            "--work-item", work_item,
            "--issue", issue,
            "--target-kind", target_kind,
            "--base-branch", base_branch,
            "--base-sha", base_sha,
        ]
        if service is not None:
            command.extend(["--service", service])
        proc = subprocess.run(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env=env,
        )
        self.assertTrue(proc.stdout.strip(), proc.stderr)
        output = json.loads(proc.stdout)
        self.assertEqual(set(output), REQUIRED_OUTPUT)
        self.assertEqual(proc.returncode == 0, output["status"] == "PASS")
        return output

    def prepare_ancestral_retired_mixed(self, work_item: str, issue: str) -> dict:
        old_sha = self.git(self.repo, "rev-parse", "refs/heads/main").stdout.strip()
        created = self.invoke("create", work_item=work_item, issue=issue, base_sha=old_sha)
        self.assertEqual(created["status"], "PASS", created)
        target = Path(created["details"]["worktree"])
        marker = target / "advance-{}.txt".format(work_item)
        marker.write_text("advance\n", encoding="utf-8")
        self.git(target, "add", marker.name)
        self.git(target, "commit", "-m", "advance current binding")
        current_sha = self.git(target, "rev-parse", "HEAD").stdout.strip()
        self.git(self.repo, "reset", "--hard", current_sha)
        branch = created["details"]["branch"]
        identity = "refs/dsh/issue-bases/{}/{}/{}/service/tiny-service/main".format(work_item, issue, branch)
        self.git(self.repo, "update-ref", identity, current_sha, old_sha)
        retired_head, retired_base = (
            "refs/dsh/retired-topic-bindings/{}/{}/service/tiny-service/main".format(kind, branch)
            for kind in ("heads", "bases")
        )
        self.git(self.repo, "update-ref", retired_head, old_sha)
        self.git(self.repo, "update-ref", retired_base, old_sha)
        return {"old": old_sha, "current": current_sha, "target": target, "branch": branch, "identity": identity, "retired_head": retired_head, "retired_base": retired_base}

    def test_namespace_hooks_and_all_retired_owners_are_blocked_except_migration(self) -> None:
        hooks = self.base / "hooks"
        hooks.mkdir()
        reference_marker = self.base / "reference-hook-ran"
        checkout_marker = self.base / "checkout-hook-ran"
        for name, marker in (("reference-transaction", reference_marker), ("post-checkout", checkout_marker)):
            hook = hooks / name
            hook.write_text("#!/bin/sh\nprintf ran > '{}'\n".format(marker), encoding="utf-8")
            hook.chmod(0o755)
        self.git(self.repo, "config", "core.hooksPath", str(hooks))
        env = os.environ.copy()
        env["GIT_NAMESPACE"] = "hidden"
        created = self.invoke("create", issue="ISSUE-090-hook-safe", env=env)
        self.assertEqual(created["status"], "PASS", created)
        self.assertFalse(reference_marker.exists())
        self.assertFalse(checkout_marker.exists())

        work_item = "REQ-091"
        issue = "ISSUE-091-retired-owner"
        branch = "feature/retired-owner"
        suffix = "{}/service/tiny-service/main".format(branch)
        head = self.git(self.repo, "rev-parse", "refs/heads/main").stdout.strip()
        markers = (
            "refs/dsh/retired-topic-bindings/heads/{}/{}/{}".format(work_item, issue, suffix),
            "refs/dsh/retired-topic-bindings/heads/REQ-999/ISSUE-999-foreign/{}".format(suffix),
            "refs/dsh/retired-topic-bindings/heads/{}".format(suffix),
        )
        for marker in markers:
            self.git(self.repo, "update-ref", marker, head)
            for action in ("create", "inspect", "cleanup"):
                blocked = self.invoke(action, work_item=work_item, issue=issue)
                self.assertEqual(blocked["status"], "BLOCKED", (marker, action, blocked))
            self.git(self.repo, "update-ref", "--no-deref", "-d", marker)

        symbolic = "refs/dsh/retired-topic-bindings/heads/{}".format(suffix)
        self.git(self.repo, "symbolic-ref", symbolic, "refs/heads/main")
        main_before = self.git(self.repo, "rev-parse", "refs/heads/main").stdout.strip()
        blocked = self.invoke("create", work_item=work_item, issue=issue)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(self.git(self.repo, "symbolic-ref", symbolic).stdout.strip(), "refs/heads/main")
        self.assertEqual(self.git(self.repo, "rev-parse", "refs/heads/main").stdout.strip(), main_before)

    def test_parallel_lifecycle_dirty_guard_and_code_test_evidence(self) -> None:
        with ThreadPoolExecutor(max_workers=2) as pool:
            futures = [
                pool.submit(self.invoke, "create", issue="ISSUE-001-deliver-story"),
                pool.submit(self.invoke, "create", issue="ISSUE-002-deliver-story-async"),
            ]
            created = [future.result() for future in futures]
        self.assertEqual([item["status"] for item in created], ["PASS", "PASS"])

        first = self.workspace / "worktrees" / "REQ-001" / "ISSUE-001-deliver-story-tiny-service"
        second = self.workspace / "worktrees" / "REQ-001" / "ISSUE-002-deliver-story-async-tiny-service"
        self.assertTrue(first.is_dir())
        self.assertTrue(second.is_dir())
        self.assertEqual(self.invoke("create")["changed_targets"], [])
        inspected = self.invoke("inspect")
        self.assertIn('"clean": true', inspected["summary"])
        self.assertRegex(inspected["summary"], r'"head": "[0-9a-f]{40,64}"')
        self.assertRegex(inspected["details"]["head"], r"^[0-9a-f]{40,64}$")
        self.assertTrue(any("for-each-ref + symbolic-ref refs/heads" in item["source"] for item in inspected["evidence"]))
        for command in ("--show-toplevel", "--git-common-dir", "symbolic-ref", "worktree list"):
            self.assertTrue(any(command in item["source"] for item in inspected["evidence"]))

        code = first / "increment.py"
        test = first / "test_increment.py"
        code.write_text("def increment(value):\n    return value + 1\n", encoding="utf-8")
        test.write_text(
            "import unittest\nfrom increment import increment\n\n"
            "class IncrementTest(unittest.TestCase):\n"
            "    def test_increment(self):\n"
            "        self.assertEqual(increment(1), 2)\n",
            encoding="utf-8",
        )
        tests = subprocess.run(
            [sys.executable, "-m", "unittest", "-v", "test_increment.py"],
            cwd=str(first),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(tests.returncode, 0, tests.stdout + tests.stderr)
        status = self.git(first, "status", "--porcelain", "--untracked-files=all").stdout.splitlines()
        self.assertEqual(status, ["?? increment.py", "?? test_increment.py"])
        blocked = self.invoke("cleanup")
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertIn("dirty", blocked["error"]["cause"])
        self.assertTrue(blocked["evidence"])

        code.unlink()
        test.unlink()
        (first / "value.py").write_text("VALUE = 2\n", encoding="utf-8")
        self.assertEqual(self.invoke("cleanup")["status"], "BLOCKED")
        (first / "value.py").write_text("VALUE = 1\n", encoding="utf-8")
        staged = first / "staged.py"
        staged.write_text("STAGED = True\n", encoding="utf-8")
        self.git(first, "add", "staged.py")
        self.assertEqual(self.invoke("cleanup")["status"], "BLOCKED")
        self.git(first, "restore", "--staged", "staged.py")
        staged.unlink()

        cleaned = self.invoke("cleanup")
        self.assertEqual(cleaned["status"], "PASS")
        self.assertGreaterEqual(
            sum("worktree list" in item["source"] for item in cleaned["evidence"]),
            2,
        )
        self.git(self.repo, "show-ref", "--verify", "refs/heads/feature/deliver-story")
        self.assertEqual(self.invoke("cleanup")["changed_targets"], [])
        self.assertEqual(self.invoke("cleanup", issue="ISSUE-002-deliver-story-async")["status"], "PASS")

    def test_invalid_identifiers_and_symlink_escape_are_blocked(self) -> None:
        invalid = [
            {"work_item": "../REQ-001"},
            {"work_item": "/tmp/REQ-001"},
            {"work_item": "REQ-01"},
            {"issue": "issue-001"},
            {"issue": "ISSUE-001"},
            {"issue": "ISSUE-01-retry-sandbox"},
            {"issue": "ISSUE-001-Retry_Sandbox"},
            {"issue": "../ISSUE-001-retry-sandbox"},
            {"service": "Tiny_Service"},
            {"service": "../tiny-service"},
        ]
        for fields in invalid:
            with self.subTest(fields=fields):
                self.assertEqual(self.invoke("create", **fields)["status"], "BLOCKED")

        outside_repo = self.base / "outside-repo"
        outside_repo.mkdir()
        (self.workspace / "repos" / "escape-service").symlink_to(outside_repo, target_is_directory=True)
        escaped_repo = self.invoke("create", service="escape-service")
        self.assertEqual(escaped_repo["status"], "BLOCKED")
        self.assertIn("越过", escaped_repo["error"]["cause"])

        outside_worktree = self.base / "outside-worktree"
        outside_worktree.mkdir()
        (self.workspace / "worktrees" / "REQ-002").symlink_to(outside_worktree, target_is_directory=True)
        escaped_worktree = self.invoke("create", work_item="REQ-002")
        self.assertEqual(escaped_worktree["status"], "BLOCKED")
        self.assertIn("越过", escaped_worktree["error"]["cause"])

        collision = self.workspace / "worktrees" / "REQ-003" / "ISSUE-003-path-collision-tiny-service"
        collision.mkdir(parents=True)
        collided = self.invoke("create", work_item="REQ-003", issue="ISSUE-003-path-collision")
        self.assertEqual(collided["status"], "BLOCKED")
        self.assertTrue(any("--show-toplevel" in item["source"] for item in collided["evidence"]))

    def test_branch_registration_conflict_and_wrong_branch_are_blocked(self) -> None:
        work_item = "REQ-003"
        issue = "ISSUE-003-registration-conflict"
        self.assertEqual(self.invoke("create", work_item=work_item, issue=issue)["status"], "PASS")
        target = self.workspace / "worktrees" / work_item / "{}-tiny-service".format(issue)
        moved = self.base / "moved-worktree"
        self.git(self.repo, "worktree", "move", str(target), str(moved))
        conflict = self.invoke(
            "create", work_item="REQ-005", issue="ISSUE-005-registration-conflict"
        )
        self.assertEqual(conflict["status"], "BLOCKED")
        self.assertEqual(conflict["error"]["location"], "identity_refs")
        self.assertTrue(any("for-each-ref" in item["source"] for item in conflict["evidence"]))
        self.git(self.repo, "worktree", "remove", str(moved))

        work_item = "REQ-004"
        issue = "ISSUE-004-wrong-branch-check"
        created = self.invoke("create", work_item=work_item, issue=issue)
        self.assertEqual(created["status"], "PASS")
        target = Path(created["details"]["worktree"])
        expected = created["details"]["branch"]
        self.git(target, "switch", "-c", "unexpected-branch")
        wrong = self.invoke("inspect", work_item=work_item, issue=issue)
        self.assertEqual(wrong["status"], "BLOCKED")
        self.assertTrue(any("symbolic-ref" in item["source"] for item in wrong["evidence"]))
        self.git(target, "switch", expected)
        self.assertEqual(self.invoke("cleanup", work_item=work_item, issue=issue)["status"], "PASS")

    def test_full_identity_prevents_cross_work_item_branch_inheritance(self) -> None:
        first = self.invoke("create", work_item="REQ-010", issue="ISSUE-010-shared-topic")
        self.assertEqual(first["status"], "PASS")
        for action in ("create", "inspect", "cleanup", "migrate-retired-binding"):
            with self.subTest(action=action):
                foreign = self.invoke(action, work_item="REQ-011", issue="ISSUE-011-shared-topic")
                self.assertEqual(foreign["status"], "BLOCKED")
                self.assertEqual(foreign["error"]["location"], "identity_refs")
        self.assertEqual(self.invoke("cleanup", work_item="REQ-010", issue="ISSUE-010-shared-topic")["status"], "PASS")

    def test_nonempty_grafts_blocks_ancestry_checks(self) -> None:
        created = self.invoke("create", work_item="REQ-012", issue="ISSUE-012-graft-guard")
        self.assertEqual(created["status"], "PASS")
        grafts = self.repo / ".git" / "info" / "grafts"
        grafts.write_text("{} {}\n".format(created["details"]["head"], self.repo_base_sha), encoding="ascii")
        blocked = self.invoke("inspect", work_item="REQ-012", issue="ISSUE-012-graft-guard")
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["error"]["location"], "git.replacement_state")

    def test_legacy_topic_requires_explicit_identity_migration(self) -> None:
        work_item = "REQ-020"
        issue = "ISSUE-020-legacy-topic"
        branch = "feature/legacy-topic"
        target = self.workspace / "worktrees" / work_item / "{}-tiny-service".format(issue)
        target.parent.mkdir()
        self.git(self.repo, "worktree", "add", "-b", branch, str(target), self.repo_base_sha)
        legacy = "refs/dsh/issue-bases/{}/service/tiny-service/main".format(branch)
        self.git(self.repo, "update-ref", legacy, self.repo_base_sha)
        (target / "legacy-commit.txt").write_text("must remain archived\n", encoding="utf-8")
        self.git(target, "add", "legacy-commit.txt")
        self.git(target, "commit", "-m", "legacy topic commit")
        retired_head = self.git(target, "rev-parse", "HEAD").stdout.strip()
        prepared = self.invoke("cleanup", work_item=work_item, issue=issue)
        self.assertEqual(prepared["status"], "BLOCKED")
        self.assertIn("migrate-retired-binding", prepared["next_action"])
        retired_ref = "refs/dsh/retired-topic-bindings/heads/{}/{}/{}/service/tiny-service/main".format(work_item, issue, branch)
        self.assertEqual(self.git(self.repo, "rev-parse", retired_ref).stdout.strip(), retired_head)
        self.assertEqual(self.invoke("create", work_item=work_item, issue=issue)["status"], "BLOCKED")
        wrong = self.invoke("cleanup", work_item="REQ-021", issue="ISSUE-021-legacy-topic")
        self.assertEqual(wrong["status"], "BLOCKED")
        migrated = self.invoke("migrate-retired-binding", work_item=work_item, issue=issue)
        self.assertEqual(migrated["status"], "PASS", migrated)
        identity = "refs/dsh/issue-bases/{}/{}/{}/service/tiny-service/main".format(work_item, issue, branch)
        self.assertEqual(self.git(self.repo, "rev-parse", identity).stdout.strip(), self.repo_base_sha)
        self.assertNotEqual(subprocess.run(["git", "-C", str(self.repo), "show-ref", "--verify", "--quiet", retired_ref], check=False).returncode, 0)
        cleaned = self.invoke("cleanup", work_item=work_item, issue=issue)
        self.assertEqual(cleaned["status"], "PASS", cleaned)
        self.assertEqual(cleaned["details"]["observed_branch_head"], retired_head)
        self.assertEqual(self.git(self.repo, "rev-parse", "refs/heads/{}".format(branch)).stdout.strip(), retired_head)

    def test_mixed_identity_and_retired_markers_block_create_and_migration(self) -> None:
        created = self.invoke("create", work_item="REQ-022", issue="ISSUE-022-mixed-retired")
        self.assertEqual(created["status"], "PASS")
        branch = created["details"]["branch"]
        head = created["details"]["head"]
        retired_head = "refs/dsh/retired-topic-bindings/heads/REQ-022/ISSUE-022-mixed-retired/{}/service/tiny-service/main".format(branch)
        retired_base = "refs/dsh/retired-topic-bindings/bases/REQ-022/ISSUE-022-mixed-retired/{}/service/tiny-service/main".format(branch)
        self.git(self.repo, "update-ref", retired_head, head)
        self.git(self.repo, "update-ref", retired_base, self.repo_base_sha)
        self.assertEqual(self.invoke("create", work_item="REQ-022", issue="ISSUE-022-mixed-retired")["status"], "BLOCKED")
        wrong = self.invoke("create", work_item="REQ-025", issue="ISSUE-025-mixed-retired")
        self.assertEqual(wrong["status"], "BLOCKED")
        self.assertEqual(wrong["error"]["location"], "identity_refs")
        migrated = self.invoke("migrate-retired-binding", work_item="REQ-022", issue="ISSUE-022-mixed-retired")
        self.assertEqual(migrated["status"], "BLOCKED")
        self.assertIn("唯一完整", migrated["summary"])

    def test_historical_mixed_retry_migrates_old_ancestor_pair_without_moving_current_refs(self) -> None:
        work_item = "REQ-026"
        issue = "ISSUE-026-mixed-retry-ancestor"
        state = self.prepare_ancestral_retired_mixed(work_item, issue)
        unrelated_ref = "refs/dsh/retired-topic-bindings/heads/feature/unrelated/service/tiny-service/main"
        self.git(self.repo, "update-ref", unrelated_ref, state["old"])

        migrated = self.invoke("migrate-retired-binding", work_item=work_item, issue=issue, base_sha=state["current"])
        self.assertEqual(migrated["status"], "PASS", migrated)
        self.assertNotEqual(state["old"], state["current"])
        self.assertEqual(self.git(self.repo, "merge-base", "--is-ancestor", state["old"], state["current"]).returncode, 0)
        self.assertEqual(self.git(self.repo, "rev-parse", "refs/heads/{}".format(state["branch"])).stdout.strip(), state["current"])
        self.assertEqual(self.git(self.repo, "rev-parse", state["identity"]).stdout.strip(), state["current"])
        self.assertEqual(self.git(self.repo, "rev-parse", unrelated_ref).stdout.strip(), state["old"])
        for ref in (state["retired_head"], state["retired_base"]):
            self.assertNotEqual(subprocess.run(["git", "-C", str(self.repo), "show-ref", "--verify", "--quiet", ref], check=False).returncode, 0)

    def test_historical_mixed_retry_rejects_unequal_nonancestor_and_current_mismatches(self) -> None:
        cases = ("wrong-work-item", "dirty", "branch-mismatch", "identity-mismatch", "base-mismatch", "unequal-pair", "nonancestor")
        for number, case in enumerate(cases, start=270):
            work_item = "REQ-{:03d}".format(number)
            issue = "ISSUE-{:03d}-mixed-{}".format(number, case)
            state = self.prepare_ancestral_retired_mixed(work_item, issue)
            invoke_fields = {"work_item": work_item, "issue": issue, "base_sha": state["current"]}
            expected_retired = state["old"]
            if case == "wrong-work-item":
                invoke_fields.update(work_item="REQ-999", issue="ISSUE-999-mixed-{}".format(case))
            elif case == "dirty":
                (state["target"] / "dirty.txt").write_text("dirty\n", encoding="utf-8")
            elif case == "branch-mismatch":
                tree = self.git(self.repo, "rev-parse", "{}^{{tree}}".format(state["current"])).stdout.strip()
                advanced = self.git(self.repo, "commit-tree", tree, "-m", "branch divergence").stdout.strip()
                self.git(self.repo, "update-ref", "refs/heads/{}".format(state["branch"]), advanced, state["current"])
            elif case == "identity-mismatch":
                self.git(self.repo, "update-ref", state["identity"], state["old"], state["current"])
            elif case == "base-mismatch":
                invoke_fields["base_sha"] = state["old"]
            elif case == "unequal-pair":
                self.git(self.repo, "update-ref", state["retired_base"], state["current"], state["old"])
            else:
                tree = self.git(self.repo, "rev-parse", "{}^{{tree}}".format(state["current"])).stdout.strip()
                expected_retired = self.git(self.repo, "commit-tree", tree, "-m", "unrelated retired pair").stdout.strip()
                self.git(self.repo, "update-ref", state["retired_head"], expected_retired, state["old"])
                self.git(self.repo, "update-ref", state["retired_base"], expected_retired, state["old"])

            blocked = self.invoke("migrate-retired-binding", **invoke_fields)
            self.assertEqual(blocked["status"], "BLOCKED", (case, blocked))
            self.assertEqual(self.git(self.repo, "rev-parse", state["retired_head"]).stdout.strip(), expected_retired)

    def test_historical_mixed_retry_reconciles_nonzero_and_timeout(self) -> None:
        for number, env in ((280, self.post_success_failure_env("update-ref")), (281, self.post_success_timeout_env("update-ref"))):
            work_item = "REQ-{:03d}".format(number)
            issue = "ISSUE-{:03d}-mixed-reconcile-{}".format(number, number)
            state = self.prepare_ancestral_retired_mixed(work_item, issue)
            failed = self.invoke("migrate-retired-binding", work_item=work_item, issue=issue, base_sha=state["current"], env=env)
            self.assertEqual(failed["status"], "FAIL", failed)
            self.assertEqual(failed["details"]["branch_sha"], state["current"])
            self.assertEqual(failed["details"]["identity_sha"], state["current"])
            self.assertFalse(failed["details"]["retired_marker_refs"])
            self.assertEqual(self.invoke("migrate-retired-binding", work_item=work_item, issue=issue, base_sha=state["current"])["status"], "PASS")

    def test_migration_requires_clean_registered_exact_worktree(self) -> None:
        work_item = "REQ-023"
        issue = "ISSUE-023-dirty-migration"
        branch = "feature/dirty-migration"
        target = self.workspace / "worktrees" / work_item / "{}-tiny-service".format(issue)
        target.parent.mkdir()
        self.git(self.repo, "worktree", "add", "-b", branch, str(target), self.repo_base_sha)
        legacy = "refs/dsh/issue-bases/{}/service/tiny-service/main".format(branch)
        self.git(self.repo, "update-ref", legacy, self.repo_base_sha)
        self.assertEqual(self.invoke("cleanup", work_item=work_item, issue=issue)["status"], "BLOCKED")
        (target / "dirty.txt").write_text("dirty\n", encoding="utf-8")
        self.assertEqual(self.invoke("migrate-retired-binding", work_item=work_item, issue=issue)["status"], "BLOCKED")
        (target / "dirty.txt").unlink()
        self.assertEqual(self.invoke("migrate-retired-binding", work_item=work_item, issue=issue)["status"], "PASS")

    def test_retirement_nonzero_reconciles_only_through_explicit_migration(self) -> None:
        work_item = "REQ-130"
        issue = "ISSUE-130-retire-update-ref"
        branch = "feature/retire-update-ref"
        target = self.workspace / "worktrees" / work_item / "{}-tiny-service".format(issue)
        target.parent.mkdir()
        self.git(self.repo, "worktree", "add", "-b", branch, str(target), self.repo_base_sha)
        legacy = "refs/dsh/issue-bases/{}/service/tiny-service/main".format(branch)
        self.git(self.repo, "update-ref", legacy, self.repo_base_sha)
        failed = self.invoke("cleanup", work_item=work_item, issue=issue, env=self.post_success_failure_env("update-ref"))
        self.assertEqual(failed["status"], "FAIL")
        self.assertTrue(target.exists())
        self.assertTrue(any("retired-topic-bindings" in item for item in failed["changed_targets"]))
        self.assertEqual(self.invoke("cleanup", work_item=work_item, issue=issue)["status"], "BLOCKED")
        self.assertEqual(self.invoke("migrate-retired-binding", work_item=work_item, issue=issue)["status"], "PASS")
        self.assertEqual(self.invoke("cleanup", work_item=work_item, issue=issue)["status"], "PASS")

    def test_missing_target_identityless_legacy_cannot_start_retirement(self) -> None:
        work_item = "REQ-140"
        issue = "ISSUE-140-missing-target-retirement"
        branch = "feature/missing-target-retirement"
        target = self.workspace / "worktrees" / work_item / "{}-tiny-service".format(issue)
        target.parent.mkdir()
        self.git(self.repo, "worktree", "add", "-b", branch, str(target), self.repo_base_sha)
        legacy = "refs/dsh/issue-bases/{}/service/tiny-service/main".format(branch)
        self.git(self.repo, "update-ref", legacy, self.repo_base_sha)
        self.git(self.repo, "worktree", "remove", str(target))
        blocked = self.invoke("cleanup", work_item=work_item, issue=issue)
        self.assertEqual(blocked["status"], "BLOCKED", blocked)
        self.assertFalse(target.exists())
        self.assertEqual(subprocess.run(["git", "-C", str(self.repo), "show-ref", "--verify", "--quiet", legacy], check=False).returncode, 0)
        self.assertFalse(any("retired-topic-bindings" in item for item in blocked["changed_targets"]))

    def test_cleanup_fails_if_branch_advances_after_remove(self) -> None:
        work_item = "REQ-024"
        issue = "ISSUE-024-branch-advance"
        created = self.invoke("create", work_item=work_item, issue=issue)
        self.assertEqual(created["status"], "PASS")
        head = created["details"]["head"]
        tree = self.git(self.repo, "rev-parse", "{}^{{tree}}".format(head)).stdout.strip()
        advanced = self.git(self.repo, "commit-tree", tree, "-p", head, "-m", "advance after remove").stdout.strip()
        failed = self.invoke("cleanup", work_item=work_item, issue=issue, env=self.branch_advance_after_remove_env(created["details"]["branch"], advanced))
        self.assertEqual(failed["status"], "FAIL")
        self.assertIn("Branch HEAD", failed["summary"])
        self.assertEqual(failed["details"]["observed_branch_head"], advanced)

    def test_all_branch_mappings_and_unbounded_sequence(self) -> None:
        mappings = {
            "REQ": "feature",
            "BUG": "feature",
            "INC": "feature",
            "DEBT": "feature",
            "MAINT": "feature",
        }
        for number, (prefix, branch_type) in enumerate(mappings.items(), start=1000):
            work_item = "{}-{}".format(prefix, number)
            issue_topic = "semantic-change-{}".format(number)
            issue = "ISSUE-{}-{}".format(number, issue_topic)
            with self.subTest(work_item=work_item):
                created = self.invoke("create", work_item=work_item, issue=issue)
                expected = "{}/{}".format(branch_type, issue_topic)
                self.assertEqual(created["status"], "PASS")
                self.assertEqual(created["details"]["branch"], expected)
                self.assertEqual(self.invoke("cleanup", work_item=work_item, issue=issue)["status"], "PASS")

    def test_date_requirement_workspace_protocol_target(self) -> None:
        work_item = "REQ-20260820-simplify-workflow"
        issue = "ISSUE-20260820-update-git-rules"
        created = self.invoke("create", work_item=work_item, issue=issue, target_kind="workspace", service=None)
        self.assertEqual(created["status"], "PASS")
        self.assertEqual(created["details"]["repo"], str(self.workspace.resolve()))
        self.assertEqual(created["details"]["branch"], "feature/update-git-rules")
        self.assertEqual(self.invoke("inspect", work_item=work_item, issue=issue, target_kind="workspace", service=None)["status"], "PASS")
        self.assertEqual(self.invoke("cleanup", work_item=work_item, issue=issue, target_kind="workspace", service=None)["status"], "PASS")

    def test_base_binding_survives_base_advancement_and_rejects_mismatch(self) -> None:
        created = self.invoke("create")
        self.assertEqual(created["status"], "PASS")
        (self.repo / "advance.txt").write_text("advance\n", encoding="utf-8")
        self.git(self.repo, "add", "advance.txt")
        self.git(self.repo, "commit", "-m", "advance base")
        advanced = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(self.invoke("inspect")["status"], "PASS")
        self.assertEqual(self.invoke("inspect", base_sha=advanced)["status"], "BLOCKED")
        binding = "refs/dsh/issue-bases/REQ-001/ISSUE-001-deliver-story/feature/deliver-story/service/tiny-service/main"
        legacy = "refs/dsh/issue-bases/feature/deliver-story/service/tiny-service/main"
        self.git(self.repo, "update-ref", binding, advanced)
        self.git(self.repo, "update-ref", legacy, self.repo_base_sha)
        mismatched = self.invoke("cleanup")
        self.assertEqual(mismatched["status"], "BLOCKED")
        self.assertIn("身份绑定存在", mismatched["error"]["cause"])
        self.git(self.repo, "update-ref", binding, self.repo_base_sha)
        self.git(self.repo, "update-ref", "-d", legacy)
        self.git(self.repo, "update-ref", "-d", binding)
        self.assertEqual(self.invoke("inspect")["status"], "BLOCKED")

    def test_base_branch_race_fails_atomically_without_issue_refs(self) -> None:
        tree = self.git(self.repo, "rev-parse", "HEAD^{tree}").stdout.strip()
        alternate = self.git(self.repo, "commit-tree", tree, "-p", self.repo_base_sha, "-m", "race").stdout.strip()
        issue = "ISSUE-004-base-race"
        failed = self.invoke("create", issue=issue, env=self.base_race_env(alternate))
        self.assertEqual(failed["status"], "FAIL")
        for ref in ("refs/heads/feature/base-race", "refs/dsh/issue-bases/REQ-001/ISSUE-004-base-race/feature/base-race/service/tiny-service/main"):
            checked = subprocess.run(["git", "-C", str(self.repo), "show-ref", "--verify", "--quiet", ref], check=False)
            self.assertEqual(checked.returncode, 1)
        self.assertEqual(failed["changed_targets"], [])

    def test_update_ref_success_then_error_reports_observed_refs(self) -> None:
        issue = "ISSUE-005-ref-reconcile"
        failed = self.invoke("create", issue=issue, env=self.post_success_failure_env("update-ref"))
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual(failed["details"]["observed_branch_sha"], self.repo_base_sha)
        self.assertEqual(failed["details"]["observed_binding_sha"], self.repo_base_sha)
        self.assertFalse(failed["details"]["target_exists"])
        self.assertFalse(failed["details"]["worktree_registered"])
        self.assertEqual(
            failed["changed_targets"],
            [
                "refs/heads/feature/ref-reconcile@{}".format(self.repo_base_sha),
                "refs/dsh/issue-bases/REQ-001/ISSUE-005-ref-reconcile/feature/ref-reconcile/service/tiny-service/main@{}".format(self.repo_base_sha),
            ],
        )
        self.assertIn("禁止盲目重试", failed["next_action"])

    def test_worktree_add_success_then_error_reports_target_and_registration(self) -> None:
        issue = "ISSUE-006-worktree-reconcile"
        failed = self.invoke("create", issue=issue, env=self.post_success_failure_env("worktree-add"))
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual(failed["details"]["observed_branch_sha"], self.repo_base_sha)
        self.assertEqual(failed["details"]["observed_binding_sha"], self.repo_base_sha)
        self.assertTrue(failed["details"]["target_exists"])
        self.assertTrue(failed["details"]["worktree_registered"])
        target = str((self.workspace / "worktrees/REQ-001/{}-tiny-service".format(issue)).resolve())
        self.assertEqual(
            failed["changed_targets"],
            [
                "refs/heads/feature/worktree-reconcile@{}".format(self.repo_base_sha),
                "refs/dsh/issue-bases/REQ-001/ISSUE-006-worktree-reconcile/feature/worktree-reconcile/service/tiny-service/main@{}".format(self.repo_base_sha),
                "worktree-registration:{}".format(target),
                target,
            ],
        )
        self.assertIn("禁止盲目重试", failed["next_action"])
        self.assertEqual(self.invoke("inspect", issue=issue)["status"], "PASS")

    def test_update_ref_timeout_after_side_effect_reports_observed_refs(self) -> None:
        issue = "ISSUE-007-ref-timeout-reconcile"
        failed = self.invoke("create", issue=issue, env=self.post_success_timeout_env("update-ref"))
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual(failed["details"]["observed_branch_sha"], self.repo_base_sha)
        self.assertEqual(failed["details"]["observed_binding_sha"], self.repo_base_sha)
        self.assertFalse(failed["details"]["target_exists"])
        self.assertFalse(failed["details"]["worktree_registered"])
        self.assertEqual(
            failed["changed_targets"],
            [
                "refs/heads/feature/ref-timeout-reconcile@{}".format(self.repo_base_sha),
                "refs/dsh/issue-bases/REQ-001/ISSUE-007-ref-timeout-reconcile/feature/ref-timeout-reconcile/service/tiny-service/main@{}".format(self.repo_base_sha),
            ],
        )
        self.assertTrue(any("timeout=30s" in item["reference"] for item in failed["evidence"]))

    def test_worktree_add_timeout_after_side_effect_reports_path_and_registration(self) -> None:
        issue = "ISSUE-008-worktree-timeout-reconcile"
        failed = self.invoke("create", issue=issue, env=self.post_success_timeout_env("worktree-add"))
        target = str((self.workspace / "worktrees/REQ-001/{}-tiny-service".format(issue)).resolve())
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual(failed["details"]["observed_branch_sha"], self.repo_base_sha)
        self.assertEqual(failed["details"]["observed_binding_sha"], self.repo_base_sha)
        self.assertTrue(failed["details"]["target_exists"])
        self.assertTrue(failed["details"]["worktree_registered"])
        self.assertEqual(failed["details"]["worktree"], target)
        self.assertEqual(
            failed["changed_targets"],
            [
                "refs/heads/feature/worktree-timeout-reconcile@{}".format(self.repo_base_sha),
                "refs/dsh/issue-bases/REQ-001/ISSUE-008-worktree-timeout-reconcile/feature/worktree-timeout-reconcile/service/tiny-service/main@{}".format(self.repo_base_sha),
                "worktree-registration:{}".format(target),
                target,
            ],
        )
        self.assertTrue(any("timeout=30s" in item["reference"] for item in failed["evidence"]))
        self.assertEqual(self.invoke("inspect", issue=issue)["status"], "PASS")

    def test_target_kind_is_explicit_and_service_named_workspace_is_unambiguous(self) -> None:
        self.assertEqual(self.invoke("inspect", target_kind="workspace", service="workspace")["status"], "BLOCKED")
        service_repo = self.workspace / "repos" / "workspace"
        service_repo.mkdir()
        self.git(service_repo, "init")
        self.git(service_repo, "config", "user.email", "local-test@example.invalid")
        self.git(service_repo, "config", "user.name", "Local Test")
        (service_repo / "README.md").write_text("service\n", encoding="utf-8")
        self.git(service_repo, "add", "README.md")
        self.git(service_repo, "commit", "-m", "initial")
        self.git(service_repo, "branch", "-M", "main")
        service_sha = self.git(service_repo, "rev-parse", "HEAD").stdout.strip()
        created = self.invoke("create", issue="ISSUE-002-service-workspace", service="workspace", base_sha=service_sha)
        self.assertEqual(created["status"], "PASS")
        self.assertIn("-service-workspace", created["details"]["worktree"])
        workspace = self.invoke("create", issue="ISSUE-003-outer-workspace", target_kind="workspace", service=None)
        self.assertEqual(workspace["status"], "PASS")
        self.assertNotEqual(created["details"]["repo"], workspace["details"]["repo"])

    def test_legacy_work_item_accepts_eight_digit_issue_sequence(self) -> None:
        issue = "ISSUE-20260230-eight-digit-sequence"
        created = self.invoke("create", issue=issue)
        self.assertEqual(created["status"], "PASS")
        self.assertEqual(created["details"]["branch"], "feature/eight-digit-sequence")
        self.assertEqual(self.invoke("cleanup", issue=issue)["status"], "PASS")

    def test_invalid_dates_cross_family_and_partial_base_are_blocked(self) -> None:
        cases = [
            ("REQ-20260230-bad-date", "ISSUE-20260820-valid-date"),
            ("REQ-20260820-valid", "ISSUE-20261301-bad-date"),
            ("REQ-20260820-valid", "ISSUE-001-legacy"),
        ]
        for work_item, issue in cases:
            with self.subTest(work_item=work_item, issue=issue):
                self.assertEqual(self.invoke("inspect", work_item=work_item, issue=issue)["status"], "BLOCKED")
        self.assertEqual(self.invoke("inspect", base_sha=self.repo_base_sha[:12])["status"], "BLOCKED")

    def test_missing_git_is_not_configured(self) -> None:
        env = os.environ.copy()
        env["PATH"] = ""
        output = self.invoke("inspect", env=env)
        self.assertEqual(output["status"], "NOT_CONFIGURED")
        self.assertEqual(output["error"]["location"], "runtime.git")


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(WorktreeSkillTest)
    completed = unittest.TextTestRunner(verbosity=2).run(suite)
    if completed.wasSuccessful():
        print(
            json.dumps(
                {
                    "capability": "issue-worktree",
                    "status": "PASS",
                    "evidence": [
                        "两个同 Work Item/Service 的 Issue Worktree 可独立创建",
                        "Worktree 内最小代码与 unittest 已真实运行通过",
                        "变更范围自审仅发现预期代码与测试",
                        "dirty cleanup 被拒绝，clean cleanup 幂等且 Branch 保留",
                    ],
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )
    sys.exit(0 if completed.wasSuccessful() else 1)
