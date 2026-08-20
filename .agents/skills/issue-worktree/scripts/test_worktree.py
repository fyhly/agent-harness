#!/usr/bin/env python3
"""使用 disposable Git Repo 验收 issue-worktree Skill。"""

from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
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

    def invoke(
        self,
        action: str,
        work_item: str = "REQ-001",
        issue: str = "ISSUE-001-deliver-story",
        service: str = "tiny-service",
        env: dict = None,
    ) -> dict:
        proc = subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                action,
                "--workspace-root",
                str(self.workspace),
                "--work-item",
                work_item,
                "--issue",
                issue,
                "--service",
                service,
            ],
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
        self.assertTrue(any("rev-parse HEAD" in item["source"] for item in inspected["evidence"]))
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
        self.assertIn("其他 Worktree", conflict["error"]["cause"])
        self.assertTrue(any("worktree list" in item["source"] for item in conflict["evidence"]))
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

    def test_all_branch_mappings_and_unbounded_sequence(self) -> None:
        mappings = {
            "REQ": "feature",
            "BUG": "fix",
            "INC": "hotfix",
            "DEBT": "refactor",
            "MAINT": "chore",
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
        created = self.invoke("create", work_item=work_item, issue=issue, service="workspace")
        self.assertEqual(created["status"], "PASS")
        self.assertEqual(created["details"]["repo"], str(self.workspace.resolve()))
        self.assertEqual(created["details"]["branch"], "feature/update-git-rules")
        self.assertEqual(self.invoke("inspect", work_item=work_item, issue=issue, service="workspace")["status"], "PASS")
        self.assertEqual(self.invoke("cleanup", work_item=work_item, issue=issue, service="workspace")["status"], "PASS")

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
