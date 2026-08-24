#!/usr/bin/env python3
"""对抗验收冻结 Tree master path guard。"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("master_path_guard.py")
ALLOWED = ("work/README.md", "work/requirements/README.md", "work/bugs/README.md", "work/incidents/README.md", "work/tech-debt/README.md", "work/maintenance/README.md")
BRANCH = "feature/guard"
REPOSITORY_ROOT = SCRIPT.parents[4]

class MasterPathGuardTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="master-path-guard-")
        self.root = Path(self.temporary.name)
        self.repo = self.root / "repo"
        self.worktree = self.repo / "worktrees/REQ-001/ISSUE-001-guard-workspace"
        self.repo.mkdir()
        self.worktree.parent.mkdir(parents=True)
        self.git(self.repo, "init")
        self.git(self.repo, "config", "user.email", "test@example.invalid")
        self.git(self.repo, "config", "user.name", "Test")
        (self.repo / "README.md").write_text("base\n", encoding="utf-8")
        (self.repo / ".gitignore").write_text("/worktrees/*\n", encoding="utf-8")
        services = self.repo / "docs/system/services.yaml"
        services.parent.mkdir(parents=True)
        services.write_text("schema_version: 1\nservices: {}\n", encoding="utf-8")
        self.git(self.repo, "add", "README.md", ".gitignore", "docs/system/services.yaml")
        self.git(self.repo, "commit", "-m", "initial")
        self.git(self.repo, "branch", "-M", "master")
        self.base_sha = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.git(self.repo, "worktree", "add", "-b", BRANCH, str(self.worktree), self.base_sha)
        self.bind("master")

    def tearDown(self):
        self.temporary.cleanup()

    def git(self, cwd, *args):
        proc = subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc

    def bind(self, base_branch):
        self.git(self.repo, "update-ref", "refs/dsh/issue-bases/REQ-001/ISSUE-001-guard/{}/workspace/workspace/{}".format(BRANCH, base_branch), self.base_sha)

    def tree(self):
        return self.git(self.worktree, "write-tree").stdout.strip()

    def invoke(self, tree=None, base_branch="master", base_sha=None, repo=None, worktree=None, extra=None, env=None):
        command = [sys.executable, str(SCRIPT), "--repository-root", str(repo or self.repo), "--worktree-root", str(worktree or self.worktree), "--work-item", "REQ-001", "--issue", "ISSUE-001-guard", "--target-kind", "workspace", "--target-id", "workspace", "--issue-branch", BRANCH, "--base-branch", base_branch, "--base-sha", base_sha or self.base_sha, "--tree", tree or self.tree()]
        if extra:
            command.extend(extra)
        proc = subprocess.run(command, capture_output=True, text=True, env=env)
        result = json.loads(proc.stdout)
        self.assertEqual(proc.returncode == 0, result["status"] == "PASS")
        return result

    def test_master_allows_only_protocol_readmes(self):
        for path in ALLOWED:
            target = self.worktree / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# Protocol\n", encoding="utf-8")
        self.git(self.worktree, "add", "work")
        result = self.invoke()
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["details"]["tree"], self.tree())

    def test_master_rejects_executable_symlink_and_gitlink_at_allowed_path(self):
        allowed = self.worktree / "work/README.md"
        allowed.parent.mkdir(parents=True)
        allowed.write_text("# Protocol\n", encoding="utf-8")
        self.git(self.worktree, "add", "work/README.md")
        self.git(self.worktree, "update-index", "--chmod=+x", "work/README.md")
        self.assertEqual(self.invoke()["status"], "BLOCKED")

        self.git(self.worktree, "reset", "--hard", "HEAD")
        allowed.parent.mkdir(parents=True)
        allowed.symlink_to("../README.md")
        self.git(self.worktree, "add", "work/README.md")
        self.assertEqual(self.invoke()["status"], "BLOCKED")

        self.git(self.worktree, "reset", "--hard", "HEAD")
        self.git(self.worktree, "update-index", "--add", "--cacheinfo", "160000,{},work/README.md".format(self.base_sha))
        self.assertEqual(self.invoke()["status"], "BLOCKED")

    def test_master_rejects_instances_and_special_paths_but_verified_business_base_allows(self):
        for path in ("work/requirements/REQ-20260820-example/requirement.md", "work/bugs/BUG-001/bad\nname.md"):
            target = self.worktree / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("blocked\n", encoding="utf-8")
        self.git(self.worktree, "add", "work")
        self.assertEqual(self.invoke()["status"], "BLOCKED")
        self.git(self.repo, "branch", "business", self.base_sha)
        self.bind("business")
        self.assertEqual(self.invoke(base_branch="business")["status"], "PASS")

    def test_master_rejects_nonempty_services_and_concrete_deployment_runbook(self):
        services = self.worktree / "docs/system/services.yaml"
        services.write_text("services:\n  api: https://example.invalid/repo.git\n", encoding="utf-8")
        self.git(self.worktree, "add", "docs/system/services.yaml")
        self.assertEqual(self.invoke()["status"], "BLOCKED")

        self.git(self.worktree, "restore", "--staged", "docs/system/services.yaml")
        self.git(self.worktree, "restore", "docs/system/services.yaml")
        runbook = self.worktree / "docs/runbooks/api-deployment.md"
        runbook.parent.mkdir(parents=True)
        runbook.write_text("# API deployment\n", encoding="utf-8")
        self.git(self.worktree, "add", "docs/runbooks/api-deployment.md")
        self.assertEqual(self.invoke()["status"], "BLOCKED")

    def test_rename_in_is_blocked_and_rename_out_is_allowed(self):
        outside = self.worktree / "outside.txt"
        outside.write_text("outside\n", encoding="utf-8")
        self.git(self.worktree, "add", "outside.txt")
        self.git(self.worktree, "commit", "-m", "outside")
        target = self.worktree / "work/requirements/REQ-20260820-example/requirement.md"
        target.parent.mkdir(parents=True)
        self.git(self.worktree, "mv", "outside.txt", str(target.relative_to(self.worktree)))
        self.assertEqual(self.invoke()["status"], "BLOCKED")
        self.git(self.worktree, "mv", str(target.relative_to(self.worktree)), "outside-again.txt")
        self.assertEqual(self.invoke()["status"], "PASS")

    def test_rejects_repo_subpath_wrong_worktree_fake_base_and_partial_tree(self):
        sub = self.repo / "sub"
        sub.mkdir()
        self.assertEqual(self.invoke(repo=sub)["status"], "BLOCKED")
        other = self.root / "other"
        self.git(self.repo, "worktree", "add", "-b", "feature/other", str(other), self.base_sha)
        self.assertEqual(self.invoke(worktree=other)["status"], "BLOCKED")
        self.assertEqual(self.invoke(base_branch="refs/heads/master")["status"], "BLOCKED")
        self.assertEqual(self.invoke(tree=self.tree()[:12])["status"], "BLOCKED")

    def test_protocol_static_contracts_are_unambiguous(self):
        requirement = (REPOSITORY_ROOT / ".agents/workflows/requirement-delivery.md").read_text(encoding="utf-8")
        planning = (REPOSITORY_ROOT / ".agents/workflows/planning.md").read_text(encoding="utf-8")
        architecture = (REPOSITORY_ROOT / "docs/architecture/agent-engineering-workspace.md").read_text(encoding="utf-8")
        templates = (REPOSITORY_ROOT / ".agents/templates/README.md").read_text(encoding="utf-8")
        solution = (REPOSITORY_ROOT / ".agents/templates/solution.md").read_text(encoding="utf-8")
        milestone = (REPOSITORY_ROOT / ".agents/templates/milestone.md").read_text(encoding="utf-8")
        release = (REPOSITORY_ROOT / ".agents/templates/release.md").read_text(encoding="utf-8")
        self.assertIn("Implementation Delivery 开始前", requirement)
        self.assertIn("pre-implementation", planning)
        self.assertIn("一旦某 Issue 进入 Implementation Delivery", architecture)
        self.assertIn("一个“状态”字段", templates)
        self.assertIn("状态镜像（非权威）", solution)
        self.assertIn("状态镜像（非权威）", milestone)
        self.assertIn("唯一权威生命周期状态", release)
        self.assertNotIn("- 最终状态：", release)

    def test_rejects_bound_but_unrelated_base_commit(self):
        current_tree = self.git(self.repo, "rev-parse", "HEAD^{tree}").stdout.strip()
        unrelated = self.git(self.repo, "commit-tree", current_tree, "-m", "unrelated").stdout.strip()
        self.git(self.repo, "update-ref", "refs/dsh/issue-bases/REQ-001/ISSUE-001-guard/{}/workspace/workspace/master".format(BRANCH), unrelated)
        self.assertEqual(self.invoke(base_sha=unrelated)["status"], "BLOCKED")

    def test_namespace_and_retired_marker_cannot_bypass_master_guard(self):
        env = os.environ.copy()
        env["GIT_NAMESPACE"] = "hidden"
        self.assertEqual(self.invoke(env=env)["status"], "PASS")
        marker = "refs/dsh/retired-topic-bindings/heads/{}/{}/{}/workspace/workspace/master".format("REQ-001", "ISSUE-001-guard", BRANCH)
        self.git(self.repo, "update-ref", marker, self.base_sha)
        self.assertEqual(self.invoke()["status"], "BLOCKED")
        self.git(self.repo, "update-ref", "--no-deref", "-d", marker)
        self.git(self.repo, "symbolic-ref", marker, "refs/heads/master")
        master_before = self.git(self.repo, "rev-parse", "refs/heads/master").stdout.strip()
        self.assertEqual(self.invoke()["status"], "BLOCKED")
        self.assertEqual(self.git(self.repo, "symbolic-ref", marker).stdout.strip(), "refs/heads/master")
        self.assertEqual(self.git(self.repo, "rev-parse", "refs/heads/master").stdout.strip(), master_before)

    def test_tree_replacement_cannot_bypass_guard(self):
        original_tree = self.tree()
        forbidden = self.worktree / "work/requirements/REQ-20260820-hidden/requirement.md"
        forbidden.parent.mkdir(parents=True)
        forbidden.write_text("hidden\n", encoding="utf-8")
        self.git(self.worktree, "add", "work")
        replacement_tree = self.tree()
        self.git(self.repo, "update-ref", "refs/replace/{}".format(original_tree), replacement_tree)
        blocked = self.invoke(tree=original_tree)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["error"]["location"], "git.replacement_state")

if __name__ == "__main__":
    unittest.main(verbosity=2)
