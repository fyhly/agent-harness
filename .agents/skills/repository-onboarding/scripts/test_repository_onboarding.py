#!/usr/bin/env python3
"""Disposable Git integration tests for repository_onboarding.py."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("repository_onboarding.py")


def git(*args: str, cwd: Path = None) -> str:
    proc = subprocess.run(
        ["git"] + list(args),
        cwd=None if cwd is None else str(cwd),
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
    )
    if proc.returncode != 0:
        raise AssertionError("git {} failed: {}".format(" ".join(args), proc.stderr))
    return proc.stdout.strip()


class RepositoryOnboardingTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.workspace = self.base / "workspace"
        (self.workspace / "repos").mkdir(parents=True)
        (self.workspace / "worktrees").mkdir()
        (self.workspace / "docs" / "system").mkdir(parents=True)
        (self.workspace / "docs" / "runbooks").mkdir(parents=True)
        self.config = self.workspace / "docs" / "system" / "services.yaml"
        self.config.write_text("schema_version: 1\nservices: {}\n", encoding="utf-8")
        git("init", "-b", "feature/test", str(self.workspace))

    def tearDown(self) -> None:
        self.temp.cleanup()

    def make_remote(self, name: str = "service"):
        seed = self.base / (name + "-seed")
        remote = self.base / (name + ".git")
        git("init", "-b", "main", str(seed))
        git("config", "user.name", "Test", cwd=seed)
        git("config", "user.email", "test@example.com", cwd=seed)
        (seed / "README.md").write_text("# {}\n".format(name), encoding="utf-8")
        git("add", "README.md", cwd=seed)
        git("commit", "-m", "initial", cwd=seed)
        git("init", "--bare", str(remote))
        git("remote", "add", "origin", str(remote), cwd=seed)
        git("push", "-u", "origin", "main", cwd=seed)
        git("--git-dir", str(remote), "symbolic-ref", "HEAD", "refs/heads/main")
        return seed, remote

    def add_commit(self, seed: Path, message: str) -> str:
        marker = seed / "history.txt"
        previous = marker.read_text(encoding="utf-8") if marker.exists() else ""
        marker.write_text(previous + message + "\n", encoding="utf-8")
        git("add", "history.txt", cwd=seed)
        git("commit", "-m", message, cwd=seed)
        git("push", "origin", "main", cwd=seed)
        return git("rev-parse", "HEAD", cwd=seed)

    def run_cli(self, action: str, *extra: str, env=None):
        command = [
            sys.executable,
            str(SCRIPT),
            action,
            "--workspace-root",
            str(self.workspace),
        ] + list(extra)
        proc = subprocess.run(
            command,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=env,
            check=False,
        )
        self.assertTrue(proc.stdout.strip(), proc.stderr)
        try:
            payload = json.loads(proc.stdout)
        except json.JSONDecodeError as error:
            self.fail("invalid JSON: {}\n{}".format(error, proc.stdout))
        return proc, payload

    def onboard(self, service: str, remote: Path):
        return self.run_cli(
            "onboard", "--service", service, "--repository", str(remote)
        )

    def test_onboard_inspect_repeat_and_sync(self) -> None:
        seed, remote = self.make_remote()
        proc, first = self.onboard("order-service", remote)
        self.assertEqual(proc.returncode, 0, first)
        self.assertEqual(first["status"], "PASS")
        repo = self.workspace / "repos" / "order-service"
        self.assertTrue((repo / ".git").is_dir())
        self.assertEqual(git("branch", "--show-current", cwd=repo), "main")
        self.assertEqual(git("status", "--porcelain", cwd=repo), "")
        self.assertIn('order-service: "{}"'.format(remote), self.config.read_text(encoding="utf-8"))
        self.assertNotIn(str(remote), json.dumps(first))
        self.assertFalse((self.workspace / "docs" / "runbooks" / "order-service-deployment.md").exists())
        self.assertEqual(first["details"]["workspace_branch"], "feature/test")

        proc, repeated = self.onboard("order-service", remote)
        self.assertEqual(proc.returncode, 0, repeated)
        self.assertEqual(repeated["changed_targets"], [])
        proc, inspected = self.run_cli("inspect", "--service", "order-service")
        self.assertEqual(proc.returncode, 0, inspected)
        self.assertEqual(inspected["details"]["services"][0]["default_branch"], "main")
        new_sha = self.add_commit(seed, "remote update")
        proc, synced = self.run_cli("sync")
        self.assertEqual(proc.returncode, 0, synced)
        self.assertEqual(git("rev-parse", "HEAD", cwd=repo), new_sha)

    def test_dirty_conflicting_and_diverged_sources_are_blocked(self) -> None:
        seed, remote = self.make_remote("original")
        _, other = self.make_remote("other")
        self.assertEqual(self.onboard("order-service", remote)[1]["status"], "PASS")
        repo = self.workspace / "repos" / "order-service"
        (repo / "dirty.txt").write_text("dirty", encoding="utf-8")
        proc, dirty = self.run_cli("sync", "--service", "order-service")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(dirty["status"], "BLOCKED")
        (repo / "dirty.txt").unlink()

        proc, conflict = self.onboard("order-service", other)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(conflict["status"], "BLOCKED")
        self.assertIn(str(remote), self.config.read_text(encoding="utf-8"))
        proc, duplicate = self.onboard("second-service", remote)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(duplicate["status"], "BLOCKED")
        git("config", "user.name", "Test", cwd=repo)
        git("config", "user.email", "test@example.com", cwd=repo)
        (repo / "local.txt").write_text("local\n", encoding="utf-8")
        git("add", "local.txt", cwd=repo)
        git("commit", "-m", "local commit", cwd=repo)
        local_sha = git("rev-parse", "HEAD", cwd=repo)
        self.add_commit(seed, "remote commit")

        proc, payload = self.run_cli("sync", "--service", "order-service")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(payload["status"], "BLOCKED")
        self.assertEqual(git("rev-parse", "HEAD", cwd=repo), local_sha)

    def test_provider_path_and_failed_source_boundaries(self) -> None:
        _, remote = self.make_remote("linked")
        self.config.write_text(
            'schema_version: 1\nservices:\n  linked-service: "{}"\n'.format(remote),
            encoding="utf-8",
        )
        outside = self.base / "outside"
        outside.mkdir()
        (self.workspace / "repos" / "linked-service").symlink_to(outside, target_is_directory=True)
        proc, linked = self.run_cli("sync", "--service", "linked-service")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(linked["status"], "BLOCKED")

        bad = self.base / "missing.git"
        proc, missing = self.onboard("missing-service", bad)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(missing["status"], "BLOCKED")
        self.assertNotIn("missing-service", self.config.read_text(encoding="utf-8"))
        leftovers = list((self.workspace / "repos").glob(".onboard-missing-service-*"))
        self.assertEqual(leftovers, [])
        empty_path = self.base / "empty-path"
        empty_path.mkdir()
        env = os.environ.copy()
        env["PATH"] = str(empty_path)
        proc, payload = self.run_cli("inspect", env=env)
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(payload["status"], "NOT_CONFIGURED")

    def test_non_business_branches_reject_onboarding_and_nonempty_registry(self) -> None:
        remote = self.base / "never-contacted.git"
        for branch in ("master", "chore/common-rules"):
            with self.subTest(branch=branch):
                git("symbolic-ref", "HEAD", "refs/heads/{}".format(branch), cwd=self.workspace)
                proc, blocked = self.onboard("blocked-service", remote)
                self.assertNotEqual(proc.returncode, 0)
                self.assertEqual(blocked["status"], "BLOCKED")
                self.assertEqual(blocked["error"]["location"], "workspace-branch")
                self.assertEqual(self.config.read_text(encoding="utf-8"), "schema_version: 1\nservices: {}\n")
                self.assertFalse((self.workspace / "repos" / "blocked-service").exists())

                proc, empty = self.run_cli("inspect")
                self.assertEqual(proc.returncode, 0, empty)
                self.assertEqual(empty["details"]["workspace_branch"], branch)

        self.config.write_text(
            'schema_version: 1\nservices:\n  blocked-service: "{}"\n'.format(remote),
            encoding="utf-8",
        )
        proc, invalid = self.run_cli("inspect")
        self.assertNotEqual(proc.returncode, 0)
        self.assertEqual(invalid["status"], "BLOCKED")
        self.assertEqual(invalid["error"]["location"], "services.yaml")


if __name__ == "__main__":
    unittest.main(verbosity=2)
