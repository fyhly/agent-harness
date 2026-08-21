#!/usr/bin/env python3
"""验证精确 Git 目标，并拒绝目标 master tree 中的 Work Item 实例。"""

import argparse
import datetime
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from typing import Dict, List, Optional, Tuple

ALLOWED = {b"work/README.md", b"work/requirements/README.md", b"work/bugs/README.md", b"work/incidents/README.md", b"work/tech-debt/README.md", b"work/maintenance/README.md"}
REGULAR_BLOB_MODES = {b"100644"}
SHA_RE = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
TARGET_ID_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")

class GuardError(Exception):
    def __init__(self, status: str, location: str, cause: str, fix: str, evidence: Optional[List[Dict[str, str]]] = None):
        super().__init__(cause)
        self.status, self.location, self.cause, self.fix = status, location, cause, fix
        self.evidence = evidence or []

def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec="seconds")

def proof(source: str, reference: str, summary: str) -> Dict[str, str]:
    return {"type": "command-output", "source": source, "timestamp": now(), "reference": reference, "summary": summary}

def git_env() -> Dict[str, str]:
    env = os.environ.copy()
    unsafe = {
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_REPLACE_REF_BASE", "GIT_NAMESPACE", "GIT_EXEC_PATH",
        "GIT_TEMPLATE_DIR", "GIT_CEILING_DIRECTORIES", "GIT_DISCOVERY_ACROSS_FILESYSTEM",
        "GIT_OPTIONAL_LOCKS", "GIT_ATTR_NOSYSTEM", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS",
        "GIT_LITERAL_PATHSPECS", "GIT_ICASE_PATHSPECS",
    }
    for name in list(env):
        if name in unsafe or name.startswith("GIT_CONFIG"):
            env.pop(name, None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    return env

def run_git(cwd: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "--no-replace-objects", "-c", "core.hooksPath={}".format(os.devnull), "-C", str(cwd), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, env=git_env())

def direct_ref_oid(repo: Path, reference: str, missing_ok: bool = False) -> Optional[str]:
    symbolic = run_git(repo, "symbolic-ref", "--quiet", reference)
    if symbolic.returncode == 0:
        raise GuardError("BLOCKED", reference, "协议 Ref 必须是 direct ref，不能是 symbolic ref", "修复协议 Ref 后重试")
    if symbolic.returncode != 1:
        raise GuardError("BLOCKED", reference, "无法验证协议 Ref 类型", "修复 Git ref database 后重试")
    listed = run_git(repo, "for-each-ref", "--format=%(refname)%00%(objectname)%00%(symref)", "--count=2", reference)
    rows = [os.fsdecode(row).split("\0") for row in listed.stdout.splitlines() if row]
    exact = [row for row in rows if len(row) == 3 and row[0] == reference]
    if listed.returncode or any(len(row) != 3 for row in rows):
        raise GuardError("BLOCKED", reference, "无法直接读取协议 Ref", "修复 Git ref database 后重试")
    if not exact:
        if missing_ok:
            return None
        raise GuardError("BLOCKED", reference, "协议 Ref 不存在", "恢复精确 direct ref 后重试")
    oid = exact[0][1].lower()
    if len(exact) != 1 or exact[0][2] or not SHA_RE.fullmatch(oid):
        raise GuardError("BLOCKED", reference, "协议 Ref 不是唯一有效 direct ref", "修复 Git ref database 后重试")
    typed = run_git(repo, "cat-file", "-t", oid)
    if typed.returncode or typed.stdout.strip() != b"commit":
        raise GuardError("BLOCKED", reference, "协议 Ref 未直接指向 commit", "修复协议 Ref 后重试")
    return oid


def binding_ref(repo: Path, work_item: str, issue: str, issue_branch: str, base_branch: str, target_kind: str, target_id: str) -> str:
    ref = "refs/dsh/issue-bases/{}/{}/{}/{}/{}/{}".format(work_item, issue, issue_branch, target_kind, target_id, base_branch)
    if run_git(repo, "check-ref-format", ref).returncode:
        raise GuardError("BLOCKED", "binding_ref", "Base/Target 绑定不是规范 Git Ref", "使用规范 Branch 与 Target ID")
    return ref

def verify_context(repository_root: Path, worktree_root: Path, work_item: str, issue: str, target_kind: str, target_id: str, issue_branch: str, base_branch: str, base_sha: str, tree: str) -> Tuple[List[Dict[str, str]], str]:
    proofs: List[Dict[str, str]] = []
    if target_kind not in ("workspace", "service") or not TARGET_ID_RE.fullmatch(target_id):
        raise GuardError("BLOCKED", "target", "Target kind/id 不规范", "显式提供 workspace|service 与规范 target id")
    if target_kind == "workspace" and target_id != "workspace":
        raise GuardError("BLOCKED", "target", "workspace target id 必须为 workspace", "使用 Skill 推导的 target id")
    if target_kind == "workspace":
        workspace_root = repository_root
    else:
        workspace_root = repository_root.parent.parent
        if repository_root.parent != workspace_root / "repos" or repository_root.name != target_id:
            raise GuardError("BLOCKED", "target", "service target 与 repos/<target-id> 不一致", "使用 Workspace 推导的 canonical Service Repo")
    try:
        worktree_root.relative_to(workspace_root / "worktrees")
    except ValueError as exc:
        raise GuardError("BLOCKED", "target", "Issue Worktree 不在 canonical worktrees/ 下", "使用 Issue Worktree 推导的精确目标") from exc
    if not SHA_RE.fullmatch(base_sha) or not SHA_RE.fullmatch(tree):
        raise GuardError("BLOCKED", "git_object", "Base SHA 与 Tree 必须是完整对象 ID", "提供完整 Base Commit 与冻结 Tree SHA")
    if not repository_root.is_dir() or not worktree_root.is_dir() or not (repository_root / ".git").is_dir() or (repository_root / ".git").is_symlink():
        raise GuardError("BLOCKED", "repository", "Repository/Worktree 路径或独立 .git 不满足契约", "使用已验证的独立 Repo 与 linked Worktree")

    repo_top = run_git(repository_root, "rev-parse", "--show-toplevel")
    worktree_top = run_git(worktree_root, "rev-parse", "--show-toplevel")
    common = run_git(worktree_root, "rev-parse", "--git-common-dir")
    current = run_git(worktree_root, "symbolic-ref", "--quiet", "--short", "HEAD")
    base_name = run_git(repository_root, "check-ref-format", "--branch", base_branch)
    issue_name = run_git(repository_root, "check-ref-format", "--branch", issue_branch)
    proofs.extend([proof("git rev-parse --show-toplevel <repo>", "exit={}".format(repo_top.returncode), "验证 Repository 规范顶层"), proof("git rev-parse --show-toplevel <worktree>", "exit={}".format(worktree_top.returncode), "验证 Worktree 规范顶层"), proof("git rev-parse --git-common-dir <worktree>", "exit={}".format(common.returncode), "验证 Worktree common-dir"), proof("git symbolic-ref --short HEAD", "exit={}".format(current.returncode), "验证当前 Issue Branch")])
    try:
        repo_top_path = Path(os.fsdecode(repo_top.stdout.strip())).resolve()
        worktree_top_path = Path(os.fsdecode(worktree_top.stdout.strip())).resolve()
        common_raw = Path(os.fsdecode(common.stdout.strip()))
        common_path = (common_raw if common_raw.is_absolute() else worktree_root / common_raw).resolve()
        if repo_top.returncode or not repo_top_path.samefile(repository_root):
            raise GuardError("BLOCKED", "repository", "repository-root 不是 Git 规范顶层", "传入完整 Repository 顶层", proofs)
        if worktree_top.returncode or not worktree_top_path.samefile(worktree_root):
            raise GuardError("BLOCKED", "worktree", "worktree-root 不是 Git 规范顶层", "传入完整 Issue Worktree 顶层", proofs)
        if common.returncode or not common_path.samefile(repository_root / ".git"):
            raise GuardError("BLOCKED", "common_dir", "Worktree 不属于指定 Repository", "使用 Issue Worktree 验证后的精确目标", proofs)
    except (FileNotFoundError, OSError) as exc:
        raise GuardError("BLOCKED", "git_paths", "无法规范验证 Git 路径：{}".format(exc), "修复 Git 目录后重试", proofs) from exc
    if base_name.returncode or os.fsdecode(base_name.stdout.strip()) != base_branch or issue_name.returncode or os.fsdecode(issue_name.stdout.strip()) != issue_branch:
        raise GuardError("BLOCKED", "branch", "Base/Issue Branch 不是规范 Branch 名", "使用规范精确 Branch", proofs)
    if current.returncode or os.fsdecode(current.stdout.strip()) != issue_branch:
        raise GuardError("BLOCKED", "branch", "当前 Branch 与显式 Issue Branch 不一致", "切换到已绑定 Issue Branch", proofs)

    replacements = run_git(repository_root, "for-each-ref", "--format=%(refname)", "refs/replace")
    proofs.append(proof("git for-each-ref refs/replace", "exit={}".format(replacements.returncode), "拒绝 object replacement refs"))
    grafts = common_path / "info" / "grafts"
    if replacements.returncode or replacements.stdout.strip() or (grafts.is_file() and grafts.stat().st_size):
        raise GuardError("BLOCKED", "git.replacement_state", "Repo 含 refs/replace、非空 info/grafts 或状态不可验证", "删除 replacement/graft 状态并以原生对象图重试", proofs)
    suffix = "/{}/{}/{}/{}".format(issue_branch, target_kind, target_id, base_branch)
    foreign, retired, symbolic = [], [], []
    for namespace in ("refs/dsh/issue-bases", "refs/dsh/retired-topic-bindings/heads", "refs/dsh/retired-topic-bindings/bases"):
        listed = run_git(repository_root, "for-each-ref", "--format=%(refname)%00%(symref)", namespace)
        proofs.append(proof("git for-each-ref {}".format(namespace), "exit={}".format(listed.returncode), "枚举同 Branch/Target/Base 的 direct 协议 refs"))
        if listed.returncode:
            raise GuardError("BLOCKED", "identity_refs", "无法枚举完整身份 refs", "修复 Git ref database 后重试", proofs)
        prefix = namespace + "/"
        for raw in listed.stdout.splitlines():
            fields = os.fsdecode(raw).split("\0")
            if len(fields) != 2:
                raise GuardError("BLOCKED", "identity_refs", "无法解析协议 refs", "修复 Git ref database 后重试", proofs)
            reference, symref = fields
            if not reference.endswith(suffix):
                continue
            if symref:
                symbolic.append(reference)
            owner_path = reference[len(prefix):-len(suffix)].strip("/")
            owner = owner_path.split("/") if owner_path else []
            if namespace.startswith("refs/dsh/retired-topic-bindings"):
                if owner and (len(owner) != 2 or owner != [work_item, issue]):
                    foreign.append(reference)
                else:
                    retired.append(reference)
                continue
            if not owner:  # Exact topic-only binding is rejected by the required identity binding below.
                continue
            if len(owner) != 2 or owner != [work_item, issue]:
                foreign.append(reference)
    if symbolic:
        raise GuardError("BLOCKED", "identity_refs", "协议 marker/binding 不能是 symbolic ref：{}".format(sorted(symbolic)), "修复为精确 direct refs", proofs)
    if retired:
        raise GuardError("BLOCKED", "retired_markers", "同一 Branch/Target/Base 存在 retired marker：{}".format(sorted(retired)), "仅 issue-worktree migrate-retired-binding 可消费 retired marker", proofs)
    if foreign:
        raise GuardError("BLOCKED", "identity_refs", "同一 Branch/Target/Base 已属于其他或无身份 owner：{}".format(sorted(foreign)), "使用原 owner 或新的 Issue topic；禁止第二身份", proofs)

    base_commit = run_git(repository_root, "rev-parse", "--verify", "{}^{{commit}}".format(base_sha))
    base_ref = direct_ref_oid(repository_root, "refs/heads/{}".format(base_branch))
    ref = binding_ref(repository_root, work_item, issue, issue_branch, base_branch, target_kind, target_id)
    bound = direct_ref_oid(repository_root, ref)
    issue_head = direct_ref_oid(repository_root, "refs/heads/{}".format(issue_branch))
    ancestor = run_git(repository_root, "merge-base", "--is-ancestor", base_sha, "refs/heads/{}".format(issue_branch))
    tree_type = run_git(repository_root, "cat-file", "-t", tree)
    tree_exact = run_git(repository_root, "rev-parse", "--verify", "{}^{{tree}}".format(tree))
    proofs.extend([proof("git rev-parse <base-sha>^{commit}", "exit={}".format(base_commit.returncode), "验证完整 Base Commit"), proof("git for-each-ref + symbolic-ref refs/heads/<base>", "direct_oid={}".format(base_ref), "验证 direct Base Branch"), proof("git for-each-ref + symbolic-ref <binding-ref>", "direct_oid={}".format(bound), "验证 direct Base/Target 绑定 Ref"), proof("git merge-base --is-ancestor <base> <issue>", "exit={}".format(ancestor.returncode), "验证绑定 Base 是 Issue HEAD 祖先"), proof("git cat-file -t <tree>", "exit={}; type={}".format(tree_type.returncode, os.fsdecode(tree_type.stdout.strip())), "验证冻结对象是 Tree")])
    if base_commit.returncode or os.fsdecode(base_commit.stdout.strip()).lower() != base_sha:
        raise GuardError("BLOCKED", "base_sha", "Base SHA 不是完整现存 Commit", "提供完整绑定 Base SHA", proofs)
    if base_ref is None:
        raise GuardError("BLOCKED", "base_branch", "Base Branch 不存在", "同步已确认 Base Branch", proofs)
    if bound != base_sha:
        raise GuardError("BLOCKED", "binding", "Base/Target 绑定缺失或不匹配", "通过 Issue Worktree 从精确 Base 创建", proofs)
    if issue_head is None or ancestor.returncode:
        raise GuardError("BLOCKED", "base_ancestry", "Issue Branch 不存在或不继承绑定 Base SHA", "从绑定 Base SHA 重建 Issue Branch", proofs)
    if tree_type.returncode or tree_type.stdout.strip() != b"tree" or tree_exact.returncode or os.fsdecode(tree_exact.stdout.strip()).lower() != tree:
        raise GuardError("BLOCKED", "tree", "冻结 Tree 对象无效或不精确", "重新 write-tree 并传入完整 Tree SHA", proofs)
    return proofs, ref

def guard_tree(repository_root: Path, worktree_root: Path, work_item: str, issue: str, target_kind: str, target_id: str, issue_branch: str, base_branch: str, base_sha: str, tree: str) -> Dict[str, object]:
    repository_root, worktree_root = repository_root.resolve(), worktree_root.resolve()
    base_sha, tree = base_sha.lower(), tree.lower()
    proofs, ref = verify_context(repository_root, worktree_root, work_item, issue, target_kind, target_id, issue_branch, base_branch, base_sha, tree)
    blocked: List[Tuple[bytes, bytes, bytes]] = []
    if target_kind == "workspace" and base_branch == "master":
        listed = run_git(repository_root, "ls-tree", "-r", "-z", tree, "--", "work")
        proofs.append(proof("git ls-tree -r -z <tree> -- work", "exit={}".format(listed.returncode), "检查冻结目标 Tree 的 work/ mode/type/path"))
        if listed.returncode:
            raise GuardError("FAIL", "tree", "无法读取冻结 Tree 的 work/ 条目", "修复 Git 对象后重试", proofs)
        for entry in (item for item in listed.stdout.split(b"\0") if item):
            header, separator, path = entry.partition(b"\t")
            fields = header.split()
            if not separator or len(fields) != 3:
                raise GuardError("FAIL", "tree", "无法解析冻结 Tree 条目", "保留对象并排查 Git 输出", proofs)
            mode, object_type, _ = fields
            if path not in ALLOWED or mode not in REGULAR_BLOB_MODES or object_type != b"blob":
                blocked.append((path, mode, object_type))
        services = run_git(repository_root, "show", "{}:docs/system/services.yaml".format(tree))
        runbooks = run_git(repository_root, "ls-tree", "-r", "-z", tree, "--", "docs/runbooks")
        proofs.extend([
            proof("git show <tree>:docs/system/services.yaml", "exit={}; exact_empty={}".format(services.returncode, services.stdout == b"schema_version: 1\nservices: {}\n"), "验证 master Service 注册表是精确空 mapping"),
            proof("git ls-tree -r -z <tree> -- docs/runbooks", "exit={}".format(runbooks.returncode), "检查 master 不跟踪具体 Service deployment runbook"),
        ])
        if services.returncode or services.stdout != b"schema_version: 1\nservices: {}\n":
            raise GuardError("BLOCKED", "docs/system/services.yaml", "目标 master Tree 的 services.yaml 不是精确 `services: {}` 空 mapping", "恢复通用精确空 Service 注册表", proofs)
        if runbooks.returncode:
            raise GuardError("FAIL", "docs/runbooks", "无法读取冻结 Tree 的 runbook 条目", "修复 Git 对象后重试", proofs)
        concrete_runbooks = []
        for entry in (item for item in runbooks.stdout.split(b"\0") if item):
            _, separator, path = entry.partition(b"\t")
            if not separator:
                raise GuardError("FAIL", "docs/runbooks", "无法解析冻结 Tree runbook 条目", "保留对象并排查 Git 输出", proofs)
            if path.startswith(b"docs/runbooks/") and path.endswith(b"-deployment.md"):
                concrete_runbooks.append(os.fsdecode(path))
        if concrete_runbooks:
            raise GuardError("BLOCKED", "docs/runbooks", "目标 master Tree 含具体 Service deployment runbook：{}".format(sorted(concrete_runbooks)), "只保留 generic README/provider docs；具体部署 Runbook 留在业务分支", proofs)
    if blocked:
        shown = [{"path": os.fsdecode(path), "mode": os.fsdecode(mode), "type": os.fsdecode(object_type)} for path, mode, object_type in sorted(blocked)]
        raise GuardError("BLOCKED", "work/", "目标 master Tree 含非白名单普通 blob：{}".format(shown), "仅保留允许路径的普通 blob README", proofs)
    return {"status": "PASS", "summary": "冻结 Tree 已通过 master path guard" if target_kind == "workspace" and base_branch == "master" else "已验证目标绑定；master path guard 不适用", "changed_targets": [], "evidence": proofs, "error": None, "next_action": None, "details": {"blocked_paths": [], "tree": tree, "binding_ref": ref, "target_kind": target_kind, "base_branch": base_branch}}

def main() -> int:
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--repository-root", required=True)
    parser.add_argument("--worktree-root", required=True)
    parser.add_argument("--work-item", required=True)
    parser.add_argument("--issue", required=True)
    parser.add_argument("--target-kind", choices=("workspace", "service"), required=True)
    parser.add_argument("--target-id", required=True)
    parser.add_argument("--issue-branch", required=True)
    parser.add_argument("--base-branch", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--tree", required=True)
    args = parser.parse_args()
    if shutil.which("git") is None:
        result = {"status": "NOT_CONFIGURED", "summary": "Git CLI 未配置", "changed_targets": [], "evidence": [], "error": {"location": "runtime.git", "cause": "Git CLI 未配置", "fix": "安装 Git"}, "next_action": "安装 Git", "details": {}}
    else:
        try:
            result = guard_tree(Path(args.repository_root), Path(args.worktree_root), args.work_item, args.issue, args.target_kind, args.target_id, args.issue_branch, args.base_branch, args.base_sha, args.tree)
        except GuardError as exc:
            result = {"status": exc.status, "summary": exc.cause, "changed_targets": [], "evidence": exc.evidence, "error": {"location": exc.location, "cause": exc.cause, "fix": exc.fix}, "next_action": exc.fix, "details": {}}
        except Exception as exc:
            result = {"status": "FAIL", "summary": "未处理的 guard 错误", "changed_targets": [], "evidence": [], "error": {"location": "runtime", "cause": str(exc), "fix": "保留状态并排障"}, "next_action": "保留状态并排障", "details": {}}
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1

if __name__ == "__main__":
    sys.exit(main())
