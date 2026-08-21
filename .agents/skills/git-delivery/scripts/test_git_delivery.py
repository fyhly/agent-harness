#!/usr/bin/env python3
"""用 disposable Repo、linked Worktree 和 bare Remote 验收 git-delivery。"""

import json
import os
from pathlib import Path
import shutil
import shlex
import subprocess
import sys
import tempfile
import unittest

import git_delivery as delivery


SCRIPT = Path(__file__).with_name("git_delivery.py")
REQUIRED_OUTPUT = {
    "status",
    "summary",
    "changed_targets",
    "evidence",
    "error",
    "next_action",
    "details",
}
BRANCH = "feature/deliver-story"


class GitDeliveryTest(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory(prefix="git-delivery-test-")
        self.base = Path(self.temporary.name)
        self.workspace = self.base / "workspace"
        self.repo = self.workspace / "repos" / "tiny-service"
        self.target = self.workspace / "worktrees" / "REQ-001" / "ISSUE-001-deliver-story-tiny-service"
        self.remote = self.base / "origin.git"
        self.repo.mkdir(parents=True)
        self.target.parent.mkdir(parents=True)
        self.git(self.workspace, "init")
        self.git(self.workspace, "config", "user.email", "local-test@example.invalid")
        self.git(self.workspace, "config", "user.name", "Local Test")
        (self.workspace / ".gitignore").write_text("/repos/*\n/worktrees/*\n", encoding="utf-8")
        (self.workspace / "README.md").write_text("workspace\n", encoding="utf-8")
        services = self.workspace / "docs/system/services.yaml"
        services.parent.mkdir(parents=True)
        services.write_text("schema_version: 1\nservices: {}\n", encoding="utf-8")
        self.git(self.workspace, "add", ".gitignore", "README.md", "docs/system/services.yaml")
        self.git(self.workspace, "commit", "-m", "workspace initial")
        self.git(self.workspace, "branch", "-M", "master")
        self.workspace_base_sha = self.git(self.workspace, "rev-parse", "HEAD").stdout.strip()
        self.git(self.repo, "init")
        self.git(self.repo, "config", "user.email", "local-test@example.invalid")
        self.git(self.repo, "config", "user.name", "Local Test")
        (self.repo / "value.txt").write_text("one\n", encoding="utf-8")
        self.git(self.repo, "add", "value.txt")
        self.git(self.repo, "commit", "-m", "initial")
        self.git(self.repo, "branch", "-M", "main")
        self.repo_base_sha = self.git(self.repo, "rev-parse", "HEAD").stdout.strip()
        self.run_ok("git", "init", "--bare", str(self.remote))
        self.git(self.repo, "remote", "add", "origin", str(self.remote))
        self.git(self.repo, "push", "origin", "main:refs/heads/main")
        self.git(self.remote, "symbolic-ref", "HEAD", "refs/heads/main")
        self.git(self.repo, "worktree", "add", "-b", BRANCH, str(self.target), "HEAD")
        self.git(self.repo, "update-ref", "refs/dsh/issue-bases/REQ-001/ISSUE-001-deliver-story/{}/service/tiny-service/main".format(BRANCH), self.repo_base_sha)

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def run_ok(self, *args: str, cwd: Path = None, env: dict = None) -> subprocess.CompletedProcess:
        proc = subprocess.run(
            list(args),
            cwd=str(cwd) if cwd else None,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env=env,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc

    def git(self, cwd: Path, *args: str) -> subprocess.CompletedProcess:
        return self.run_ok("git", "-C", str(cwd), *args)

    def failing_git_env(self, subcommand: str) -> dict:
        wrapper_dir = self.base / "git-wrapper-{}".format(subcommand)
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
matched=0
for argument in "$@"; do
  if [ "$argument" = "$FAIL_GIT_SUBCOMMAND" ]; then
    matched=1
  fi
done
"$REAL_GIT" "$@"
status=$?
if [ "$status" -eq 0 ] && [ "$matched" -eq 1 ]; then
  if [ -n "$GIT_POST_SUCCESS_SLEEP" ]; then
    sleep "$GIT_POST_SUCCESS_SLEEP"
  fi
  if [ "$GIT_POST_SUCCESS_FAIL" = "1" ]; then
    exit 42
  fi
fi
exit "$status"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update(
            {
                "PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")),
                "REAL_GIT": shutil.which("git") or "git",
                "FAIL_GIT_SUBCOMMAND": subcommand,
                "GIT_POST_SUCCESS_FAIL": "1",
                "GIT_POST_SUCCESS_SLEEP": "",
            }
        )
        return env

    def delayed_git_env(self, subcommand: str) -> dict:
        env = self.failing_git_env(subcommand)
        env["GIT_POST_SUCCESS_FAIL"] = "0"
        env["GIT_POST_SUCCESS_SLEEP"] = "31"
        return env

    def mutating_index_env(self) -> dict:
        wrapper_dir = self.base / "git-wrapper-mutate-index"
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
matched=0
for argument in "$@"; do
  if [ "$argument" = "commit-tree" ]; then matched=1; fi
done
if [ "$matched" -eq 1 ]; then
  printf 'late\n' > "$MUTATE_WORKTREE/late.txt"
  "$REAL_GIT" -C "$MUTATE_WORKTREE" add late.txt
fi
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git", "MUTATE_WORKTREE": str(self.target)})
        return env

    def redirecting_git_env(self, target: Path) -> dict:
        wrapper_dir = self.base / "git-wrapper-redirect"
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
matched=0
for argument in "$@"; do
  if [ "$argument" = "push" ]; then
    matched=1
  fi
done
if [ "$matched" -eq 1 ]; then
  "$REAL_GIT" config --file "$MUTATE_CONFIG" remote.origin.pushurl "$NEW_PUSH_TARGET"
fi
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update(
            {
                "PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")),
                "REAL_GIT": shutil.which("git") or "git",
                "NEW_PUSH_TARGET": str(target),
                "MUTATE_CONFIG": str(self.repo / ".git" / "config"),
            }
        )
        return env

    def rewriting_git_env(self, kind: str, target: Path) -> dict:
        wrapper_dir = self.base / "git-wrapper-rewrite-{}".format(kind)
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
matched=0
for argument in "$@"; do
  if [ "$argument" = "push" ]; then matched=1; fi
done
if [ "$matched" -eq 1 ]; then
  "$REAL_GIT" config --file "$MUTATE_CONFIG" "url.$REWRITE_TARGET.$REWRITE_KIND" "$ORIGINAL_TARGET"
  for config in "$GIT_DIR/config" "$GIT_CONFIG_GLOBAL"; do
    mode=$(stat -f '%Lp' "$config" 2>/dev/null || stat -c '%a' "$config")
    if [ "$mode" != "600" ]; then exit 97; fi
  done
fi
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update(
            {
                "PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")),
                "REAL_GIT": shutil.which("git") or "git",
                "MUTATE_CONFIG": str(self.repo / ".git" / "config"),
                "REWRITE_TARGET": str(target),
                "REWRITE_KIND": kind,
                "ORIGINAL_TARGET": str(self.remote),
            }
        )
        return env

    def retargeting_symlink_env(self, link: Path, target: Path) -> dict:
        wrapper_dir = self.base / "git-wrapper-retarget-symlink"
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
for argument in "$@"; do
  if [ "$argument" = "push" ]; then
    rm "$REMOTE_LINK" && ln -s "$NEW_LINK_TARGET" "$REMOTE_LINK"
    break
  fi
done
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git", "REMOTE_LINK": str(link), "NEW_LINK_TARGET": str(target)})
        return env

    def unknown_object_format_env(self) -> dict:
        wrapper_dir = self.base / "git-wrapper-unknown-object-format"
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
for argument in "$@"; do
  if [ "$argument" = "--show-object-format" ]; then
    printf 'sha512\\n'
    exit 0
  fi
done
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git"})
        return env

    def remote_access_trap_env(self) -> tuple:
        wrapper_dir = self.base / "git-wrapper-remote-trap"
        wrapper_dir.mkdir()
        marker = wrapper_dir / "remote-accessed"
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
case " $* " in
  *" remote get-url "*|*" ls-remote "*|*" push "*) printf '%s\\n' "$*" >> "$REMOTE_MARKER"; exit 91 ;;
esac
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git", "REMOTE_MARKER": str(marker)})
        return env, marker

    def branch_drift_env(self, trigger: str, new_sha: str) -> dict:
        wrapper_dir = self.base / "git-wrapper-drift-{}".format(trigger)
        wrapper_dir.mkdir()
        wrapper = wrapper_dir / "git"
        wrapper.write_text(
            """#!/bin/sh
case " $* " in
  *" cat-file blob "*)
    if [ "$DRIFT_TRIGGER" = "before-remote-access" ] && [ ! -e "$DRIFT_MARKER" ]; then
      "$REAL_GIT" "$@"
      status=$?
      : > "$DRIFT_MARKER"
      "$REAL_GIT" -c core.hooksPath=/dev/null -C "$DRIFT_REPO" update-ref --no-deref "refs/heads/$DRIFT_BRANCH" "$DRIFT_SHA"
      exit "$status"
    fi ;;
  *" config --get branch.$DRIFT_BRANCH.remote "*)
    if [ "$DRIFT_TRIGGER" = "before-push" ] && [ ! -e "$DRIFT_MARKER" ]; then
      : > "$DRIFT_MARKER"
      "$REAL_GIT" -c core.hooksPath=/dev/null -C "$DRIFT_REPO" update-ref --no-deref "refs/heads/$DRIFT_BRANCH" "$DRIFT_SHA"
    fi ;;
  *" branch --set-upstream-to="*)
    if [ "$DRIFT_TRIGGER" = "before-pass" ] && [ ! -e "$DRIFT_MARKER" ]; then
      : > "$DRIFT_MARKER"
      "$REAL_GIT" -c core.hooksPath=/dev/null -C "$DRIFT_REPO" update-ref --no-deref "refs/heads/$DRIFT_BRANCH" "$DRIFT_SHA"
    fi ;;
esac
exec "$REAL_GIT" "$@"
""",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")), "REAL_GIT": shutil.which("git") or "git", "DRIFT_TRIGGER": trigger, "DRIFT_MARKER": str(wrapper_dir / "done"), "DRIFT_REPO": str(self.target), "DRIFT_BRANCH": BRANCH, "DRIFT_SHA": new_sha})
        return env

    def invoke(
        self,
        action: str,
        message: str = None,
        remote: str = None,
        env: dict = None,
        extra: list = None,
        work_item: str = "REQ-001",
        issue: str = "ISSUE-001-deliver-story",
        target_kind: str = "service",
        service: str = "tiny-service",
        base_branch: str = None,
        base_sha: str = None,
        review_authorized: bool = True,
        review_attempt: str = "1",
        reviewer: str = "independent-reviewer",
        review_evidence: list = None,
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
            command.extend(("--service", service))
        if remote is not None:
            command.extend(("--remote", remote))
        if message is not None:
            command.extend(("--message", message))
        suffix = "workspace" if target_kind == "workspace" else ("service-workspace" if service == "workspace" else service)
        target = self.workspace / "worktrees" / work_item / "{}-{}".format(issue, suffix)
        if action == "push":
            if review_authorized:
                reviewed_sha = self.git(target, "rev-parse", "HEAD").stdout.strip()
                authorized = self.invoke(
                    "authorize-review", env=env, work_item=work_item, issue=issue,
                    target_kind=target_kind, service=service, base_branch=base_branch,
                    base_sha=base_sha, review_attempt=review_attempt, reviewer=reviewer,
                    review_evidence=review_evidence,
                )
                self.assertEqual(authorized["status"], "PASS", authorized)
            command.extend(("--review-attempt", review_attempt))
        elif action == "authorize-review":
            reviewed_sha = self.git(target, "rev-parse", "HEAD").stdout.strip()
            command.extend(("--reviewer", reviewer, "--reviewed-sha", reviewed_sha, "--review-attempt", review_attempt))
            for item in ["review-report"] if review_evidence is None else review_evidence:
                command.extend(("--review-evidence", item))
        if extra:
            command.extend(extra)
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

    def stage_delivery_change(self) -> None:
        (self.target / "delivered.txt").write_text("ready\n", encoding="utf-8")
        self.git(self.target, "add", "delivered.txt")

    def commit_delivery_change(self) -> dict:
        self.stage_delivery_change()
        return self.invoke("commit", message="feat: deliver staged change")

    def authority_ref(self, sha: str, attempt: int = 1, work_item: str = "REQ-001", issue: str = "ISSUE-001-deliver-story") -> str:
        return "refs/dsh/review-authorizations/{}/{}/attempt-{}/{}".format(work_item, issue, attempt, sha)

    def authority_blob(self, reference: str) -> tuple:
        blob = self.git(self.target, "rev-parse", "--verify", reference).stdout.strip()
        self.assertEqual(self.git(self.target, "cat-file", "-t", blob).stdout.strip(), "blob")
        serialized = self.git(self.target, "cat-file", "blob", blob).stdout
        return blob, serialized, json.loads(serialized)

    def write_blob(self, serialized: str) -> str:
        proc = subprocess.run(
            ["git", "-C", str(self.target), "hash-object", "-w", "--stdin"],
            input=serialized,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc.stdout.strip()

    def write_blob_bytes(self, serialized: bytes) -> str:
        proc = subprocess.run(
            ["git", "-C", str(self.target), "hash-object", "-w", "--stdin"],
            input=serialized,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
        return proc.stdout.decode("ascii").strip()

    def test_real_commit_push_inspect_and_idempotent_repeat(self) -> None:
        committed = self.commit_delivery_change()
        self.assertEqual(committed["status"], "PASS")
        sha = committed["details"]["commit_sha"]
        self.assertRegex(sha, r"^[0-9a-f]{40,64}$")
        self.assertEqual(committed["details"]["worktree_status"]["clean"], True)
        self.assertEqual(self.git(self.target, "cat-file", "-t", sha).stdout.strip(), "commit")

        pushed = self.invoke("push")
        self.assertEqual(pushed["status"], "PASS", pushed)
        self.assertEqual(pushed["details"]["local_sha"], sha)
        self.assertEqual(pushed["details"]["upstream_sha"], sha)
        self.assertEqual(pushed["details"]["remote_sha"], sha)
        self.assertEqual(self.git(self.remote, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip(), sha)
        self.assertEqual(self.git(self.target, "config", "--get", "branch.{}.remote".format(BRANCH)).stdout.strip(), "origin")
        self.assertEqual(self.git(self.target, "config", "--get", "branch.{}.merge".format(BRANCH)).stdout.strip(), "refs/heads/{}".format(BRANCH))
        branch_config = self.git(self.target, "config", "--get-regexp", "^branch\\.{}\\.".format(BRANCH.replace("/", "\\/"))).stdout
        self.assertNotIn(str(self.remote), branch_config)
        push_sources = [item["source"] for item in pushed["evidence"] if " push " in item["source"]]
        self.assertEqual(len(push_sources), 1)
        self.assertIn("<frozen-target>", push_sources[0])
        self.assertNotIn("--set-upstream", push_sources[0])
        self.assertNotIn("--force", " ".join(push_sources))
        self.assertNotIn(" merge ", " ".join(push_sources))

        inspected = self.invoke("inspect")
        self.assertEqual(inspected["status"], "PASS")
        self.assertEqual(inspected["details"]["local_sha"], sha)
        self.assertEqual(inspected["details"]["upstream_sha"], sha)
        self.assertEqual(inspected["details"]["remote_sha"], sha)
        repeated = self.invoke("push")
        self.assertEqual(repeated["status"], "PASS")
        self.assertEqual(repeated["changed_targets"], [])

    def test_namespace_hooks_symbolic_authority_and_retired_markers_cannot_bypass(self) -> None:
        env = os.environ.copy()
        env["GIT_NAMESPACE"] = "hidden"
        self.assertEqual(self.invoke("inspect", env=env)["status"], "PASS")

        hooks = self.base / "hooks"
        hooks.mkdir()
        hook_marker = self.base / "reference-transaction-ran"
        hook = hooks / "reference-transaction"
        hook.write_text("#!/bin/sh\nprintf ran > '{}'\n".format(hook_marker), encoding="utf-8")
        hook.chmod(0o755)
        self.git(self.target, "config", "core.hooksPath", str(hooks))
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        self.assertFalse(hook_marker.exists())

        reference = self.authority_ref(sha)
        self.git(self.target, "symbolic-ref", reference, "refs/heads/{}".format(BRANCH))
        hook_marker.unlink(missing_ok=True)
        branch_before = self.git(self.target, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip()
        blocked = self.invoke("authorize-review")
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(self.git(self.target, "symbolic-ref", reference).stdout.strip(), "refs/heads/{}".format(BRANCH))
        self.assertEqual(self.git(self.target, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip(), branch_before)
        self.git(self.target, "symbolic-ref", "--delete", reference)

        suffix = "{}/service/tiny-service/main".format(BRANCH)
        retired_refs = (
            "refs/dsh/retired-topic-bindings/heads/REQ-001/ISSUE-001-deliver-story/{}".format(suffix),
            "refs/dsh/retired-topic-bindings/heads/REQ-999/ISSUE-999-foreign/{}".format(suffix),
            "refs/dsh/retired-topic-bindings/heads/{}".format(suffix),
        )
        (self.target / "blocked-by-retirement.txt").write_text("blocked\n", encoding="utf-8")
        self.git(self.target, "add", "blocked-by-retirement.txt")
        for retired in retired_refs:
            self.git(self.repo, "update-ref", retired, sha)
            hook_marker.unlink(missing_ok=True)
            self.assertEqual(self.invoke("commit", message="test: must not commit retired binding")["status"], "BLOCKED")
            self.assertEqual(self.invoke("authorize-review")["status"], "BLOCKED")
            self.assertEqual(self.invoke("push", review_authorized=False)["status"], "BLOCKED")
            self.assertFalse(hook_marker.exists())
            self.git(self.repo, "update-ref", "--no-deref", "-d", retired)

    def test_push_fails_on_branch_drift_before_remote_access(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        self.assertEqual(self.invoke("authorize-review")["status"], "PASS")
        tree = self.git(self.target, "rev-parse", "{}^{{tree}}".format(sha)).stdout.strip()
        drift = self.git(self.target, "commit-tree", tree, "-p", sha, "-m", "drift before remote access").stdout.strip()
        failed = self.invoke("push", review_authorized=False, env=self.branch_drift_env("before-remote-access", drift))
        self.assertEqual(failed["status"], "FAIL", failed)
        self.assertEqual(failed["details"]["branch_drift_stage"], "before-remote-access")
        absent = subprocess.run(["git", "-C", str(self.remote), "show-ref", "--verify", "--quiet", "refs/heads/{}".format(BRANCH)], check=False)
        self.assertNotEqual(absent.returncode, 0)

    def test_push_fails_on_branch_drift_immediately_before_push(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        self.assertEqual(self.invoke("authorize-review")["status"], "PASS")
        tree = self.git(self.target, "rev-parse", "{}^{{tree}}".format(sha)).stdout.strip()
        drift = self.git(self.target, "commit-tree", tree, "-p", sha, "-m", "drift before push").stdout.strip()
        failed = self.invoke("push", review_authorized=False, env=self.branch_drift_env("before-push", drift))
        self.assertEqual(failed["status"], "FAIL", failed)
        self.assertEqual(failed["details"]["branch_drift_stage"], "before-push")
        absent = subprocess.run(["git", "-C", str(self.remote), "show-ref", "--verify", "--quiet", "refs/heads/{}".format(BRANCH)], check=False)
        self.assertNotEqual(absent.returncode, 0)

    def test_push_fails_on_branch_drift_before_pass_after_exact_sha_push(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        self.assertEqual(self.invoke("authorize-review")["status"], "PASS")
        tree = self.git(self.target, "rev-parse", "{}^{{tree}}".format(sha)).stdout.strip()
        drift = self.git(self.target, "commit-tree", tree, "-p", sha, "-m", "drift before pass").stdout.strip()
        failed = self.invoke("push", review_authorized=False, env=self.branch_drift_env("before-pass", drift))
        self.assertEqual(failed["status"], "FAIL", failed)
        self.assertEqual(failed["details"]["branch_drift_stage"], "before-pass")
        self.assertEqual(self.git(self.remote, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip(), sha)

    def test_push_requires_exact_derived_authority_ref_before_any_remote_access(self) -> None:
        first = self.commit_delivery_change()
        first_sha = first["details"]["commit_sha"]
        trap_env, remote_marker = self.remote_access_trap_env()
        blocked = self.invoke("push", review_authorized=False, env=trap_env)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["error"]["location"], "review_authorization")
        self.assertFalse(any("remote get-url" in item["source"] or "ls-remote" in item["source"] or " push " in item["source"] for item in blocked["evidence"]))
        self.assertFalse(remote_marker.exists(), remote_marker.read_text() if remote_marker.exists() else "")

        authorized = self.invoke("authorize-review")
        reference = self.authority_ref(first_sha)
        self.assertEqual(authorized["status"], "PASS")
        self.assertEqual(authorized["details"]["review_authorization_ref"], reference)
        self.assertNotIn("review_authorization_path", authorized["details"])
        self.assertEqual(self.git(self.target, "check-ref-format", reference).returncode, 0)
        blob, serialized, payload = self.authority_blob(reference)
        self.assertEqual(authorized["details"]["review_authorization_blob"], blob)
        self.assertEqual(serialized, delivery.serialize_authorization(payload))
        self.assertFalse((self.repo / ".git" / "dsh").exists())

        (self.target / "second.txt").write_text("second\n", encoding="utf-8")
        self.git(self.target, "add", "second.txt")
        second = self.invoke("commit", message="test: new sha invalidates authorization")
        self.assertNotEqual(second["details"]["commit_sha"], first_sha)
        stale = self.invoke("push", review_authorized=False)
        self.assertEqual(stale["status"], "BLOCKED")
        self.assertFalse(any("remote get-url" in item["source"] or "ls-remote" in item["source"] or " push " in item["source"] for item in stale["evidence"]))

    def test_authorization_is_canonical_blob_create_if_absent_and_immutable(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        recorded = self.invoke("authorize-review", review_evidence=["finding-set", "review-run-42"])
        reference = self.authority_ref(sha)
        blob, serialized, payload = self.authority_blob(reference)
        self.assertEqual(recorded["changed_targets"], ["{}@{}".format(reference, blob)])
        self.assertEqual(payload["reviewed_sha"], sha)
        self.assertEqual(payload["owner"], "git-delivery")
        self.assertEqual(serialized, json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n")

        repeated = self.invoke("authorize-review", review_evidence=["finding-set", "review-run-42"])
        self.assertEqual(repeated["status"], "PASS")
        self.assertEqual(repeated["changed_targets"], [])
        conflict = self.invoke("authorize-review", reviewer="different-reviewer", review_evidence=["different"])
        self.assertEqual(conflict["status"], "BLOCKED")
        self.assertEqual(self.git(self.target, "rev-parse", reference).stdout.strip(), blob)

        self.assertEqual(self.invoke("authorize-review", review_attempt="2", review_evidence=["second-review"])["status"], "PASS")
        self.assertEqual(self.invoke("push", review_authorized=False, review_attempt="1")["status"], "PASS")
        self.assertEqual(self.invoke("push", review_authorized=False, review_attempt="2")["status"], "PASS")

    def test_authorization_reconciles_nonzero_and_timeout_after_exact_cas(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        nonzero = self.invoke("authorize-review", env=self.failing_git_env("update-ref"))
        self.assertEqual(nonzero["status"], "PASS", nonzero)
        self.assertIn("非零或超时", nonzero["summary"])
        self.assertEqual(self.git(self.target, "rev-parse", self.authority_ref(sha)).stdout.strip(), nonzero["details"]["review_authorization_blob"])

        original = delivery.run_git
        timeout_ref = self.authority_ref(sha, attempt=2)

        def report_timeout_after_update(cwd, *args, **kwargs):
            proc = original(cwd, *args, **kwargs)
            if args and args[0] == "update-ref" and timeout_ref in args:
                proc.returncode = 124
                proc.timed_out = True
            return proc

        delivery.run_git = report_timeout_after_update
        try:
            timed_out = delivery.authorize_review_action(committed["details"], [], "independent-reviewer", sha, "2", ["timeout-review"])
        finally:
            delivery.run_git = original
        self.assertEqual(timed_out["status"], "PASS")
        self.assertIn("非零或超时", timed_out["summary"])
        self.assertEqual(self.git(self.target, "rev-parse", timeout_ref).stdout.strip(), timed_out["details"]["review_authorization_blob"])

    def test_authorization_cas_conflict_is_reconciled_without_overwrite(self) -> None:
        committed = self.commit_delivery_change()
        details = committed["details"]
        sha = details["commit_sha"]
        reference = self.authority_ref(sha)
        original = delivery.run_git
        competing_payload = delivery.authorization_payload(details, "competing-reviewer", 1, sha, ["competing-review"])
        competing_blob = self.write_blob(delivery.serialize_authorization(competing_payload))

        def install_competing_ref(cwd, *args, **kwargs):
            if args and args[0] == "update-ref" and reference in args:
                original(cwd, "update-ref", "--no-deref", reference, competing_blob, "0" * len(competing_blob))
            return original(cwd, *args, **kwargs)

        delivery.run_git = install_competing_ref
        try:
            with self.assertRaises(delivery.DeliveryError) as raised:
                delivery.authorize_review_action(details, [], "independent-reviewer", sha, "1", ["requested-review"])
        finally:
            delivery.run_git = original
        self.assertEqual(raised.exception.status, "FAIL")
        self.assertIn("冲突", raised.exception.cause)
        self.assertEqual(self.git(self.target, "rev-parse", reference).stdout.strip(), competing_blob)
        self.assertEqual(raised.exception.changed_targets, ["{}@{}".format(reference, competing_blob)])

    def test_push_rejects_wrong_object_and_noncanonical_blob_before_remote(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        trap_env, remote_marker = self.remote_access_trap_env()

        commit_ref = self.authority_ref(sha, attempt=1)
        self.git(self.target, "update-ref", commit_ref, sha)
        wrong_object = self.invoke("push", review_authorized=False, review_attempt="1", env=trap_env)
        self.assertEqual(wrong_object["status"], "BLOCKED")
        self.assertIn("Git blob", wrong_object["summary"])
        self.git(self.target, "update-ref", "-d", commit_ref)

        payload = delivery.authorization_payload(committed["details"], "independent-reviewer", 2, sha, ["review-report"])
        noncanonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        blob = self.write_blob(noncanonical)
        self.git(self.target, "update-ref", self.authority_ref(sha, attempt=2), blob)
        malformed = self.invoke("push", review_authorized=False, review_attempt="2", env=trap_env)
        self.assertEqual(malformed["status"], "BLOCKED")
        self.assertIn("canonical", malformed["summary"])
        self.assertFalse(remote_marker.exists(), remote_marker.read_text() if remote_marker.exists() else "")

    def test_authorization_rejects_malformed_utf8_and_nonexact_scalar_types(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        malformed_blob = self.write_blob_bytes(b'{"reviewer":"bad-\xff"}\n')
        self.git(self.target, "update-ref", self.authority_ref(sha, attempt=3), malformed_blob)
        malformed = self.invoke("push", review_authorized=False, review_attempt="3")
        self.assertEqual(malformed["status"], "BLOCKED")
        self.assertIn("UTF-8", malformed["summary"])

        for attempt, field, value in ((4, "schema_version", True), (5, "attempt", 5.0)):
            with self.subTest(field=field, value=value):
                payload = delivery.authorization_payload(committed["details"], "independent-reviewer", attempt, sha, ["review-report"])
                payload[field] = value
                blob = self.write_blob(delivery.serialize_authorization(payload))
                self.git(self.target, "update-ref", self.authority_ref(sha, attempt=attempt), blob)
                rejected = self.invoke("push", review_authorized=False, review_attempt=str(attempt))
                self.assertEqual(rejected["status"], "BLOCKED")
                self.assertIn("canonical bytes", rejected["summary"])

    def test_authorization_rejects_vacuous_fields_and_accepts_no_caller_path(self) -> None:
        self.commit_delivery_change()
        for reviewer, evidence_items in ((" ", ["review"]), ("reviewer", []), ("reviewer", [" "])):
            with self.subTest(reviewer=reviewer, evidence=evidence_items):
                rejected = self.invoke("authorize-review", reviewer=reviewer, review_evidence=evidence_items)
                self.assertEqual(rejected["status"], "BLOCKED")
        supplied_path = self.invoke("authorize-review", extra=["--review-receipt", "../outside.json"])
        self.assertEqual(supplied_path["status"], "BLOCKED")
        self.assertEqual(supplied_path["error"]["location"], "input")
        for work_item, issue in (("../REQ-001", "ISSUE-001-deliver-story"), ("REQ-001", "../ISSUE-001-deliver-story"), ("BUG-001/escape", "ISSUE-001-deliver-story")):
            with self.subTest(work_item=work_item, issue=issue):
                with self.assertRaises(delivery.DeliveryError):
                    delivery.validate_work_identifiers(work_item, issue)

    def test_blob_replacement_is_blocked_even_with_custom_replace_namespace(self) -> None:
        original = self.git(self.target, "rev-parse", "HEAD:value.txt").stdout.strip()
        replacement = self.write_blob("VALUE = 999\n")
        self.git(self.repo, "update-ref", "refs/replace/{}".format(original), replacement)
        env = os.environ.copy()
        env["GIT_REPLACE_REF_BASE"] = "refs/ignored-replacements/"
        blocked = self.invoke("inspect", review_authorized=False, env=env)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(blocked["error"]["location"], "git.replacement_state")

    def test_inspect_is_read_only_remote_preflight_without_review_authorization(self) -> None:
        before_refs = self.git(self.remote, "show-ref").stdout
        before_config = self.git(self.target, "config", "--local", "--list", "--show-origin").stdout
        inspected = self.invoke("inspect", review_authorized=False)
        self.assertEqual(inspected["status"], "PASS")
        self.assertTrue(any("ls-remote" in item["source"] for item in inspected["evidence"]))
        self.assertEqual(self.git(self.remote, "show-ref").stdout, before_refs)
        self.assertEqual(self.git(self.target, "config", "--local", "--list", "--show-origin").stdout, before_config)
        self.assertEqual(inspected["changed_targets"], [])

    def test_nonzero_after_real_commit_or_push_reports_observed_changes(self) -> None:
        before = self.git(self.target, "rev-parse", "HEAD").stdout.strip()
        self.stage_delivery_change()
        commit_result = self.invoke(
            "commit",
            message="feat: command reports failure after commit",
            env=self.failing_git_env("update-ref"),
        )
        after = self.git(self.target, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(commit_result["status"], "FAIL")
        self.assertNotEqual(after, before)
        self.assertEqual(commit_result["details"]["local_sha"], after)
        self.assertTrue(any(after in target for target in commit_result["changed_targets"]))

        push_result = self.invoke("push", env=self.failing_git_env("push"))
        self.assertEqual(push_result["status"], "FAIL")
        self.assertEqual(push_result["details"]["remote_sha"], after)
        self.assertIsNone(push_result["details"]["upstream_sha"])
        self.assertTrue(any("refs/heads/{}".format(BRANCH) in target for target in push_result["changed_targets"]))
        self.assertFalse(any(".upstream=" in target for target in push_result["changed_targets"]))

    def test_nonzero_after_commit_tree_reports_dangling_object_without_moving_branch(self) -> None:
        before = self.git(self.target, "rev-parse", "HEAD").stdout.strip()
        self.stage_delivery_change()
        frozen = self.git(self.target, "write-tree").stdout.strip()
        failed = self.invoke("commit", message="test: report dangling object", env=self.failing_git_env("commit-tree"))
        dangling = failed["details"]["dangling_commit_sha"]
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual(self.git(self.target, "rev-parse", "HEAD").stdout.strip(), before)
        self.assertEqual(self.git(self.target, "rev-parse", "{}^{{tree}}".format(dangling)).stdout.strip(), frozen)
        self.assertEqual(failed["changed_targets"], [])

    def test_commit_uses_frozen_tree_and_does_not_run_mutating_hook(self) -> None:
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        hook.write_text("#!/bin/sh\nprintf 'hook-added\\n' > hook-added.txt\ngit add hook-added.txt\n", encoding="utf-8")
        hook.chmod(0o755)
        self.stage_delivery_change()
        frozen = self.git(self.target, "write-tree").stdout.strip()
        committed = self.invoke("commit", message="test: exact frozen tree")
        self.assertEqual(committed["status"], "PASS")
        actual = committed["details"]["commit_sha"]
        self.assertEqual(self.git(self.target, "rev-parse", "{}^{{tree}}".format(actual)).stdout.strip(), frozen)
        self.assertFalse((self.target / "hook-added.txt").exists())

    def test_index_mutation_after_guard_cannot_change_committed_tree(self) -> None:
        self.stage_delivery_change()
        frozen = self.git(self.target, "write-tree").stdout.strip()
        result = self.invoke("commit", message="test: resist index race", env=self.mutating_index_env())
        self.assertEqual(result["status"], "FAIL")
        committed = result["details"]["commit_sha"]
        self.assertEqual(self.git(self.target, "rev-parse", "{}^{{tree}}".format(committed)).stdout.strip(), frozen)
        self.assertNotEqual(self.git(self.target, "write-tree").stdout.strip(), frozen)
        self.assertNotIn("late.txt", self.git(self.target, "ls-tree", "-r", "--name-only", committed).stdout.splitlines())

    def test_timeout_after_real_commit_or_push_reports_observed_changes(self) -> None:
        before = self.git(self.target, "rev-parse", "HEAD").stdout.strip()
        self.stage_delivery_change()
        commit_result = self.invoke(
            "commit",
            message="feat: command times out after commit",
            env=self.delayed_git_env("update-ref"),
        )
        after = self.git(self.target, "rev-parse", "HEAD").stdout.strip()
        self.assertEqual(commit_result["status"], "FAIL")
        self.assertNotEqual(after, before)
        self.assertEqual(commit_result["details"]["local_sha"], after)
        self.assertTrue(any(after in target for target in commit_result["changed_targets"]))
        self.assertTrue(any("timeout=30s" in item["reference"] for item in commit_result["evidence"]))

        push_result = self.invoke("push", env=self.delayed_git_env("push"))
        self.assertEqual(push_result["status"], "FAIL")
        self.assertEqual(push_result["details"]["remote_sha"], after)
        self.assertIsNone(push_result["details"]["upstream_sha"])
        self.assertTrue(any("refs/heads/{}".format(BRANCH) in target for target in push_result["changed_targets"]))
        self.assertFalse(any(".upstream=" in target for target in push_result["changed_targets"]))
        self.assertTrue(any("timeout=30s" in item["reference"] for item in push_result["evidence"]))

    def test_push_uses_one_actual_push_target(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        self.git(self.target, "push", "--set-upstream", "origin", "{}:refs/heads/{}".format(BRANCH, BRANCH))

        push_remote = self.base / "push-target.git"
        self.run_ok("git", "init", "--bare", str(push_remote))
        self.git(self.repo, "push", str(push_remote), "main:refs/heads/main")
        self.git(push_remote, "symbolic-ref", "HEAD", "refs/heads/main")
        self.git(self.target, "remote", "set-url", "--push", "origin", str(push_remote))
        pushed = self.invoke("push")
        self.assertEqual(pushed["status"], "PASS")
        self.assertEqual(self.git(push_remote, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip(), sha)
        self.assertTrue(any("refs/heads/{}".format(BRANCH) in target for target in pushed["changed_targets"]))
        expected_fingerprint = delivery.remote_target_fingerprint(str(push_remote))
        fetch_fingerprint = delivery.remote_target_fingerprint(str(self.remote))
        self.assertEqual(pushed["details"]["remote_target_fingerprint"], expected_fingerprint)
        self.assertEqual(pushed["details"]["remote_target_fingerprint_after"], expected_fingerprint)
        self.assertNotEqual(expected_fingerprint, fetch_fingerprint)
        self.assertTrue(
            all(
                expected_fingerprint in item["reference"]
                for item in pushed["evidence"]
                if "push-target" in item["source"] or "get-url --push" in item["source"]
            )
        )

        second_remote = self.base / "second-push-target.git"
        self.run_ok("git", "init", "--bare", str(second_remote))
        self.git(self.target, "remote", "set-url", "--add", "--push", "origin", str(second_remote))
        ambiguous = self.invoke("push")
        self.assertEqual(ambiguous["status"], "BLOCKED")
        self.assertIn("唯一 Push Target", ambiguous["error"]["cause"])

    def test_relative_and_file_targets_resolve_from_exact_issue_worktree(self) -> None:
        relative = os.path.relpath(self.remote, self.target)
        self.git(self.target, "remote", "set-url", "--push", "origin", relative)
        relative_result = self.invoke("inspect")
        self.assertEqual(relative_result["status"], "PASS", relative_result)
        expected = delivery.remote_target_fingerprint(str(self.remote.resolve()))
        self.assertEqual(relative_result["details"]["remote_target_fingerprint"], expected)

        self.git(self.target, "remote", "set-url", "--push", "origin", self.remote.as_uri())
        file_result = self.invoke("inspect")
        self.assertEqual(file_result["status"], "PASS", file_result)
        self.assertEqual(file_result["details"]["remote_target_fingerprint"], expected)

    def test_symlink_target_is_frozen_and_retarget_drift_fails(self) -> None:
        replacement = self.base / "symlink-replacement.git"
        self.run_ok("git", "init", "--bare", str(replacement))
        self.git(self.repo, "push", str(replacement), "main:refs/heads/main")
        self.git(replacement, "symbolic-ref", "HEAD", "refs/heads/main")
        link = self.base / "remote-link.git"
        link.symlink_to(self.remote)
        self.git(self.target, "remote", "set-url", "--push", "origin", str(link))
        committed = self.commit_delivery_change()
        failed = self.invoke("push", env=self.retargeting_symlink_env(link, replacement))
        self.assertEqual(failed["status"], "FAIL", failed)
        self.assertIn("Push Target 已变化", failed["error"]["cause"])
        self.assertEqual(self.git(self.remote, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip(), committed["details"]["commit_sha"])
        self.assertEqual(subprocess.run(["git", "-C", str(replacement), "show-ref", "--verify", "--quiet", "refs/heads/{}".format(BRANCH)], check=False).returncode, 1)

    def test_remote_default_branch_is_blocked_before_push(self) -> None:
        self.git(self.target, "push", "origin", "{}:refs/heads/{}".format(BRANCH, BRANCH))
        self.git(self.remote, "symbolic-ref", "HEAD", "refs/heads/{}".format(BRANCH))
        inspected = self.invoke("inspect")
        self.assertEqual(inspected["status"], "PASS")
        self.commit_delivery_change()
        blocked = self.invoke("push")
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertIn("默认分支", blocked["error"]["cause"])
        self.assertEqual(blocked["details"]["remote_default_branch"], BRANCH)

    def test_push_target_change_during_action_is_reported(self) -> None:
        other_remote = self.base / "changed-target.git"
        self.run_ok("git", "init", "--bare", str(other_remote))
        self.git(self.repo, "push", str(other_remote), "main:refs/heads/main")
        self.git(other_remote, "symbolic-ref", "HEAD", "refs/heads/main")
        committed = self.commit_delivery_change()
        failed = self.invoke("push", env=self.redirecting_git_env(other_remote))
        self.assertEqual(failed["status"], "FAIL")
        self.assertIn("Push Target 已变化", failed["error"]["cause"])
        self.assertNotEqual(
            failed["details"]["remote_target_fingerprint"],
            failed["details"]["remote_target_fingerprint_after"],
        )
        sha = committed["details"]["commit_sha"]
        self.assertEqual(
            self.git(self.remote, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip(),
            sha,
        )
        replacement_ref = subprocess.run(
            ["git", "-C", str(other_remote), "show-ref", "--verify", "--quiet", "refs/heads/{}".format(BRANCH)],
            check=False,
        )
        self.assertEqual(replacement_ref.returncode, 1)
        self.assertEqual(
            failed["details"]["remote_target_branch_observations"],
            [
                {"fingerprint": failed["details"]["remote_target_fingerprint"], "branch_sha": sha},
                {"fingerprint": failed["details"]["remote_target_fingerprint_after"], "branch_sha": None},
            ],
        )
        self.assertEqual(
            failed["changed_targets"],
            ["{}:refs/heads/{}@{}".format(failed["details"]["remote_target_fingerprint"], BRANCH, sha)],
        )
        serialized = json.dumps(failed, ensure_ascii=False)
        self.assertNotIn(str(other_remote), serialized)
        self.assertNotIn(str(self.remote), serialized)

    def test_push_ignores_injected_instead_of_and_push_instead_of(self) -> None:
        committed = self.commit_delivery_change()
        sha = committed["details"]["commit_sha"]
        for kind in ("insteadOf", "pushInsteadOf"):
            replacement = self.base / "{}-replacement.git".format(kind)
            self.run_ok("git", "init", "--bare", str(replacement))
            with self.subTest(kind=kind):
                failed = self.invoke("push", env=self.rewriting_git_env(kind, replacement))
                self.assertEqual(failed["status"], "FAIL", failed)
                self.assertIn("Push Target 已变化", failed["error"]["cause"])
                self.assertEqual(
                    self.git(self.remote, "rev-parse", "refs/heads/{}".format(BRANCH)).stdout.strip(),
                    sha,
                )
                replacement_ref = subprocess.run(
                    ["git", "--git-dir", str(replacement), "show-ref", "--verify", "--quiet", "refs/heads/{}".format(BRANCH)],
                    check=False,
                )
                self.assertEqual(replacement_ref.returncode, 1)
                self.assertEqual(len(failed["details"]["remote_target_branch_observations"]), 2)
                serialized = json.dumps(failed, ensure_ascii=False)
                self.assertNotIn(str(replacement), serialized)
                self.assertNotIn(str(self.remote), serialized)
            self.run_ok(
                "git",
                "config",
                "--file",
                str(self.repo / ".git" / "config"),
                "--remove-section",
                "url.{}".format(replacement),
            )

    def test_isolated_transport_ignores_system_global_transport_config_without_fallback(self) -> None:
        blocked_url = "http://127.0.0.1:1/repository.git"
        for scope in ("system", "global"):
            config_root = self.base / "{}-transport-config".format(scope)
            config_root.mkdir()
            config = config_root / ("gitconfig" if scope == "system" else ".gitconfig")
            config.write_text(
                """[credential]
\thelper = unsafe-helper
[http]
\tproxy = http://127.0.0.1:2
\tsslVerify = false
[core]
\tsshCommand = unsafe-ssh
[url \"{remote}\"]
\tinsteadOf = {blocked}
""".format(remote=self.remote, blocked=blocked_url),
                encoding="utf-8",
            )
            env = os.environ.copy()
            if scope == "system":
                env["GIT_CONFIG_SYSTEM"] = str(config)
            else:
                env["HOME"] = str(config_root)
            with self.subTest(scope=scope):
                inherited = subprocess.run(["git", "-C", str(self.target), "ls-remote", blocked_url], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, check=False, env=env)
                self.assertEqual(inherited.returncode, 0, inherited.stdout + inherited.stderr)
                previous = os.environ.copy()
                try:
                    os.environ.clear()
                    os.environ.update(env)
                    for key in ("credential.helper", "http.proxy", "http.sslVerify", "core.sshCommand"):
                        configured = delivery.run_git(self.target, "config", "--get", key, isolated_transport=True)
                        self.assertNotEqual(configured.returncode, 0, (scope, key, configured.stdout, configured.stderr))
                    unavailable = delivery.run_git(self.target, "ls-remote", "--", blocked_url, remote_action=True, isolated_transport=True)
                    self.assertNotEqual(unavailable.returncode, 0, (scope, unavailable.stdout, unavailable.stderr))
                finally:
                    os.environ.clear()
                    os.environ.update(previous)

    def test_real_sha256_repository_uses_matching_isolated_object_format(self) -> None:
        source = self.base / "sha256-source"
        remote = self.base / "sha256-remote.git"
        self.run_ok("git", "init", "--object-format=sha256", str(source))
        self.git(source, "config", "user.email", "sha256@example.invalid")
        self.git(source, "config", "user.name", "SHA256 Test")
        (source / "value.txt").write_text("sha256\n", encoding="utf-8")
        self.git(source, "add", "value.txt")
        self.git(source, "commit", "-m", "sha256 initial")
        self.git(source, "branch", "-M", "main")
        self.run_ok("git", "init", "--bare", "--object-format=sha256", str(remote))
        source_sha = self.git(source, "rev-parse", "HEAD").stdout.strip()
        pushed = delivery.run_git(source, "push", "--", str(remote), "{}:refs/heads/main".format(source_sha), remote_action=True, isolated_transport=True)
        self.assertEqual(pushed.returncode, 0, pushed.stdout + pushed.stderr)
        sha = self.git(remote, "rev-parse", "refs/heads/main").stdout.strip()
        self.assertEqual(sha, source_sha)
        self.assertRegex(sha, r"^[0-9a-f]{64}$")
        self.assertEqual(self.git(source, "rev-parse", "--show-object-format").stdout.strip(), "sha256")
        self.assertEqual(self.git(remote, "rev-parse", "--show-object-format").stdout.strip(), "sha256")

    def test_unknown_object_format_is_blocked(self) -> None:
        blocked = self.invoke("inspect", env=self.unknown_object_format_env())
        self.assertEqual(blocked["status"], "BLOCKED", blocked)
        self.assertEqual(blocked["error"]["location"], "git.transport.object-format")
        self.assertIn("不受支持", blocked["error"]["cause"])

    def test_remote_credentials_are_rejected_and_evidence_never_contains_targets(self) -> None:
        user_token = "visible-" + "token"
        password = "visible-" + "password"
        query_token = "visible-query-" + "token"
        credential_targets = (
            "https://{}@example.invalid/repository.git".format(user_token),
            "https://user" + ":" + password + "@example.invalid/repository.git",
            "https://example.invalid/repository.git?access_{}={}".format("token", query_token),
            "https://example.invalid/repository.git#visible-fragment-secret",
            "ssh://user:" + password + "@example.invalid/repository.git",
            "ssh://user%3Avisible-percent-secret@example.invalid/repository.git",
            "user%3Avisible-percent-secret@example.invalid:repository.git",
            "custom+git://example.invalid/repository.git",
            "ext::visible-helper-command",
        )
        for remote_target in credential_targets:
            with self.subTest(remote_target=remote_target.split("@")[0]):
                self.git(self.target, "remote", "set-url", "--push", "origin", remote_target)
                blocked = self.invoke("inspect")
                self.assertEqual(blocked["status"], "BLOCKED")
                serialized = json.dumps(blocked, ensure_ascii=False)
                self.assertNotIn(remote_target, serialized)
                self.assertNotIn("visible-token", serialized)
                self.assertNotIn("visible-password", serialized)
                self.assertNotIn("visible-query-token", serialized)
                self.assertNotIn("visible-fragment-secret", serialized)
                self.assertNotIn("visible-percent-secret", serialized)
                self.assertTrue(any("get-url --push" in item["source"] for item in blocked["evidence"]))
                self.assertFalse(any("ls-remote" in item["source"] for item in blocked["evidence"]))

        quoted_target = str(self.base / ("missing-'quoted-" + "x" * 220 + ".git"))
        self.git(self.target, "remote", "set-url", "--push", "origin", quoted_target)
        unavailable = self.invoke("inspect")
        serialized = json.dumps(unavailable, ensure_ascii=False)
        self.assertEqual(unavailable["status"], "BLOCKED")
        self.assertNotIn(quoted_target, serialized)
        self.assertNotIn("missing-'quoted", serialized)
        remote_evidence = [item for item in unavailable["evidence"] if "ls-remote" in item["source"]]
        self.assertTrue(remote_evidence)
        self.assertTrue(all("status=FAIL" in item["reference"] and "ref_count=0" in item["reference"] for item in remote_evidence))
        self.assertTrue(all("output=" not in item["reference"] for item in remote_evidence))

    def test_malformed_scp_targets_block_before_transport(self) -> None:
        malformed_targets = (
            "-oProxyCommand=visible-command:repo",
            "-user@example.invalid:repo",
            "user@-example.invalid:repo",
            "user@extra@example.invalid:repo",
            "@example.invalid:repo",
            "user@:repo",
            ":repo",
            "example.invalid:",
        )
        for remote_target in malformed_targets:
            with self.subTest(remote_target=remote_target):
                self.git(self.target, "config", "remote.origin.pushurl", remote_target)
                blocked = self.invoke("inspect")
                self.assertEqual(blocked["status"], "BLOCKED", blocked)
                self.assertEqual(blocked["error"]["location"], "remote.target")
                self.assertFalse(any("ls-remote" in item["source"] or " push " in item["source"] for item in blocked["evidence"]))
                self.assertNotIn(remote_target, json.dumps(blocked, ensure_ascii=False))

        for remote_target in ("example.invalid:repo\x1b", "user\texample.invalid:repo"):
            with self.subTest(remote_target=repr(remote_target)):
                with self.assertRaises(delivery.DeliveryError) as raised:
                    delivery.canonical_remote_target(remote_target)
                self.assertEqual(raised.exception.status, "BLOCKED")

    def test_scp_path_semantics_and_username_are_part_of_target_identity(self) -> None:
        relative = delivery.canonical_remote_target("alice@EXAMPLE.invalid:team/repo.git")
        absolute = delivery.canonical_remote_target("alice@EXAMPLE.invalid:/team/repo.git")
        self.assertEqual(relative, "alice@example.invalid:team/repo.git")
        self.assertEqual(absolute, "alice@example.invalid:/team/repo.git")
        self.assertNotEqual(relative, absolute)
        self.assertNotEqual(
            delivery.remote_target_fingerprint(relative),
            delivery.remote_target_fingerprint(absolute),
        )
        self.assertNotEqual(
            delivery.remote_target_fingerprint("ssh://alice@example.invalid/team/repo.git"),
            delivery.remote_target_fingerprint("ssh://bob@example.invalid/team/repo.git"),
        )
        self.assertNotEqual(
            delivery.remote_target_fingerprint("alice@example.invalid:team/repo.git"),
            delivery.remote_target_fingerprint("bob@example.invalid:team/repo.git"),
        )

    def test_isolated_transport_preserves_scp_relative_execution_path(self) -> None:
        wrapper_dir = self.base / "ssh-wrapper"
        wrapper_dir.mkdir()
        arguments = wrapper_dir / "arguments"
        wrapper = wrapper_dir / "ssh"
        wrapper.write_text(
            "#!/bin/sh\nprintf '%s\\n' \"$@\" >> \"$SSH_ARGUMENTS\"\nexit 1\n",
            encoding="utf-8",
        )
        wrapper.chmod(0o755)
        env = os.environ.copy()
        env.update(
            {
                "PATH": "{}{}{}".format(wrapper_dir, os.pathsep, env.get("PATH", "")),
                "GIT_SSH_VARIANT": "ssh",
                "SSH_ARGUMENTS": str(arguments),
            }
        )
        previous = os.environ.copy()
        try:
            os.environ.clear()
            os.environ.update(env)
            result = delivery.run_git(
                self.target,
                "ls-remote",
                "--",
                delivery.canonical_remote_target("EXAMPLE.invalid:team/repo.git"),
                remote_action=True,
                isolated_transport=True,
            )
        finally:
            os.environ.clear()
            os.environ.update(previous)
        self.assertNotEqual(result.returncode, 0)
        execution_arguments = arguments.read_text(encoding="utf-8")
        self.assertIn("git-upload-pack 'team/repo.git'", execution_arguments)
        self.assertNotIn("git-upload-pack '/team/repo.git'", execution_arguments)

    def test_provider_managed_ref_change_is_recorded_without_false_failure(self) -> None:
        hook = self.remote / "hooks" / "post-receive"
        hook.write_text(
            """#!/bin/sh
while read old_sha new_sha ref_name; do
  {git} --git-dir={remote} update-ref refs/pull/1/head "$new_sha"
done
""".format(git=shlex.quote(shutil.which("git") or "git"), remote=shlex.quote(str(self.remote))),
            encoding="utf-8",
        )
        hook.chmod(0o755)
        committed = self.commit_delivery_change()
        pushed = self.invoke("push")
        self.assertEqual(pushed["status"], "PASS", pushed)
        self.assertEqual(pushed["details"]["remote_sha"], committed["details"]["commit_sha"])
        self.assertEqual(pushed["details"]["non_branch_tag_ref_changes"], ["refs/pull/1/head"])
        self.assertIn("refs/pull/1/head", pushed["details"]["remote_ref_changes"])

    def test_push_blocks_config_expansion_and_reports_unexpected_remote_refs(self) -> None:
        committed = self.commit_delivery_change()
        first_sha = committed["details"]["commit_sha"]
        self.git(self.target, "tag", "-a", "local-only", "-m", "local-only", first_sha)
        self.git(self.target, "config", "push.followTags", "true")
        self.git(self.target, "config", "remote.origin.mirror", "true")
        mirror = self.invoke("push")
        self.assertEqual(mirror["status"], "BLOCKED")
        self.assertIn("Mirror Push", mirror["error"]["cause"])
        self.git(self.target, "config", "--unset", "remote.origin.mirror")
        self.git(
            self.target,
            "config",
            "--add",
            "remote.origin.push",
            "refs/tags/local-only:refs/tags/configured-extra",
        )
        pushed = self.invoke("push")
        self.assertEqual(pushed["status"], "PASS", pushed)
        remote_refs = self.git(self.remote, "for-each-ref", "--format=%(refname)").stdout.splitlines()
        self.assertNotIn("refs/tags/local-only", remote_refs)

        hook = self.remote / "hooks" / "post-receive"
        hook.write_text(
            """#!/bin/sh
while read old_sha new_sha ref_name; do
  {git} --git-dir={remote} update-ref refs/tags/unexpected "$new_sha"
done
""".format(git=shlex.quote(shutil.which("git") or "git"), remote=shlex.quote(str(self.remote))),
            encoding="utf-8",
        )
        hook.chmod(0o755)
        (self.target / "second.txt").write_text("two\n", encoding="utf-8")
        self.git(self.target, "add", "second.txt")
        second = self.invoke("commit", message="feat: second delivery")
        second_sha = second["details"]["commit_sha"]
        failed = self.invoke("push")
        self.assertEqual(failed["status"], "FAIL")
        self.assertEqual(failed["details"]["remote_sha"], second_sha)
        self.assertIn("refs/tags/unexpected", failed["details"]["remote_ref_changes"])
        self.assertTrue(any("refs/tags/unexpected" in target for target in failed["changed_targets"]))

    def test_commit_rejects_empty_unstaged_untracked_and_dirty_baseline(self) -> None:
        empty = self.invoke("commit", message="test: empty")
        self.assertEqual(empty["status"], "BLOCKED")
        self.assertIn("Index 为空", empty["error"]["cause"])

        self.stage_delivery_change()
        (self.target / "untracked.txt").write_text("no\n", encoding="utf-8")
        untracked = self.invoke("commit", message="test: reject untracked")
        self.assertEqual(untracked["status"], "BLOCKED")
        self.assertTrue(untracked["details"]["worktree_status"]["untracked"])
        (self.target / "untracked.txt").unlink()

        (self.target / "delivered.txt").write_text("changed after stage\n", encoding="utf-8")
        unstaged = self.invoke("commit", message="test: reject unstaged")
        self.assertEqual(unstaged["status"], "BLOCKED")
        self.assertTrue(unstaged["details"]["worktree_status"]["unstaged"])
        (self.target / "delivered.txt").write_text("ready\n", encoding="utf-8")

        (self.repo / "baseline.txt").write_text("dirty\n", encoding="utf-8")
        baseline = self.invoke("commit", message="test: reject dirty baseline")
        self.assertEqual(baseline["status"], "BLOCKED")
        self.assertIn("基准不是 clean", baseline["error"]["cause"])

    def test_wrong_branch_repo_upstream_and_remote_are_rejected(self) -> None:
        self.git(self.target, "switch", "-c", "unexpected-branch")
        wrong_branch = self.invoke("inspect")
        self.assertEqual(wrong_branch["status"], "BLOCKED")
        self.assertIn("Branch", wrong_branch["error"]["cause"])

        self.git(self.target, "switch", BRANCH)
        (self.target / "pending.txt").write_text("pending\n", encoding="utf-8")
        dirty_push = self.invoke("push")
        self.assertEqual(dirty_push["status"], "BLOCKED")
        self.assertIn("必须 clean", dirty_push["error"]["cause"])
        (self.target / "pending.txt").unlink()

        other = self.base / "other.git"
        self.run_ok("git", "init", "--bare", str(other))
        self.git(self.target, "remote", "add", "other", str(other))
        self.git(self.target, "config", "branch.{}.remote".format(BRANCH), "other")
        self.git(self.target, "config", "branch.{}.merge".format(BRANCH), "refs/heads/{}".format(BRANCH))
        wrong_upstream = self.invoke("push")
        self.assertEqual(wrong_upstream["status"], "BLOCKED")
        self.assertIn("Upstream", wrong_upstream["error"]["cause"])

        self.git(self.target, "config", "--unset", "branch.{}.remote".format(BRANCH))
        self.git(self.target, "config", "--unset", "branch.{}.merge".format(BRANCH))
        missing = self.invoke("inspect", remote="missing")
        self.assertEqual(missing["status"], "NOT_CONFIGURED")
        malformed = self.invoke("inspect", remote="../origin")
        self.assertEqual(malformed["status"], "BLOCKED")

        self.git(self.repo, "worktree", "remove", str(self.target))
        self.target.mkdir(parents=True)
        self.git(self.target, "init")
        self.git(self.target, "config", "user.email", "local-test@example.invalid")
        self.git(self.target, "config", "user.name", "Local Test")
        (self.target / "other.txt").write_text("other\n", encoding="utf-8")
        self.git(self.target, "add", "other.txt")
        self.git(self.target, "commit", "-m", "other")
        self.git(self.target, "branch", "-M", BRANCH)
        wrong_repo = self.invoke("commit", message="test: wrong repo")
        self.assertEqual(wrong_repo["status"], "BLOCKED")
        self.assertIn("linked Git Worktree", wrong_repo["error"]["cause"])

    def test_missing_git_remote_failure_and_forbidden_cli_are_real_statuses(self) -> None:
        env = os.environ.copy()
        env["PATH"] = ""
        no_git = self.invoke("inspect", env=env)
        self.assertEqual(no_git["status"], "NOT_CONFIGURED")
        self.assertEqual(no_git["error"]["location"], "runtime.git")

        self.git(self.target, "remote", "set-url", "origin", str(self.base / "absent.git"))
        unavailable = self.invoke("inspect")
        self.assertEqual(unavailable["status"], "BLOCKED")
        self.assertTrue(any("ls-remote" in item["source"] for item in unavailable["evidence"]))

        forbidden_action = self.invoke("merge")
        self.assertEqual(forbidden_action["status"], "BLOCKED")
        forbidden_option = self.invoke("commit", message="test: forbidden", extra=["--amend"])
        self.assertEqual(forbidden_option["status"], "BLOCKED")
        forbidden_force = self.invoke("push", extra=["--force"])
        self.assertEqual(forbidden_force["status"], "BLOCKED")

    def test_commit_handoff_blocks_legacy_topic_only_binding(self) -> None:
        identity = "refs/dsh/issue-bases/REQ-001/ISSUE-001-deliver-story/{}/service/tiny-service/main".format(BRANCH)
        legacy = "refs/dsh/issue-bases/{}/service/tiny-service/main".format(BRANCH)
        self.git(self.repo, "update-ref", "-d", identity)
        self.git(self.repo, "update-ref", legacy, self.repo_base_sha)
        inspected = self.invoke("inspect")
        self.assertEqual(inspected["status"], "BLOCKED")
        self.assertIn("topic-only", inspected["error"]["cause"])
        self.stage_delivery_change()
        committed = self.invoke("commit", message="test: must not inherit legacy identity")
        self.assertEqual(committed["status"], "BLOCKED")

    def test_all_five_deterministic_branch_mappings(self) -> None:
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
            branch = "{}/{}".format(branch_type, issue_topic)
            target = self.workspace / "worktrees" / work_item / "{}-tiny-service".format(issue)
            target.parent.mkdir()
            self.git(self.repo, "worktree", "add", "-b", branch, str(target), "HEAD")
            self.git(self.repo, "update-ref", "refs/dsh/issue-bases/{}/{}/{}/service/tiny-service/main".format(work_item, issue, branch), self.repo_base_sha)
            with self.subTest(work_item=work_item):
                inspected = self.invoke("inspect", work_item=work_item, issue=issue)
                self.assertEqual(inspected["status"], "PASS")
                self.assertEqual(inspected["details"]["branch"], branch)
                authorized = self.invoke("authorize-review", work_item=work_item, issue=issue)
                self.assertEqual(authorized["status"], "PASS")
                self.assertEqual(
                    authorized["details"]["review_authorization_ref"],
                    self.authority_ref(authorized["details"]["local_sha"], work_item=work_item, issue=issue),
                )

    def test_legacy_work_item_accepts_eight_digit_issue_sequence(self) -> None:
        work_item = "REQ-123"
        issue = "ISSUE-20260230-eight-digit-sequence"
        branch = "feature/eight-digit-sequence"
        target = self.workspace / "worktrees" / work_item / "{}-tiny-service".format(issue)
        target.parent.mkdir()
        self.git(self.repo, "worktree", "add", "-b", branch, str(target), self.repo_base_sha)
        self.git(self.repo, "update-ref", "refs/dsh/issue-bases/{}/{}/{}/service/tiny-service/main".format(work_item, issue, branch), self.repo_base_sha)
        inspected = self.invoke("inspect", work_item=work_item, issue=issue)
        self.assertEqual(inspected["status"], "PASS")
        self.assertEqual(inspected["details"]["branch"], branch)

    def test_date_requirement_workspace_protocol_commit(self) -> None:
        work_item = "REQ-20260820-simplify-workflow"
        issue = "ISSUE-20260820-update-git-rules"
        branch = "feature/update-git-rules"
        target = self.workspace / "worktrees" / work_item / "{}-workspace".format(issue)
        target.parent.mkdir()
        self.git(self.workspace, "worktree", "add", "-b", branch, str(target), "HEAD")
        self.git(self.workspace, "update-ref", "refs/dsh/issue-bases/{}/{}/{}/workspace/workspace/master".format(work_item, issue, branch), self.workspace_base_sha)
        (target / "change.txt").write_text("ready\n", encoding="utf-8")
        self.git(target, "add", "change.txt")
        committed = self.invoke(
            "commit",
            message="docs: update git rules",
            work_item=work_item,
            issue=issue,
            target_kind="workspace",
            service=None,
        )
        self.assertEqual(committed["status"], "PASS")
        self.assertTrue(Path(committed["details"]["repo"]).samefile(self.workspace))
        self.assertEqual(committed["details"]["branch"], branch)
        self.assertEqual(committed["details"]["guard"]["tree"], committed["details"]["frozen_tree"])
        authorized = self.invoke("authorize-review", work_item=work_item, issue=issue, target_kind="workspace", service=None)
        self.assertEqual(authorized["status"], "PASS")
        self.assertEqual(
            authorized["details"]["review_authorization_ref"],
            self.authority_ref(authorized["details"]["local_sha"], work_item=work_item, issue=issue),
        )
        self.assertEqual(self.git(target, "cat-file", "-t", authorized["details"]["review_authorization_blob"]).stdout.strip(), "blob")

    def test_workspace_commit_invokes_guard_before_ref_side_effect(self) -> None:
        work_item = "REQ-20260820-simplify-workflow"
        issue = "ISSUE-20260820-block-instance"
        branch = "feature/block-instance"
        target = self.workspace / "worktrees" / work_item / "{}-workspace".format(issue)
        target.parent.mkdir()
        self.git(self.workspace, "worktree", "add", "-b", branch, str(target), self.workspace_base_sha)
        self.git(self.workspace, "update-ref", "refs/dsh/issue-bases/{}/{}/{}/workspace/workspace/master".format(work_item, issue, branch), self.workspace_base_sha)
        instance = target / "work/requirements/REQ-20260820-example/requirement.md"
        instance.parent.mkdir(parents=True)
        instance.write_text("instance\n", encoding="utf-8")
        self.git(target, "add", str(instance.relative_to(target)))
        before = self.git(target, "rev-parse", "HEAD").stdout.strip()
        blocked = self.invoke("commit", message="test: must block", work_item=work_item, issue=issue, target_kind="workspace", service=None)
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(self.git(target, "rev-parse", "HEAD").stdout.strip(), before)
        self.assertIn(str(instance.relative_to(target)), self.git(target, "diff", "--cached", "--name-only").stdout.splitlines())

    def test_active_merge_state_is_blocked_before_commit(self) -> None:
        (self.target / "branch-only.txt").write_text("branch\n", encoding="utf-8")
        self.git(self.target, "add", "branch-only.txt")
        self.git(self.target, "commit", "-m", "branch change")
        (self.repo / "main-only.txt").write_text("main\n", encoding="utf-8")
        self.git(self.repo, "add", "main-only.txt")
        self.git(self.repo, "commit", "-m", "main change")
        self.git(self.target, "merge", "--no-commit", "--no-ff", "main")

        blocked = self.invoke("commit", message="test: must not create merge commit")
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertIn("MERGE_HEAD", blocked["error"]["cause"])
        self.assertEqual(self.git(self.target, "rev-parse", "HEAD").stdout.strip(), blocked["details"]["local_sha"])


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(GitDeliveryTest)
    completed = unittest.TextTestRunner(verbosity=2).run(suite)
    if completed.wasSuccessful():
        print(
            json.dumps(
                {
                    "capability": "git-delivery",
                    "status": "PASS",
                    "evidence": [
                        "真实 staged Commit 已创建，Tree 与单父 SHA 均已验证",
                        "本地 bare Remote 已完成非强制 Push，local/upstream/remote SHA 一致",
                        "五类 Branch 已验证；重复 Push 幂等，dirty、空 Index、活动 Merge 与错误关联均被拒绝",
                        "实际唯一 Push Target、配置隔离、完整 Ref 差异和失败后副作用回读均已验证",
                        "缺失 Git/Remote 返回真实 NOT_CONFIGURED 或 BLOCKED，未模拟 PR/CI Provider",
                    ],
                },
                ensure_ascii=False,
                sort_keys=True,
            )
        )
    sys.exit(0 if completed.wasSuccessful() else 1)
