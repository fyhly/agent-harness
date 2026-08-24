#!/usr/bin/env python3
"""安全管理固定布局中的 Issue 级 Git worktree。"""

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


SLUG = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
DATE_REQUIREMENT_RE = re.compile(r"^REQ-([0-9]{8})-(" + SLUG + r")$")
LEGACY_WORK_ITEM_RE = re.compile(r"^(REQ|BUG|INC|DEBT|MAINT)-[0-9]{3,}$")
DATE_ISSUE_RE = re.compile(r"^ISSUE-([0-9]{8})-(" + SLUG + r")$")
LEGACY_ISSUE_RE = re.compile(r"^ISSUE-([0-9]{3,})-(" + SLUG + r")$")
SERVICE_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
SHA_RE = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
BRANCH_TYPES = {
    "REQ": "feature",
    "BUG": "feature",
    "INC": "feature",
    "DEBT": "feature",
    "MAINT": "feature",
}


class ContractError(Exception):
    def __init__(
        self,
        status: str,
        location: str,
        cause: str,
        fix: str,
        proofs: Optional[List[Dict[str, str]]] = None,
        changed_targets: Optional[List[str]] = None,
        details: Optional[Dict[str, object]] = None,
    ) -> None:
        super().__init__(cause)
        self.status = status
        self.location = location
        self.cause = cause
        self.fix = fix
        self.proofs = proofs or []
        self.changed_targets = changed_targets or []
        self.details = details or {}


class JsonParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise ContractError("BLOCKED", "input", message, "按 SKILL.md 提供完整且有效的参数")


def now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec="seconds")


def evidence(kind: str, source: str, reference: str, summary: str) -> Dict[str, str]:
    return {
        "type": kind,
        "source": source,
        "timestamp": now(),
        "reference": reference,
        "summary": summary,
    }


def result(
    status: str,
    summary: str,
    changed_targets: Optional[List[str]] = None,
    proofs: Optional[List[Dict[str, str]]] = None,
    error: Optional[Dict[str, str]] = None,
    next_action: Optional[str] = None,
    details: Optional[Dict[str, object]] = None,
) -> Dict[str, object]:
    return {
        "status": status,
        "summary": summary,
        "changed_targets": changed_targets or [],
        "evidence": proofs or [],
        "error": error,
        "next_action": next_action,
        "details": details or {},
    }


def fail(exc: ContractError, proofs: Optional[List[Dict[str, str]]] = None) -> Dict[str, object]:
    return result(
        exc.status,
        exc.cause,
        changed_targets=exc.changed_targets,
        proofs=exc.proofs or proofs,
        error={"location": exc.location, "cause": exc.cause, "fix": exc.fix},
        next_action=exc.fix,
        details=exc.details,
    )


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


def run_git(cwd: Path, *args: str, input_text: Optional[str] = None, reconcile_timeout: bool = False) -> subprocess.CompletedProcess:
    try:
        return subprocess.run(
            ["git", "--no-replace-objects", "-c", "core.hooksPath={}".format(os.devnull), "-C", str(cwd), *args],
            input=input_text,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env=git_env(),
            timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        if reconcile_timeout:
            stdout, stderr = exc.stdout or "", exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode(errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode(errors="replace")
            completed = subprocess.CompletedProcess(["git", "-C", str(cwd), *args], 124, stdout, "{}\ntimeout=30s; 动作可能已产生副作用".format(stderr).strip())
            completed.timed_out = True
            return completed
        raise ContractError("FAIL", "git.{}".format(args[0] if args else "command"), "Git 命令在 30 秒内未完成", "先 inspect 实际 Git 状态，禁止盲目重试") from exc


def command_reference(proc: subprocess.CompletedProcess) -> str:
    output = (proc.stdout + proc.stderr).strip().replace("\n", " | ")
    return "exit={}; output={}".format(proc.returncode, output[:1000] or "<empty>")


def direct_ref_oid(repo: Path, reference: str, object_type: str = "commit", missing_ok: bool = False) -> Optional[str]:
    symbolic = run_git(repo, "symbolic-ref", "--quiet", reference)
    if symbolic.returncode == 0:
        raise ContractError("BLOCKED", reference, "协议 Ref 必须是 direct ref，不能是 symbolic ref", "修复协议 Ref 后重试")
    if symbolic.returncode != 1:
        raise ContractError("BLOCKED", reference, "无法验证协议 Ref 类型", "修复 Git ref database 后重试")
    listed = run_git(repo, "for-each-ref", "--format=%(refname)%00%(objectname)%00%(symref)", "--count=2", reference)
    rows = [row.split("\0") for row in listed.stdout.splitlines() if row]
    if listed.returncode or any(len(row) != 3 for row in rows):
        raise ContractError("BLOCKED", reference, "无法直接读取协议 Ref", "修复 Git ref database 后重试")
    exact = [row for row in rows if row[0] == reference]
    if not exact:
        if missing_ok:
            return None
        raise ContractError("BLOCKED", reference, "协议 Ref 不存在", "恢复精确 direct ref 后重试")
    if len(exact) != 1 or exact[0][2] or not SHA_RE.fullmatch(exact[0][1]):
        raise ContractError("BLOCKED", reference, "协议 Ref 不是唯一有效 direct ref", "修复 Git ref database 后重试")
    oid = exact[0][1].lower()
    typed = run_git(repo, "cat-file", "-t", oid)
    if typed.returncode or typed.stdout.strip() != object_type:
        raise ContractError("BLOCKED", reference, "协议 Ref 未直接指向 {}".format(object_type), "修复协议 Ref 后重试")
    return oid


def inside(root: Path, candidate: Path) -> bool:
    try:
        return os.path.commonpath([str(root), str(candidate)]) == str(root)
    except ValueError:
        return False


def validate_identifier(value: str, pattern: re.Pattern, name: str) -> None:
    if Path(value).is_absolute() or ".." in Path(value).parts or not pattern.fullmatch(value):
        raise ContractError(
            "BLOCKED",
            name,
            "{} 不符合固定格式或试图覆盖路径：{}".format(name, value),
            "提供符合 SKILL.md 正则约束的 {}".format(name),
        )


def safe_path(root: Path, candidate: Path, location: str) -> Path:
    resolved = candidate.resolve(strict=False)
    if not inside(root, resolved):
        raise ContractError(
            "BLOCKED",
            location,
            "路径解析后越过 Workspace 边界：{}".format(candidate),
            "移除越界符号链接并使用固定 Workspace 布局",
        )
    return resolved


def reject_symlink(path: Path, location: str) -> None:
    if path.is_symlink():
        raise ContractError(
            "BLOCKED",
            location,
            "固定路径不得是符号链接：{}".format(path),
            "移除符号链接并创建边界内的真实目录",
        )


def git_path(cwd: Path, raw: str) -> Path:
    path = Path(raw.strip())
    return (path if path.is_absolute() else cwd / path).resolve()


def require_git() -> None:
    if shutil.which("git") is None:
        raise ContractError(
            "NOT_CONFIGURED",
            "runtime.git",
            "Git CLI 未配置",
            "安装 Git 并确保 git 可从 PATH 调用",
            [evidence("环境", "PATH lookup", "git=not-found", "Git CLI 配置检查未找到可执行文件")],
        )


def valid_date(value: str, location: str) -> None:
    try:
        parsed = datetime.datetime.strptime(value, "%Y%m%d")
    except ValueError as exc:
        raise ContractError("BLOCKED", location, "日期不是有效 YYYYMMDD：{}".format(value), "提供真实日历日期") from exc
    if parsed.strftime("%Y%m%d") != value:
        raise ContractError("BLOCKED", location, "日期不是规范 YYYYMMDD：{}".format(value), "提供八位 YYYYMMDD")


def validate_work_identifiers(work_item: str, issue: str) -> str:
    dated_item = DATE_REQUIREMENT_RE.fullmatch(work_item)
    legacy_item = LEGACY_WORK_ITEM_RE.fullmatch(work_item)
    if dated_item:
        valid_date(dated_item.group(1), "work_item")
        dated_issue = DATE_ISSUE_RE.fullmatch(issue)
        if not dated_issue:
            raise ContractError("BLOCKED", "issue", "日期型 Requirement 只能搭配日期型 Issue", "使用 ISSUE-YYYYMMDD-slug")
        valid_date(dated_issue.group(1), "issue")
        return dated_issue.group(2)
    if not legacy_item:
        raise ContractError("BLOCKED", "work_item", "Work Item 不符合日期型 Requirement 或旧五类格式", "按 SKILL.md 提供 Work Item")
    legacy_issue = LEGACY_ISSUE_RE.fullmatch(issue)
    if not legacy_issue:
        raise ContractError("BLOCKED", "issue", "旧 Work Item 只能搭配旧序号 Issue", "使用 ISSUE-<sequence>-slug")
    return legacy_issue.group(2)


def resolve_inputs(args: argparse.Namespace) -> Tuple[Path, Path, Path, str, str, str, str, str]:
    if sys.version_info < (3, 9):
        raise ContractError("NOT_CONFIGURED", "runtime.python", "需要 Python 3.9 或更高版本", "使用 Python 3.9+ 运行本脚本")
    require_git()
    topic = validate_work_identifiers(args.work_item, args.issue)
    if not SHA_RE.fullmatch(args.base_sha):
        raise ContractError("BLOCKED", "base_sha", "Base SHA 必须是完整 40/64 位十六进制", "提供完整 Base Commit SHA")
    if args.target_kind == "workspace":
        if args.service is not None:
            raise ContractError("BLOCKED", "target", "workspace target 不接受 --service", "移除 --service 或改用 --target-kind service")
        target_id = "workspace"
    else:
        if args.service is None:
            raise ContractError("BLOCKED", "service", "service target 必须显式提供 --service", "提供真实 Service ID")
        validate_identifier(args.service, SERVICE_RE, "service")
        target_id = args.service

    raw_root = Path(args.workspace_root)
    if ".." in raw_root.parts:
        raise ContractError("BLOCKED", "workspace_root", "workspace_root 不得包含 .. 路径段", "传入规范化后的 Workspace 根路径")
    root = raw_root.resolve()
    if not root.is_dir():
        raise ContractError("BLOCKED", "workspace_root", "Workspace 根目录不存在：{}".format(root), "传入现存 Workspace 根目录")

    repos = root / "repos"
    worktrees = root / "worktrees"
    reject_symlink(repos, "repos")
    reject_symlink(worktrees, "worktrees")
    if not repos.is_dir() or not worktrees.is_dir():
        raise ContractError("BLOCKED", "workspace.layout", "Workspace 必须包含真实的 repos/ 与 worktrees/ 目录", "按架构基线创建 repos/ 与 worktrees/ 目录")

    item_dir = worktrees / args.work_item
    suffix = "service-workspace" if args.target_kind == "service" and target_id == "workspace" else target_id
    target = item_dir / "{}-{}".format(args.issue, suffix)
    repo = root if args.target_kind == "workspace" else repos / target_id
    for path, location in ((item_dir, "work_item_path"), (target, "worktree_path"), (repo, "repo_path")):
        safe_path(root, path, location)
        reject_symlink(path, location)
    if item_dir.exists() and not item_dir.is_dir():
        raise ContractError("BLOCKED", "work_item_path", "Work Item 固定路径被非目录对象占用：{}".format(item_dir), "移除路径碰撞后重试")
    if target.exists() and not target.is_dir():
        raise ContractError("BLOCKED", "worktree_path", "Worktree 固定路径被非目录对象占用：{}".format(target), "移除路径碰撞后重试")

    branch = "{}/{}".format(BRANCH_TYPES[args.work_item.split("-", 1)[0]], topic)
    return root, repo, target, branch, args.target_kind, target_id, args.base_branch, args.base_sha.lower()


def reject_replace_and_grafts(repo: Path) -> List[Dict[str, str]]:
    common = run_git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    replacements = run_git(repo, "for-each-ref", "--format=%(refname)", "refs/replace")
    proofs = [
        evidence("命令输出", "git rev-parse --path-format=absolute --git-common-dir", command_reference(common), "解析 Git common-dir"),
        evidence("命令输出", "git for-each-ref refs/replace", command_reference(replacements), "拒绝 object replacement refs"),
    ]
    if common.returncode or replacements.returncode:
        raise ContractError("BLOCKED", "git.replacement_state", "无法验证 Git replace/graft 状态", "修复 Git 元数据后重试", proofs)
    grafts = Path(common.stdout.strip()) / "info" / "grafts"
    if replacements.stdout.strip() or (grafts.is_file() and grafts.stat().st_size):
        raise ContractError("BLOCKED", "git.replacement_state", "Repo 含 refs/replace 或非空 info/grafts", "删除 replacement/graft 状态并以原生对象图重试", proofs)
    return proofs


def reject_foreign_identity_refs(repo: Path, work_item: str, issue: str, branch: str, base_branch: str, target_kind: str, target_id: str, allow_retired: bool = False) -> List[Dict[str, str]]:
    suffix = "/{}/{}/{}/{}".format(branch, target_kind, target_id, base_branch)
    foreign, retired, symbolic = [], [], []
    proofs = []
    for namespace in ("refs/dsh/issue-bases", "refs/dsh/retired-topic-bindings/heads", "refs/dsh/retired-topic-bindings/bases"):
        listed = run_git(repo, "for-each-ref", "--format=%(refname)%00%(symref)", namespace)
        proofs.append(evidence("命令输出", "git for-each-ref {}".format(namespace), command_reference(listed), "枚举同 Branch/Target/Base 的 direct 身份 refs"))
        if listed.returncode:
            raise ContractError("BLOCKED", "identity_refs", "无法枚举完整身份 refs", "修复 Git ref database 后重试", proofs)
        prefix = namespace + "/"
        for row in listed.stdout.splitlines():
            fields = row.split("\0")
            if len(fields) != 2:
                raise ContractError("BLOCKED", "identity_refs", "无法解析协议 refs", "修复 Git ref database 后重试", proofs)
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
            if not owner:  # Exact topic-only binding is handled by the legacy migration gate below.
                continue
            if len(owner) != 2 or owner != [work_item, issue]:
                foreign.append(reference)
    if symbolic:
        raise ContractError("BLOCKED", "identity_refs", "协议 marker/binding 不能是 symbolic ref：{}".format(sorted(symbolic)), "修复为精确 direct refs；不得重定向协议操作", proofs)
    if retired and not allow_retired:
        raise ContractError("BLOCKED", "retired_markers", "同一 Branch/Target/Base 存在 retired marker：{}".format(sorted(retired)), "仅显式 migrate-retired-binding 可消费 retired marker", proofs)
    if foreign:
        raise ContractError("BLOCKED", "identity_refs", "同一 Branch/Target/Base 已属于其他或无身份 owner：{}".format(sorted(foreign)), "使用原 owner 或新的 Issue topic；禁止创建第二身份", proofs)
    return proofs


def validate_repo(repo: Path) -> List[Dict[str, str]]:
    if not repo.is_dir() or not (repo / ".git").is_dir() or (repo / ".git").is_symlink():
        raise ContractError(
            "BLOCKED",
            str(repo),
            "Repo 不存在或不是具有独立 .git/ 目录的 Git 基准 Worktree",
            "在 repos/<service>/ 放置独立、非 Submodule、非 linked worktree 的 Git Repo",
        )
    top = run_git(repo, "rev-parse", "--show-toplevel")
    if top.returncode or Path(top.stdout.strip()).resolve() != repo.resolve():
        raise ContractError(
            "BLOCKED",
            str(repo),
            "Repo 的 Git 顶层与固定路径不一致",
            "修复 repos/<service>/ 的独立 Git Repo 布局",
        )
    status = run_git(repo, "status", "--porcelain", "--untracked-files=all")
    proof = evidence(
        "命令输出",
        "git -C {} status --porcelain --untracked-files=all".format(repo),
        command_reference(status),
        "Git 基准 Worktree 状态检查",
    )
    if status.returncode:
        raise ContractError("BLOCKED", str(repo), "无法读取 Repo 状态", "修复 Repo 后重试", [proof])
    if status.stdout.strip():
        raise ContractError(
            "BLOCKED",
            str(repo),
            "Repo 基准 Worktree 为 dirty",
            "先在 Repo 中提交、暂存到安全位置或撤销现有改动",
            [proof],
        )
    return [proof] + reject_replace_and_grafts(repo)


def validate_base(repo: Path, base_branch: str, base_sha: str, require_exact_head: bool) -> List[Dict[str, str]]:
    branch_check = run_git(repo, "check-ref-format", "--branch", base_branch)
    branch_head = direct_ref_oid(repo, "refs/heads/{}".format(base_branch))
    commit = run_git(repo, "rev-parse", "--verify", "{}^{{commit}}".format(base_sha))
    proofs = [
        evidence("命令输出", "git check-ref-format --branch <base>", command_reference(branch_check), "验证 Base Branch 规范格式"),
        evidence("命令输出", "git for-each-ref + symbolic-ref refs/heads/<base>", "direct_oid={}".format(branch_head), "读取 direct Base Branch Commit"),
        evidence("命令输出", "git rev-parse --verify <base-sha>^{commit}", command_reference(commit), "验证完整 Base SHA 是 Commit"),
    ]
    if branch_check.returncode or branch_check.stdout.strip() != base_branch:
        raise ContractError("BLOCKED", "base_branch", "Base Branch 不是规范 Branch 名", "提供 git check-ref-format 可接受的 Branch", proofs)
    if commit.returncode or commit.stdout.strip().lower() != base_sha:
        raise ContractError("BLOCKED", "base", "无法验证 Base Branch 或完整 Base SHA", "同步并提供现存 Base Branch/Commit", proofs)
    if require_exact_head and branch_head != base_sha:
        raise ContractError("BLOCKED", "base", "创建前 Base Branch 未精确指向指定 Base SHA", "刷新 Base SHA 后重新创建", proofs)
    return proofs


def binding_ref(repo: Path, work_item: str, issue: str, branch: str, base_branch: str, target_kind: str, target_id: str) -> str:
    ref = "refs/dsh/issue-bases/{}/{}/{}/{}/{}/{}".format(work_item, issue, branch, target_kind, target_id, base_branch)
    check = run_git(repo, "check-ref-format", ref)
    if check.returncode:
        raise ContractError("BLOCKED", "binding_ref", "身份/Base/Target 绑定无法形成规范 Git Ref", "使用规范完整 Work Item、Issue、Branch 与 Target ID")
    return ref


def legacy_binding_ref(repo: Path, branch: str, base_branch: str, target_kind: str, target_id: str) -> str:
    ref = "refs/dsh/issue-bases/{}/{}/{}/{}".format(branch, target_kind, target_id, base_branch)
    if run_git(repo, "check-ref-format", ref).returncode:
        raise ContractError("BLOCKED", "binding_ref", "旧 topic-only 绑定不是规范 Git Ref", "核对旧绑定后按迁移流程清理")
    return ref


def validate_binding(repo: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str, head: str, allow_legacy_cleanup: bool = False) -> Tuple[List[Dict[str, str]], str]:
    ref = binding_ref(repo, work_item, issue, branch, base_branch, target_kind, target_id)
    bound = direct_ref_oid(repo, ref, missing_ok=True)
    ancestor = run_git(repo, "merge-base", "--is-ancestor", base_sha, head)
    proofs = [
        evidence("命令输出", "git for-each-ref + symbolic-ref <identity-binding-ref>", "direct_oid={}".format(bound or "ABSENT"), "读取完整 Work Item/Issue direct 身份绑定 Ref"),
        evidence("命令输出", "git merge-base --is-ancestor <base-sha> <head>", command_reference(ancestor), "验证绑定 Base SHA 是 Issue HEAD 祖先"),
    ]
    if bound is not None and bound != base_sha:
        raise ContractError("BLOCKED", branch, "完整身份绑定存在但 Base SHA 不匹配", "停止 cleanup/复用并核对原始 identity-bound Evidence", proofs)
    if bound is None:
        legacy_ref = legacy_binding_ref(repo, branch, base_branch, target_kind, target_id)
        legacy = direct_ref_oid(repo, legacy_ref, missing_ok=True)
        proofs.append(evidence("命令输出", "git for-each-ref + symbolic-ref <legacy-topic-binding-ref>", "direct_oid={}".format(legacy or "ABSENT"), "探测待退休的旧 topic-only direct 绑定"))
        if legacy == base_sha and ancestor.returncode == 0:
            if allow_legacy_cleanup:
                return proofs, "LEGACY_TOPIC_ONLY"
            raise ContractError("BLOCKED", branch, "现有 Branch 只有旧 topic-only 绑定，无法证明完整 Work Item/Issue 身份", "先对精确 clean registered Worktree 执行 cleanup 退休旧绑定，再用 create 重建身份绑定", proofs)
        raise ContractError("BLOCKED", branch, "Branch 的完整身份/Base/Target 绑定 Ref 缺失或不匹配", "使用原始精确参数，或安全清理旧 Worktree 后重新创建", proofs)
    if ancestor.returncode != 0:
        raise ContractError("BLOCKED", branch, "绑定的 Base SHA 不是当前 HEAD 祖先", "从精确 Base SHA 重新建立 Issue Branch", proofs)
    return proofs, "IDENTITY_BOUND"


def create_branch_binding(repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str) -> List[Dict[str, str]]:
    ref = binding_ref(repo, work_item, issue, branch, base_branch, target_kind, target_id)
    transaction = "start\noption no-deref\nverify refs/heads/{base} {sha}\ncreate refs/heads/{branch} {sha}\ncreate {binding} {sha}\nprepare\ncommit\n".format(base=base_branch, branch=branch, binding=ref, sha=base_sha)
    proc = run_git(repo, "update-ref", "--stdin", input_text=transaction, reconcile_timeout=True)
    proof = evidence("命令输出", "git update-ref --stdin <atomic branch+binding create>", command_reference(proc), "原子创建 Issue Branch 与 Base/Target 绑定 Ref")
    if proc.returncode:
        details, observed_proofs = observe_creation_state(repo, target, branch, ref)
        raise ContractError("FAIL", branch, "Branch/Binding 创建命令失败或超时；已回读实际状态", "依据 observed 状态恢复；禁止盲目重试", [proof] + observed_proofs, changed_targets=observed_creation_changes(details, include_refs=True), details=details)
    return [proof]


def retirement_refs(work_item: str, issue: str, branch: str, base_branch: str, target_kind: str, target_id: str) -> Tuple[str, str]:
    return (
        "refs/dsh/retired-topic-bindings/heads/{}/{}/{}/{}/{}/{}".format(work_item, issue, branch, target_kind, target_id, base_branch),
        "refs/dsh/retired-topic-bindings/bases/{}/{}/{}/{}/{}/{}".format(work_item, issue, branch, target_kind, target_id, base_branch),
    )


def legacy_retirement_refs(branch: str, base_branch: str, target_kind: str, target_id: str) -> Tuple[str, str]:
    return (
        "refs/dsh/retired-topic-bindings/heads/{}/{}/{}/{}".format(branch, target_kind, target_id, base_branch),
        "refs/dsh/retired-topic-bindings/bases/{}/{}/{}/{}".format(branch, target_kind, target_id, base_branch),
    )


def observe_retirement_state(repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, target_kind: str, target_id: str) -> Tuple[Dict[str, object], List[Dict[str, str]]]:
    legacy = legacy_binding_ref(repo, branch, base_branch, target_kind, target_id)
    identity = binding_ref(repo, work_item, issue, branch, base_branch, target_kind, target_id)
    retired_head, retired_base = retirement_refs(work_item, issue, branch, base_branch, target_kind, target_id)
    legacy_retired_head, legacy_retired_base = legacy_retirement_refs(branch, base_branch, target_kind, target_id)
    refs = {
        "branch_sha": "refs/heads/{}".format(branch),
        "identity_sha": identity,
        "legacy_sha": legacy,
        "retired_head_sha": retired_head,
        "retired_base_sha": retired_base,
        "legacy_retired_head_sha": legacy_retired_head,
        "legacy_retired_base_sha": legacy_retired_base,
    }
    state = {name: direct_ref_oid(repo, reference, missing_ok=True) for name, reference in refs.items()}
    records, registration_proof = read_worktree_records(repo)
    record = find_target_record(records, target)
    marker_scan = run_git(repo, "for-each-ref", "--format=%(refname)%00%(symref)", "refs/dsh/retired-topic-bindings")
    if marker_scan.returncode:
        raise ContractError("FAIL", branch, "无法枚举 retired markers", "修复 Git refs 后重试")
    suffix = "/{}/{}/{}/{}".format(branch, target_kind, target_id, base_branch)
    marker_refs = []
    for row in marker_scan.stdout.splitlines():
        fields = row.split("\0")
        if len(fields) != 2:
            raise ContractError("BLOCKED", branch, "无法解析 retired markers", "修复 Git ref database 后重试")
        reference, symref = fields
        if reference.endswith(suffix):
            if symref:
                raise ContractError("BLOCKED", reference, "retired marker 必须是 direct ref", "修复 marker 后仅由 migrate-retired-binding 消费")
            marker_refs.append(reference)
    marker_refs.sort()
    state.update({"worktree_registered": record is not None, "registered_branch": record.get("branch") if record else None, "registered_head": record.get("HEAD", "").lower() if record else None, "target_exists": target.exists(), "worktree": str(target), "identity_ref": identity, "retired_head_ref": retired_head, "retired_base_ref": retired_base, "legacy_retired_head_ref": legacy_retired_head, "legacy_retired_base_ref": legacy_retired_base, "retired_marker_refs": marker_refs, "legacy_ref": legacy})
    proofs = [evidence("命令输出", "git for-each-ref + symbolic-ref {}".format(reference), "direct_oid={}".format(state[name] or "ABSENT"), "直接回读协议 Ref 状态") for name, reference in refs.items()]
    proofs.extend([evidence("命令输出", "git for-each-ref refs/dsh/retired-topic-bindings", command_reference(marker_scan), "枚举同 Branch/Target/Base 的全部 direct retired markers"), registration_proof, evidence("文件", str(target), "exists={}".format(state["target_exists"]), "回读 retirement 后目标路径")])
    return state, proofs


def retirement_changes(state: Dict[str, object], head: str, base_sha: str) -> List[str]:
    changed = []
    if state["retired_head_sha"] == head:
        changed.append("{}@{}".format(state["retired_head_ref"], head))
    if state["retired_base_sha"] == base_sha:
        changed.append("{}@{}".format(state["retired_base_ref"], base_sha))
    if state["branch_sha"] is None:
        changed.append("deleted:refs/heads/{}".format(str(state.get("branch", ""))))
    if state["legacy_sha"] is None:
        changed.append("deleted:{}".format(state["legacy_ref"]))
    return changed


def retire_legacy_binding(repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str, head: str) -> Tuple[List[Dict[str, str]], List[str], Dict[str, object]]:
    state, proofs = observe_retirement_state(repo, target, work_item, issue, branch, base_branch, target_kind, target_id)
    state["branch"] = branch
    active = state["branch_sha"] == head and state["identity_sha"] is None and state["legacy_sha"] == base_sha and not state["retired_marker_refs"]
    if not active:
        raise ContractError("BLOCKED", branch, "旧 binding 状态不精确，拒绝猜测、覆盖或重复退休", "核对 identity/legacy/retired refs 后重试", proofs, details=state)
    proofs.extend(validate_retired_target(repo, target, branch, head, state))
    retired_head, retired_base = retirement_refs(work_item, issue, branch, base_branch, target_kind, target_id)
    transaction = "start\noption no-deref\nverify refs/heads/{branch} {head}\ncreate {retired_head} {head}\ncreate {retired_base} {base}\ndelete {legacy} {base}\nprepare\ncommit\n".format(branch=branch, head=head, legacy=state["legacy_ref"], base=base_sha, retired_head=retired_head, retired_base=retired_base)
    proc = run_git(repo, "update-ref", "--stdin", input_text=transaction, reconcile_timeout=True)
    command_proof = evidence("命令输出", "git update-ref --stdin <atomic identity-bound retirement prepare>", command_reference(proc), "在精确 clean registered Worktree 上归档完整身份并退休 legacy binding")
    observed, observed_proofs = observe_retirement_state(repo, target, work_item, issue, branch, base_branch, target_kind, target_id)
    observed["branch"] = branch
    proofs.extend([command_proof] + observed_proofs)
    prepared = observed["branch_sha"] == head and observed["identity_sha"] is None and observed["legacy_sha"] is None and observed["retired_head_sha"] == head and observed["retired_base_sha"] == base_sha and set(observed["retired_marker_refs"]) == {retired_head, retired_base}
    changed = retirement_changes(observed, head, base_sha)
    if proc.returncode or not prepared:
        raise ContractError("FAIL", branch, "identity-bound retirement prepare 失败、超时或后置状态不完整；已回读全部副作用", "核对 observed 状态；prepared 时执行 migrate-retired-binding", proofs, changed_targets=changed, details=observed)
    return proofs, changed, observed


def read_worktree_records(repo: Path) -> Tuple[List[Dict[str, str]], Dict[str, str]]:
    proc = run_git(repo, "worktree", "list", "--porcelain")
    proof = evidence(
        "命令输出",
        "git -C {} worktree list --porcelain".format(repo),
        command_reference(proc),
        "Git Worktree 登记清单检查",
    )
    if proc.returncode:
        raise ContractError(
            "FAIL",
            str(repo),
            "无法读取 Git Worktree 清单",
            "修复 Git 元数据后重试",
            [proof],
        )
    records = []
    current: Dict[str, str] = {}
    for line in proc.stdout.splitlines() + [""]:
        if not line:
            if current:
                records.append(current)
                current = {}
            continue
        key, _, value = line.partition(" ")
        current[key] = value
    return records, proof


def find_target_record(records: List[Dict[str, str]], target: Path) -> Optional[Dict[str, str]]:
    for record in records:
        if "worktree" in record and Path(record["worktree"]).resolve() == target.resolve(strict=False):
            return record
    return None


def observe_creation_state(repo: Path, target: Path, branch: str, binding: str) -> Tuple[Dict[str, object], List[Dict[str, str]]]:
    expected_ref = "refs/heads/{}".format(branch)
    branch_head = direct_ref_oid(repo, expected_ref, missing_ok=True)
    bound = direct_ref_oid(repo, binding, missing_ok=True)
    records, registration_proof = read_worktree_records(repo)
    record = find_target_record(records, target)
    details = {
        "branch": branch,
        "observed_branch_sha": branch_head,
        "binding_ref": binding,
        "observed_binding_sha": bound,
        "worktree_registered": record is not None,
        "registered_branch": record.get("branch") if record else None,
        "target_exists": target.exists(),
        "worktree": str(target),
    }
    proofs = [
        evidence("命令输出", "git for-each-ref + symbolic-ref <issue-ref>", "direct_oid={}".format(branch_head or "ABSENT"), "失败后直接回读 Issue Branch"),
        evidence("命令输出", "git for-each-ref + symbolic-ref <binding-ref>", "direct_oid={}".format(bound or "ABSENT"), "失败后直接回读 Binding Ref"),
        registration_proof,
        evidence("文件", str(target), "exists={}".format(details["target_exists"]), "失败后回读目标路径"),
    ]
    return details, proofs


def observed_creation_changes(details: Dict[str, object], include_refs: bool) -> List[str]:
    changed: List[str] = []
    if include_refs and details["observed_branch_sha"]:
        changed.append("refs/heads/{}@{}".format(details["branch"], details["observed_branch_sha"]))
    if include_refs and details["observed_binding_sha"]:
        changed.append("{}@{}".format(details["binding_ref"], details["observed_binding_sha"]))
    if details["worktree_registered"]:
        changed.append("worktree-registration:{}".format(details["worktree"]))
    if details["target_exists"]:
        changed.append(str(details["worktree"]))
    return changed


def inspect_target(
    repo: Path,
    target: Path,
    work_item: str,
    issue: str,
    branch: str,
    base_branch: str,
    base_sha: str,
    target_kind: str,
    target_id: str,
    allow_legacy_cleanup: bool = False,
) -> Tuple[Dict[str, object], List[Dict[str, str]]]:
    if not target.is_dir():
        raise ContractError("BLOCKED", str(target), "目标 Worktree 不存在", "先执行 create")
    reject_symlink(target, "worktree_path")
    top = run_git(target, "rev-parse", "--show-toplevel")
    common = run_git(target, "rev-parse", "--git-common-dir")
    current_branch = run_git(target, "symbolic-ref", "--quiet", "--short", "HEAD")
    records, registration_proof = read_worktree_records(repo)
    association_proofs = [
        evidence(
            "命令输出",
            "git -C {} rev-parse --show-toplevel".format(target),
            command_reference(top),
            "Worktree 顶层路径关联检查",
        ),
        evidence(
            "命令输出",
            "git -C {} rev-parse --git-common-dir".format(target),
            command_reference(common),
            "Worktree 与独立 Repo 的 common-dir 关联检查",
        ),
        evidence(
            "命令输出",
            "git -C {} symbolic-ref --quiet --short HEAD".format(target),
            command_reference(current_branch),
            "Worktree Branch 映射检查",
        ),
        registration_proof,
    ]
    if top.returncode or Path(top.stdout.strip()).resolve() != target.resolve():
        raise ContractError(
            "BLOCKED",
            str(target),
            "目标不是固定路径对应的 Git Worktree",
            "移除路径碰撞后重新 create",
            association_proofs,
        )
    if common.returncode or git_path(target, common.stdout) != (repo / ".git").resolve():
        raise ContractError(
            "BLOCKED",
            str(target),
            "目标 Worktree 不属于指定 Repo",
            "使用匹配的 service 重新执行",
            association_proofs,
        )
    if current_branch.returncode or current_branch.stdout.strip() != branch:
        raise ContractError(
            "BLOCKED",
            str(target),
            "Worktree Branch 与确定性映射不一致",
            "恢复 Branch {} 或在正确参数下重新创建".format(branch),
            association_proofs,
        )
    head = direct_ref_oid(target, "refs/heads/{}".format(branch))
    record = find_target_record(records, target)
    if record is None or record.get("branch") != "refs/heads/{}".format(branch):
        raise ContractError(
            "BLOCKED",
            str(target),
            "Git Worktree 注册记录不一致",
            "修复 Git worktree 元数据后重试",
            association_proofs,
        )
    binding_proofs, binding_mode = validate_binding(
        repo, work_item, issue, branch, base_branch, base_sha, target_kind, target_id,
        head, allow_legacy_cleanup=allow_legacy_cleanup
    )
    status = run_git(target, "status", "--porcelain", "--untracked-files=all")
    if status.returncode:
        raise ContractError("FAIL", str(target), "无法读取 Worktree 状态", "修复 Worktree 后重试")
    dirty = bool(status.stdout.strip())
    proofs = association_proofs + binding_proofs + [
        evidence(
            "命令输出",
            "git for-each-ref + symbolic-ref refs/heads/<deterministic>",
            "direct_oid={}".format(head),
            "Worktree direct Branch HEAD 已读取并验证",
        ),
        evidence(
            "命令输出",
            "git -C {} status --porcelain --untracked-files=all".format(target),
            command_reference(status),
            "Worktree 已验证，状态为 {}".format("dirty" if dirty else "clean"),
        ),
    ]
    return {
        "repo": str(repo),
        "worktree": str(target),
        "branch": branch,
        "head": head,
        "base_branch": base_branch,
        "base_sha": base_sha,
        "target_kind": target_kind,
        "target_id": target_id,
        "work_item": work_item,
        "issue": issue,
        "binding_mode": binding_mode,
        "clean": not dirty,
    }, proofs


def validate_retired_target(repo: Path, target: Path, branch: str, retired_head: str, state: Dict[str, object]) -> List[Dict[str, str]]:
    if not target.is_dir() or not state["worktree_registered"] or state["registered_branch"] != "refs/heads/{}".format(branch) or state["registered_head"] != retired_head:
        raise ContractError("BLOCKED", str(target), "retired marker 不能精确绑定当前 Worktree 注册记录", "核对精确 target、registered branch/HEAD 与 retired refs")
    top = run_git(target, "rev-parse", "--show-toplevel")
    common = run_git(target, "rev-parse", "--git-common-dir")
    staged = run_git(target, "diff", "--cached", "--quiet", retired_head, "--")
    unstaged = run_git(target, "diff", "--quiet", retired_head, "--")
    untracked = run_git(target, "ls-files", "--others", "--exclude-standard", "-z")
    proofs = [
        evidence("命令输出", "git rev-parse --show-toplevel", command_reference(top), "验证 retired Worktree 顶层"),
        evidence("命令输出", "git rev-parse --git-common-dir", command_reference(common), "验证 retired Worktree common-dir"),
        evidence("命令输出", "git diff --cached --quiet <retired-head> --", command_reference(staged), "验证 retired Worktree staged 状态"),
        evidence("命令输出", "git diff --quiet <retired-head> --", command_reference(unstaged), "验证 retired Worktree unstaged 状态"),
        evidence("命令输出", "git ls-files --others --exclude-standard -z", "exit={}; paths={}".format(untracked.returncode, len([item for item in untracked.stdout.split("\0") if item])), "验证 retired Worktree untracked 状态"),
    ]
    if top.returncode or Path(top.stdout.strip()).resolve() != target.resolve() or common.returncode or git_path(target, common.stdout) != (repo / ".git").resolve():
        raise ContractError("BLOCKED", str(target), "retired Worktree 不属于精确 Repo/路径", "修复关联后重试", proofs)
    if staged.returncode or unstaged.returncode or untracked.returncode or untracked.stdout:
        raise ContractError("BLOCKED", str(target), "retired Worktree 在上次 retirement 后不再 clean", "恢复到 retired HEAD 且清理未跟踪文件后重试", proofs)
    return proofs


def create(
    repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str
) -> Dict[str, object]:
    proofs = validate_repo(repo)
    proofs.extend(reject_foreign_identity_refs(repo, work_item, issue, branch, base_branch, target_kind, target_id))
    proofs.extend(validate_base(repo, base_branch, base_sha, require_exact_head=False))
    retirement_state, retirement_proofs = observe_retirement_state(repo, target, work_item, issue, branch, base_branch, target_kind, target_id)
    proofs.extend(retirement_proofs)
    if retirement_state["retired_marker_refs"]:
        raise ContractError("BLOCKED", branch, "retired marker 存在，禁止 create/reuse 或静默采用 identity binding", "由 Human/Coordinator 对精确 clean registered Worktree 执行 migrate-retired-binding", proofs, details=retirement_state)
    if target.exists():
        try:
            details, target_proofs = inspect_target(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id)
        except ContractError as exc:
            exc.proofs = proofs + exc.proofs
            raise
        return result("PASS", "Issue Worktree 已存在且 Base/Target 绑定一致", proofs=proofs + target_proofs, next_action="在该 Worktree 中按已批准 Plan 开发并测试", details=details)

    expected_ref = "refs/heads/{}".format(branch)
    records, registration_proof = read_worktree_records(repo)
    proofs.append(registration_proof)
    for record in records:
        if record.get("branch") == expected_ref:
            raise ContractError("BLOCKED", branch, "目标 Branch 已被其他 Worktree 使用：{}".format(record.get("worktree", "unknown")), "检查并安全清理冲突 Worktree 后重试", proofs)

    branch_head = direct_ref_oid(repo, expected_ref, missing_ok=True)
    branch_exists = branch_head is not None
    if branch_exists:
        head = branch_head
        identity_ref = binding_ref(repo, work_item, issue, branch, base_branch, target_kind, target_id)
        if direct_ref_oid(repo, identity_ref, missing_ok=True) is None:
            raise ContractError(
                "BLOCKED",
                branch,
                "现有 Branch 缺少当前 Work Item/Issue 的精确 identity binding；identityless topic Branch 不可静默采用",
                "为新 Issue 选择新 topic，或由 Human/Coordinator 执行显式 migrate-retired-binding",
                proofs,
                details=retirement_state,
            )
        binding_proofs, _ = validate_binding(repo, work_item, issue, branch, base_branch, base_sha, target_kind, target_id, head)
        proofs.extend(binding_proofs)
    else:
        proofs.extend(validate_base(repo, base_branch, base_sha, require_exact_head=True))
        proofs.extend(create_branch_binding(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id))

    item_dir = target.parent
    item_dir.mkdir(exist_ok=True)
    command = ("worktree", "add", str(target), branch)
    proc = run_git(repo, *command, reconcile_timeout=True)
    proofs.append(evidence("命令输出", "git -C {} {}".format(repo, " ".join(command)), command_reference(proc), "从已绑定的精确 Base SHA 创建 Git Worktree"))
    if proc.returncode:
        ref = binding_ref(repo, work_item, issue, branch, base_branch, target_kind, target_id)
        details, observed_proofs = observe_creation_state(repo, target, branch, ref)
        details["base_sha"] = base_sha
        proofs.extend(observed_proofs)
        changed = observed_creation_changes(details, include_refs=not branch_exists)
        if not details["target_exists"] and not details["worktree_registered"]:
            try:
                item_dir.rmdir()
            except OSError:
                pass
        raise ContractError("FAIL", str(target), "Git Worktree 创建命令失败或超时；已回读实际状态", "依据 observed 状态恢复；禁止盲目重试", proofs, changed_targets=changed, details=details)
    changed = [str(target)] + ([] if branch_exists else [expected_ref, binding_ref(repo, work_item, issue, branch, base_branch, target_kind, target_id)])
    try:
        details, target_proofs = inspect_target(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id)
    except ContractError as exc:
        exc.proofs = proofs + exc.proofs
        exc.changed_targets = changed
        exc.details = {"branch": branch, "base_sha": base_sha, "worktree": str(target)}
        raise
    return result("PASS", "已从精确 Base SHA 创建并验证 Issue Worktree", changed_targets=changed, proofs=proofs + target_proofs, next_action="在该 Worktree 中按已批准 Plan 开发并测试", details=details)


def inspect(
    repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str
) -> Dict[str, object]:
    proofs = validate_repo(repo)
    proofs.extend(reject_foreign_identity_refs(repo, work_item, issue, branch, base_branch, target_kind, target_id))
    proofs.extend(validate_base(repo, base_branch, base_sha, require_exact_head=False))
    try:
        details, target_proofs = inspect_target(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id)
    except ContractError as exc:
        exc.proofs = proofs + exc.proofs
        raise
    return result(
        "PASS",
        "Issue Worktree 映射与状态已验证：{}".format(json.dumps(details, ensure_ascii=False, sort_keys=True)),
        proofs=proofs + target_proofs,
        next_action=None if details["clean"] else "先处理 Worktree 中未提交的改动",
        details=details,
    )


def migrate_retired_binding(
    repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str
) -> Dict[str, object]:
    proofs = validate_repo(repo)
    proofs.extend(reject_foreign_identity_refs(repo, work_item, issue, branch, base_branch, target_kind, target_id, allow_retired=True))
    proofs.extend(validate_base(repo, base_branch, base_sha, require_exact_head=False))
    state, state_proofs = observe_retirement_state(repo, target, work_item, issue, branch, base_branch, target_kind, target_id)
    state["branch"] = branch
    proofs.extend(state_proofs)
    if not state["retired_marker_refs"] and state["identity_sha"] == base_sha and state["legacy_sha"] is None:
        details, target_proofs = inspect_target(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id)
        return result("PASS", "retired binding 已显式迁移，幂等确认", proofs=proofs + target_proofs, details=details)
    markers = set(state["retired_marker_refs"])
    expected_markers = {str(state["retired_head_ref"]), str(state["retired_base_ref"])}
    legacy_markers = {str(state["legacy_retired_head_ref"]), str(state["legacy_retired_base_ref"])}
    complete = markers == expected_markers and state["retired_head_sha"] is not None and state["retired_base_sha"] == base_sha and state["branch_sha"] == state["retired_head_sha"] and state["identity_sha"] is None and state["legacy_sha"] is None
    archived_sha = state["legacy_retired_head_sha"]
    adopted_mixed = markers == legacy_markers and archived_sha is not None and state["legacy_retired_base_sha"] == archived_sha and state["branch_sha"] == base_sha and state["identity_sha"] == base_sha and state["legacy_sha"] is None
    if not complete and not adopted_mixed:
        raise ContractError("BLOCKED", branch, "retired/identity/legacy 状态不是唯一完整的可迁移状态", "恢复精确 retired refs、Branch 与 clean registered Worktree；禁止猜测归属", proofs, details=state)
    current_head = str(state["branch_sha"])
    proofs.extend(validate_retired_target(repo, target, branch, current_head, state))
    if adopted_mixed:
        archived_head = str(archived_sha)
        ancestor = run_git(repo, "merge-base", "--is-ancestor", archived_head, current_head)
        proofs.append(evidence("命令输出", "git merge-base --is-ancestor <legacy-retired-sha> <current-head>", command_reference(ancestor), "验证 identityless retired pair 的旧 SHA 属于当前 Branch 历史"))
        if ancestor.returncode:
            raise ContractError("BLOCKED", branch, "identityless retired SHA 不是当前精确 HEAD 的祖先", "人工 reconciliation；禁止迁移 mixed state", proofs, details=state)
        transaction = "start\noption no-deref\nverify refs/heads/{branch} {head}\nverify {identity} {base}\nverify {legacy} {zero}\nverify {identity_retired_head} {zero}\nverify {identity_retired_base} {zero}\ndelete {retired_head_ref} {archived}\ndelete {retired_base_ref} {archived}\nprepare\ncommit\n".format(branch=branch, head=current_head, identity=state["identity_ref"], base=base_sha, legacy=state["legacy_ref"], identity_retired_head=state["retired_head_ref"], identity_retired_base=state["retired_base_ref"], zero="0" * len(current_head), retired_head_ref=state["legacy_retired_head_ref"], archived=archived_head, retired_base_ref=state["legacy_retired_base_ref"])
        removed_head_ref, removed_base_ref = str(state["legacy_retired_head_ref"]), str(state["legacy_retired_base_ref"])
    else:
        archived_head = str(state["retired_head_sha"])
        transaction = "start\noption no-deref\nverify refs/heads/{branch} {head}\ncreate {identity} {base}\ndelete {retired_head_ref} {head}\ndelete {retired_base_ref} {base}\nprepare\ncommit\n".format(branch=branch, head=archived_head, retired_head_ref=state["retired_head_ref"], retired_base_ref=state["retired_base_ref"], base=base_sha, identity=state["identity_ref"])
        removed_head_ref, removed_base_ref = str(state["retired_head_ref"]), str(state["retired_base_ref"])
    proc = run_git(repo, "update-ref", "--stdin", input_text=transaction, reconcile_timeout=True)
    proofs.append(evidence("命令输出", "git update-ref --stdin <atomic migrate-retired-binding>", command_reference(proc), "原子替换完整身份 retired markers 为 identity binding"))
    observed, observed_proofs = observe_retirement_state(repo, target, work_item, issue, branch, base_branch, target_kind, target_id)
    proofs.extend(observed_proofs)
    migrated = observed["branch_sha"] == current_head and observed["identity_sha"] == base_sha and observed["legacy_sha"] is None and not observed["retired_marker_refs"]
    changed = []
    if observed["identity_sha"] == base_sha:
        changed.append("{}@{}".format(observed["identity_ref"], base_sha))
    if removed_head_ref not in observed["retired_marker_refs"]:
        changed.append("deleted:{}".format(removed_head_ref))
    if removed_base_ref not in observed["retired_marker_refs"]:
        changed.append("deleted:{}".format(removed_base_ref))
    if proc.returncode or not migrated:
        raise ContractError("FAIL", branch, "migrate-retired-binding 失败、超时或后置状态不完整；已回读副作用", "依据 observed refs 恢复唯一状态，禁止 create/reuse", proofs, changed_targets=changed, details=observed)
    details, target_proofs = inspect_target(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id)
    return result("PASS", "已显式把完整身份 retirement 迁移为 identity binding", changed_targets=changed, proofs=proofs + target_proofs, next_action="确认后再次执行 cleanup，或继续使用该 Worktree", details=details)


def cleanup(
    repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str
) -> Dict[str, object]:
    proofs = validate_repo(repo)
    proofs.extend(reject_foreign_identity_refs(repo, work_item, issue, branch, base_branch, target_kind, target_id))
    proofs.extend(validate_base(repo, base_branch, base_sha, require_exact_head=False))
    state, state_proofs = observe_retirement_state(repo, target, work_item, issue, branch, base_branch, target_kind, target_id)
    state["branch"] = branch
    proofs.extend(state_proofs)
    if state["retired_marker_refs"]:
        raise ContractError("BLOCKED", branch, "retired marker 阻塞 cleanup；不得静默采用或继续移除", "由 Human/Coordinator 对精确 clean registered Worktree 执行 migrate-retired-binding", proofs, details=state)

    if not target.exists():
        if state["worktree_registered"]:
            raise ContractError("BLOCKED", str(target), "Worktree 路径缺失但精确 Git 注册记录仍存在", "人工恢复路径或核对精确非强制清理", proofs, details=state)
        records, _ = read_worktree_records(repo)
        conflicting = next((item for item in records if item.get("branch") == "refs/heads/{}".format(branch)), None)
        if conflicting is not None:
            raise ContractError("BLOCKED", branch, "目标路径缺失，但 Branch 已登记在其他 Worktree：{}".format(conflicting.get("worktree", "unknown")), "核对并安全清理冲突 Worktree", proofs, details=state)
        if state["branch_sha"] and state["identity_sha"] == base_sha and state["legacy_sha"] is None:
            binding_proofs, _ = validate_binding(repo, work_item, issue, branch, base_branch, base_sha, target_kind, target_id, str(state["branch_sha"]))
            proofs.extend(binding_proofs)
            proofs.append(evidence("文件", str(target), "absent", "identity-bound target 已不存在且 Branch 保留"))
            return result("PASS", "Issue Worktree 已不存在且 identity-bound Branch 一致", proofs=proofs, details=state)
        raise ContractError("BLOCKED", branch, "缺少 target 时只有先前精确 identity-bound Evidence 才能收敛 cleanup", "恢复原 clean registered Worktree；legacy 状态不得由缺失路径发起或认领", proofs, details=state)

    try:
        details, target_proofs = inspect_target(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id, allow_legacy_cleanup=True)
    except ContractError as exc:
        exc.proofs = proofs + exc.proofs
        raise
    proofs.extend(target_proofs)
    if not details["clean"]:
        raise ContractError("BLOCKED", str(target), "拒绝清理 dirty Worktree", "先提交或以可恢复方式保存改动，再重试 cleanup", proofs)
    binding_mode = str(details["binding_mode"])
    archived_head = str(details["head"]).lower()
    if binding_mode == "LEGACY_TOPIC_ONLY":
        retirement_proofs, changed, retirement_state = retire_legacy_binding(repo, target, work_item, issue, branch, base_branch, base_sha, target_kind, target_id, archived_head)
        proofs.extend(retirement_proofs)
        raise ContractError("BLOCKED", branch, "旧 binding 已绑定完整身份并进入 retired migration 状态；尚未授权清理", "由 Human/Coordinator 显式执行 migrate-retired-binding，再重试 cleanup", proofs, changed_targets=changed, details=retirement_state)

    changed: List[str] = []
    proc = run_git(repo, "worktree", "remove", str(target), reconcile_timeout=True)
    proofs.append(evidence("命令输出", "git -C {} worktree remove {}".format(repo, target), command_reference(proc), "非强制移除精确 identity-bound clean Worktree"))
    post_records, post_registration_proof = read_worktree_records(repo)
    proofs.append(post_registration_proof)
    target_exists = target.exists()
    registered = find_target_record(post_records, target) is not None
    observed_head = direct_ref_oid(repo, "refs/heads/{}".format(branch), missing_ok=True)
    proofs.append(evidence("命令输出", "git for-each-ref + symbolic-ref refs/heads/<issue>", "direct_oid={}".format(observed_head or "ABSENT"), "cleanup 后直接验证 Branch HEAD 精确等于归档 HEAD"))
    if not target_exists:
        changed.append("deleted:{}".format(target))
    if not registered:
        changed.append("deleted:worktree-registration:{}".format(target))
    post_details = {"repo": str(repo), "worktree": str(target), "branch": branch, "archived_head": archived_head, "observed_branch_head": observed_head, "removed": not target_exists and not registered, "binding_mode": binding_mode, "target_exists": target_exists, "worktree_registered": registered}
    if observed_head != archived_head:
        raise ContractError("FAIL", branch, "cleanup 后 Branch HEAD 不再等于已归档 HEAD", "停止重试并人工 reconciliation；Branch 不得删除", proofs, changed_targets=changed, details=post_details)
    if proc.returncode or target_exists or registered:
        raise ContractError("FAIL", str(target), "Git Worktree remove 失败、超时或后置状态不完整；已回读副作用", "仅在 identity binding 与精确 Branch HEAD 保留时按同参数重试", proofs, changed_targets=changed, details=post_details)
    proofs.append(evidence("文件", str(target), "path=absent; worktree-registration=absent", "目标路径和精确 Git Worktree 登记均不存在"))
    return result("PASS", "已安全移除 clean identity-bound Issue Worktree 并保留精确 Branch HEAD", changed_targets=changed, proofs=proofs, details=post_details)


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = JsonParser(add_help=False, allow_abbrev=False)
    parser.add_argument("action", choices=("create", "inspect", "cleanup", "migrate-retired-binding"))
    parser.add_argument("--workspace-root", required=True)
    parser.add_argument("--work-item", required=True)
    parser.add_argument("--issue", required=True)
    parser.add_argument("--target-kind", choices=("workspace", "service"), required=True)
    parser.add_argument("--service")
    parser.add_argument("--base-branch", required=True)
    parser.add_argument("--base-sha", required=True)
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    proofs: List[Dict[str, str]] = []
    try:
        args = parse_args(argv if argv is not None else sys.argv[1:])
        _, repo, target, branch, target_kind, target_id, base_branch, base_sha = resolve_inputs(args)
        action = {"create": create, "inspect": inspect, "cleanup": cleanup, "migrate-retired-binding": migrate_retired_binding}[args.action]
        output = action(repo, target, args.work_item, args.issue, branch, base_branch, base_sha, target_kind, target_id)
    except ContractError as exc:
        output = fail(exc, proofs)
    except Exception as exc:  # 保持契约输出；未知异常不伪装为成功。
        output = result(
            "FAIL",
            "未处理的本地执行错误",
            error={"location": "runtime", "cause": str(exc), "fix": "保留输出并进入 Troubleshooting"},
            next_action="保留输出并进入 Troubleshooting",
        )
    print(json.dumps(output, ensure_ascii=False, sort_keys=True))
    return 0 if output["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
