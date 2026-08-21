#!/usr/bin/env python3
"""安全执行固定 Issue Worktree 的本地 Git Commit、检查和 Push。"""

import argparse
import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote, urlsplit

from master_path_guard import GuardError, guard_tree


SLUG = r"[a-z][a-z0-9]*(?:-[a-z0-9]+)*"
DATE_REQUIREMENT_RE = re.compile(r"^REQ-([0-9]{8})-(" + SLUG + r")$")
LEGACY_WORK_ITEM_RE = re.compile(r"^(REQ|BUG|INC|DEBT|MAINT)-[0-9]{3,}$")
DATE_ISSUE_RE = re.compile(r"^ISSUE-([0-9]{8})-(" + SLUG + r")$")
LEGACY_ISSUE_RE = re.compile(r"^ISSUE-([0-9]{3,})-(" + SLUG + r")$")
SERVICE_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
REMOTE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*$")
REVIEWER_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._@+-]{0,127}$")
SHA_RE = re.compile(r"^(?:[0-9a-fA-F]{40}|[0-9a-fA-F]{64})$")
BRANCH_TYPES = {
    "REQ": "feature",
    "BUG": "feature",
    "INC": "feature",
    "DEBT": "feature",
    "MAINT": "feature",
}


class DeliveryError(Exception):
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
        raise DeliveryError("BLOCKED", "input", message, "按 SKILL.md 提供完整且有效的参数")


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


def fail(exc: DeliveryError) -> Dict[str, object]:
    return result(
        exc.status,
        exc.cause,
        changed_targets=exc.changed_targets,
        proofs=exc.proofs,
        error={"location": exc.location, "cause": exc.cause, "fix": exc.fix},
        next_action=exc.fix,
        details=exc.details,
    )


def redact(value: str) -> str:
    value = re.sub(r"([A-Za-z][A-Za-z0-9+.-]*://)[^/@\s]+@", r"\1<redacted>@", value)
    return re.sub(
        r"(?i)(token|password|passwd|secret|authorization)=([^\s&]+)",
        r"\1=<redacted>",
        value,
    )


def command_reference(proc: subprocess.CompletedProcess, hide_output: bool = False) -> str:
    if hide_output:
        return "exit={}; output=<redacted>".format(proc.returncode)
    output = redact((proc.stdout + proc.stderr).strip()).replace("\n", " | ")
    return "exit={}; output={}".format(proc.returncode, output[:1000] or "<empty>")


def canonical_remote_target(remote_target: str, cwd: Optional[Path] = None) -> str:
    if not remote_target or any(ord(character) < 32 or ord(character) == 127 for character in remote_target):
        raise DeliveryError("BLOCKED", "remote.target", "Remote Target 不是安全的单行地址", "配置无控制字符的唯一 Push Target")
    try:
        parsed = urlsplit(remote_target)
        scheme = parsed.scheme.lower()
        username, password, hostname, port_number = parsed.username, parsed.password, parsed.hostname, parsed.port
    except ValueError as exc:
        raise DeliveryError("BLOCKED", "remote.target", "Remote Target URL 结构无效", "配置可解析且不含凭据的唯一 Push Target") from exc
    base = (cwd or Path.cwd()).resolve()
    if scheme == "file":
        if parsed.query or parsed.fragment or username is not None or password is not None or port_number is not None or hostname not in (None, "", "localhost"):
            raise DeliveryError("BLOCKED", "remote.target", "file URL 含不支持的 authority、userinfo、query 或 fragment", "使用无附加成分的本地路径或 file URL")
        path = Path(unquote(parsed.path)).expanduser()
        return str((path if path.is_absolute() else base / path).resolve(strict=False))
    if re.match(r"^[A-Za-z][A-Za-z0-9+.-]*::", remote_target):
        raise DeliveryError("BLOCKED", "remote.target", "Git remote helper transport 不受支持", "仅使用本地/file、scp-like/ssh、http 或 https transport")
    first_colon = remote_target.find(":")
    first_slash = remote_target.find("/")
    if "://" not in remote_target and first_colon >= 0 and (first_slash < 0 or first_colon < first_slash):
        authority, path = remote_target.split(":", 1)
        if authority.count("@") > 1:
            raise DeliveryError("BLOCKED", "remote.target", "scp-like Target 含额外 @", "使用唯一的 [user@]host:path")
        identity, separator, host = authority.partition("@")
        if not separator:
            host, identity = identity, None
        if not host or not path or (identity is not None and not identity):
            raise DeliveryError("BLOCKED", "remote.target", "scp-like Target 的 identity、host 或 path 为空", "使用明确的 [user@]host:path")
        if host.startswith("-") or (identity is not None and identity.startswith("-")):
            raise DeliveryError("BLOCKED", "remote.target", "scp-like identity 或 host 不得以 - 开头", "使用非选项形式的 [user@]host:path")
        if any(character in "/:@" or character.isspace() for character in host) or (
            identity is not None and any(character in "/:@" or character.isspace() for character in identity)
        ):
            raise DeliveryError("BLOCKED", "remote.target", "scp-like identity 或 host 结构不明确", "使用唯一且无空白的 [user@]host:path")
        if identity is not None and "%" in identity:
            raise DeliveryError("BLOCKED", "remote.target", "scp-like percent-encoded userinfo 可能包含凭据", "SSH/scp 仅允许未转义 username 且不得包含 password")
        return "{}{}:{}".format("{}@".format(identity) if identity else "", host.lower(), path)
    if scheme:
        if scheme not in {"ssh", "http", "https"}:
            raise DeliveryError("BLOCKED", "remote.target", "Remote Target transport 不受支持：{}".format(scheme), "仅使用本地/file、scp-like/ssh、http 或 https transport")
        userinfo = parsed.netloc.rsplit("@", 1)[0] if "@" in parsed.netloc else None
        if parsed.query or parsed.fragment:
            raise DeliveryError("BLOCKED", "remote.target", "Remote URL query 或 fragment 无法证明不携带凭据", "移除 query、fragment 和 userinfo，改用独立 Credential Provider")
        if password is not None or (userinfo is not None and "%" in userinfo) or (scheme in {"http", "https"} and username is not None):
            raise DeliveryError("BLOCKED", "remote.target", "Remote userinfo 或 URL password 可能包含凭据", "HTTP(S) 移除 userinfo；SSH 仅允许未转义 username 且不得包含 password")
        if not hostname:
            raise DeliveryError("BLOCKED", "remote.target", "Remote URL 缺少 host", "配置具有明确 host 的受支持 Remote URL")
        identity = "{}@".format(username) if username else ""
        port = ":{}".format(port_number) if port_number is not None else ""
        return "{}://{}{}{}{}".format(scheme, identity, hostname.lower(), port, parsed.path)
    path = Path(remote_target).expanduser()
    return str((path if path.is_absolute() else base / path).resolve(strict=False))


def remote_target_fingerprint(remote_target: str, cwd: Optional[Path] = None) -> str:
    canonical = canonical_remote_target(remote_target, cwd)
    return "sha256:{}".format(hashlib.sha256(canonical.encode("utf-8")).hexdigest())


def remote_command_reference(proc: subprocess.CompletedProcess, remote_target: str, ref_count: int) -> str:
    return "exit={}; status={}; ref_count={}; target_fingerprint={}".format(
        proc.returncode,
        "PASS" if proc.returncode == 0 else "FAIL",
        ref_count,
        remote_target_fingerprint(remote_target),
    )


def run_git(
    cwd: Path,
    *args: str,
    input_text: Optional[str] = None,
    remote_action: bool = False,
    reconcile_timeout: bool = False,
    isolated_transport: bool = False,
) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    git_context_environment = {
        "GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
        "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_REPLACE_REF_BASE", "GIT_NAMESPACE", "GIT_EXEC_PATH",
        "GIT_TEMPLATE_DIR", "GIT_CEILING_DIRECTORIES", "GIT_DISCOVERY_ACROSS_FILESYSTEM",
        "GIT_OPTIONAL_LOCKS", "GIT_ATTR_NOSYSTEM", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS",
        "GIT_LITERAL_PATHSPECS", "GIT_ICASE_PATHSPECS",
    }
    isolated_environment = {
        "GIT_ASKPASS", "SSH_ASKPASS", "GIT_SSH", "GIT_SSH_COMMAND", "CURL_CA_BUNDLE", "SSL_CERT_FILE", "SSL_CERT_DIR",
        "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY", "http_proxy", "https_proxy", "all_proxy", "no_proxy",
    }
    for name in list(env):
        if name in git_context_environment or name.startswith("GIT_CONFIG") or (
            isolated_transport and (name in isolated_environment or name.startswith(("GIT_SSL_", "GIT_HTTP_")))
        ):
            env.pop(name, None)
    env["GIT_TERMINAL_PROMPT"] = "0"
    env["GIT_NO_REPLACE_OBJECTS"] = "1"
    temporary = None
    command = ["git", "--no-replace-objects", "-c", "core.hooksPath={}".format(os.devnull), "-C", str(cwd), *args]
    if isolated_transport:
        objects = run_git(cwd, "rev-parse", "--path-format=absolute", "--git-path", "objects")
        object_format = run_git(cwd, "rev-parse", "--show-object-format")
        source_format = object_format.stdout.strip()
        if objects.returncode or not Path(objects.stdout.strip()).is_dir():
            raise DeliveryError("FAIL", "git.transport", "无法解析当前 Repo object directory", "修复 Git object database 后重试")
        if object_format.returncode or source_format not in {"sha1", "sha256"}:
            raise DeliveryError("BLOCKED", "git.transport.object-format", "当前 Repo object format 未知或不受支持：{}".format(source_format or "UNKNOWN"), "使用 Git 支持的 sha1 或 sha256 Repo 后重试")
        temporary = tempfile.TemporaryDirectory(prefix="git-delivery-transport-")
        transport_root = Path(temporary.name)
        git_dir = transport_root / "repo.git"
        global_config = transport_root / "global.config"
        descriptor = os.open(str(global_config), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        os.close(descriptor)
        home = transport_root / "home"
        xdg = transport_root / "xdg"
        home.mkdir()
        xdg.mkdir()
        env.update({"GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_SYSTEM": os.devnull, "GIT_CONFIG_GLOBAL": str(global_config), "HOME": str(home), "XDG_CONFIG_HOME": str(xdg)})
        initialized = subprocess.run(
            ["git", "-c", "core.hooksPath={}".format(os.devnull), "init", "--template=", "--bare", "--object-format={}".format(source_format), str(git_dir)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            check=False,
            env=env,
            timeout=30,
        )
        if initialized.returncode or not (git_dir / "objects").is_dir():
            raise DeliveryError("BLOCKED", "git.transport.object-format", "无法用源 Repo object format 初始化隔离 bare Repo", "确认当前 Git 支持 --object-format={} 后重试".format(source_format))
        os.chmod(git_dir / "config", 0o600)
        env.update({"GIT_DIR": str(git_dir), "GIT_ALTERNATE_OBJECT_DIRECTORIES": objects.stdout.strip()})
        command = ["git", "--no-replace-objects", "-c", "core.hooksPath={}".format(os.devnull), *args]
    try:
        return subprocess.run(
            command,
            input=input_text,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="strict",
            check=False,
            env=env,
            timeout=30,
        )
    except subprocess.TimeoutExpired as exc:
        if reconcile_timeout:
            stdout = exc.stdout or ""
            stderr = exc.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode(errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode(errors="replace")
            completed = subprocess.CompletedProcess(
                command,
                124,
                stdout,
                "{}\ntimeout=30s; Git 命令已终止，动作可能已产生副作用".format(stderr).strip(),
            )
            completed.timed_out = True
            return completed
        raise DeliveryError(
            "BLOCKED" if remote_action else "FAIL",
            "git.{}".format(args[0] if args else "command"),
            "Git 命令在 30 秒内未完成",
            "检查 Git 状态或 Remote 连通性后重试",
            [
                evidence(
                    "命令输出",
                    "git <isolated-remote-command>" if remote_action else "git -C {} {}".format(cwd, " ".join(args)),
                    "timeout=30s",
                    "Git 命令超时，未将未知结果标记为成功",
                )
            ],
        ) from exc
    finally:
        if temporary is not None:
            temporary.cleanup()


def run_git_bytes(cwd: Path, *args: str) -> subprocess.CompletedProcess:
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
    env.update({"GIT_TERMINAL_PROMPT": "0", "GIT_NO_REPLACE_OBJECTS": "1"})
    return subprocess.run(["git", "--no-replace-objects", "-c", "core.hooksPath={}".format(os.devnull), "-C", str(cwd), *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, env=env, timeout=30)


def direct_ref_oid(cwd: Path, reference: str, object_type: str = "commit", missing_ok: bool = False) -> Optional[str]:
    symbolic = run_git(cwd, "symbolic-ref", "--quiet", reference)
    if symbolic.returncode == 0:
        raise DeliveryError("BLOCKED", reference, "协议 Ref 必须是 direct ref，不能是 symbolic ref", "修复协议 Ref 后重试")
    if symbolic.returncode != 1:
        raise DeliveryError("BLOCKED", reference, "无法验证协议 Ref 类型", "修复 Git ref database 后重试")
    listed = run_git(cwd, "for-each-ref", "--format=%(refname)%00%(objectname)%00%(symref)", "--count=2", reference)
    rows = [row.split("\0") for row in listed.stdout.splitlines() if row]
    if listed.returncode or any(len(row) != 3 for row in rows):
        raise DeliveryError("BLOCKED", reference, "无法直接读取协议 Ref", "修复 Git ref database 后重试")
    exact = [row for row in rows if row[0] == reference]
    if not exact:
        if missing_ok:
            return None
        raise DeliveryError("BLOCKED", reference, "协议 Ref 不存在", "恢复精确 direct ref 后重试")
    if len(exact) != 1 or exact[0][2] or not SHA_RE.fullmatch(exact[0][1]):
        raise DeliveryError("BLOCKED", reference, "协议 Ref 不是唯一有效 direct ref", "修复 Git ref database 后重试")
    oid = exact[0][1].lower()
    typed = run_git(cwd, "cat-file", "-t", oid)
    if typed.returncode or typed.stdout.strip() != object_type:
        raise DeliveryError("BLOCKED", reference, "协议 Ref 未直接指向 Git {}".format(object_type), "修复协议 Ref 后重试")
    return oid


def ensure_branch_fresh(target: Path, branch: str, expected_sha: str, details: Dict[str, object], proofs: List[Dict[str, str]], stage: str) -> None:
    observed = direct_ref_oid(target, "refs/heads/{}".format(branch))
    proofs.append(evidence("命令输出", "git for-each-ref + symbolic-ref refs/heads/<deterministic>", "stage={}; expected={}; observed={}".format(stage, expected_sha, observed), "直接回读确定性 Branch SHA"))
    details["observed_branch_sha"] = observed
    if observed != expected_sha:
        details["branch_drift_stage"] = stage
        raise DeliveryError("FAIL", branch, "确定性 Branch 在 Push 新鲜度检查期间漂移", "保留 captured SHA 与 observed Branch，先 reconciliation；不得声称保护恶意 direct Git mutation", proofs, details=details)


def inside(root: Path, candidate: Path) -> bool:
    try:
        return os.path.commonpath([str(root), str(candidate)]) == str(root)
    except ValueError:
        return False


def validate_identifier(value: str, pattern: re.Pattern, name: str) -> None:
    if Path(value).is_absolute() or ".." in Path(value).parts or not pattern.fullmatch(value):
        raise DeliveryError(
            "BLOCKED",
            name,
            "{} 不符合固定格式或试图覆盖路径：{}".format(name, value),
            "提供符合 SKILL.md 约束的 {}".format(name),
        )


def safe_path(root: Path, candidate: Path, location: str) -> Path:
    resolved = candidate.resolve(strict=False)
    if not inside(root, resolved):
        raise DeliveryError(
            "BLOCKED",
            location,
            "路径解析后越过 Workspace 边界：{}".format(candidate),
            "移除越界符号链接并使用固定 Workspace 布局",
        )
    return resolved


def reject_symlink(path: Path, location: str) -> None:
    if path.is_symlink():
        raise DeliveryError(
            "BLOCKED",
            location,
            "固定路径不得是符号链接：{}".format(path),
            "移除符号链接并使用边界内的真实目录",
        )


def git_path(cwd: Path, raw: str) -> Path:
    path = Path(raw.strip())
    return (path if path.is_absolute() else cwd / path).resolve()


def require_runtime() -> None:
    if sys.version_info < (3, 9):
        raise DeliveryError(
            "NOT_CONFIGURED",
            "runtime.python",
            "需要 Python 3.9 或更高版本",
            "使用 Python 3.9+ 运行本脚本",
        )
    if shutil.which("git") is None:
        raise DeliveryError(
            "NOT_CONFIGURED",
            "runtime.git",
            "Git CLI 未配置",
            "安装 Git 并确保 git 可从 PATH 调用",
            [evidence("环境", "PATH lookup", "git=not-found", "未找到 Git CLI")],
        )


def valid_date(value: str, location: str) -> None:
    try:
        parsed = datetime.datetime.strptime(value, "%Y%m%d")
    except ValueError as exc:
        raise DeliveryError("BLOCKED", location, "日期不是有效 YYYYMMDD：{}".format(value), "提供真实日历日期") from exc
    if parsed.strftime("%Y%m%d") != value:
        raise DeliveryError("BLOCKED", location, "日期不是规范 YYYYMMDD：{}".format(value), "提供八位 YYYYMMDD")


def validate_work_identifiers(work_item: str, issue: str) -> str:
    dated_item = DATE_REQUIREMENT_RE.fullmatch(work_item)
    legacy_item = LEGACY_WORK_ITEM_RE.fullmatch(work_item)
    if dated_item:
        valid_date(dated_item.group(1), "work_item")
        dated_issue = DATE_ISSUE_RE.fullmatch(issue)
        if not dated_issue:
            raise DeliveryError("BLOCKED", "issue", "日期型 Requirement 只能搭配日期型 Issue", "使用 ISSUE-YYYYMMDD-slug")
        valid_date(dated_issue.group(1), "issue")
        return dated_issue.group(2)
    if not legacy_item:
        raise DeliveryError("BLOCKED", "work_item", "Work Item 不符合日期型 Requirement 或旧五类格式", "按 SKILL.md 提供 Work Item")
    legacy_issue = LEGACY_ISSUE_RE.fullmatch(issue)
    if not legacy_issue:
        raise DeliveryError("BLOCKED", "issue", "旧 Work Item 只能搭配旧序号 Issue", "使用 ISSUE-<sequence>-slug")
    return legacy_issue.group(2)


def resolve_inputs(args: argparse.Namespace) -> Tuple[Path, Path, Path, str, str, str, str, str]:
    require_runtime()
    topic = validate_work_identifiers(args.work_item, args.issue)
    validate_identifier(args.remote, REMOTE_RE, "remote")
    if not SHA_RE.fullmatch(args.base_sha):
        raise DeliveryError("BLOCKED", "base_sha", "Base SHA 必须是完整 40/64 位十六进制", "提供完整 Base Commit SHA")
    if args.target_kind == "workspace":
        if args.service is not None:
            raise DeliveryError("BLOCKED", "target", "workspace target 不接受 --service", "移除 --service 或改用 service target")
        target_id = "workspace"
    else:
        if args.service is None:
            raise DeliveryError("BLOCKED", "service", "service target 必须显式提供 --service", "提供真实 Service ID")
        validate_identifier(args.service, SERVICE_RE, "service")
        target_id = args.service

    raw_root = Path(args.workspace_root)
    if ".." in raw_root.parts:
        raise DeliveryError("BLOCKED", "workspace_root", "workspace_root 不得包含 .. 路径段", "传入规范化后的 Workspace 根路径")
    root = raw_root.resolve()
    if not root.is_dir():
        raise DeliveryError("BLOCKED", "workspace_root", "Workspace 根目录不存在：{}".format(root), "传入现存 Workspace 根目录")

    repos = root / "repos"
    worktrees = root / "worktrees"
    for path, location in ((repos, "repos"), (worktrees, "worktrees")):
        reject_symlink(path, location)
        if not path.is_dir():
            raise DeliveryError("BLOCKED", location, "Workspace 缺少真实目录：{}".format(path), "按架构基线创建 repos/ 与 worktrees/ 目录")

    repo = root if args.target_kind == "workspace" else repos / target_id
    item_dir = worktrees / args.work_item
    suffix = "service-workspace" if args.target_kind == "service" and target_id == "workspace" else target_id
    target = item_dir / "{}-{}".format(args.issue, suffix)
    for path, location in ((repo, "repo_path"), (item_dir, "work_item_path"), (target, "worktree_path")):
        safe_path(root, path, location)
        reject_symlink(path, location)

    branch = "{}/{}".format(BRANCH_TYPES[args.work_item.split("-", 1)[0]], topic)
    return root, repo, target, branch, args.target_kind, target_id, args.base_branch, args.base_sha.lower()


def read_records(repo: Path) -> Tuple[List[Dict[str, str]], Dict[str, str]]:
    proc = run_git(repo, "worktree", "list", "--porcelain")
    proof = evidence(
        "命令输出",
        "git -C {} worktree list --porcelain".format(repo),
        command_reference(proc),
        "读取 Git Worktree 登记关系",
    )
    if proc.returncode:
        raise DeliveryError("FAIL", str(repo), "无法读取 Git Worktree 登记", "修复 Git 元数据后重试", [proof])
    records: List[Dict[str, str]] = []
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


def list_paths(proc: subprocess.CompletedProcess) -> List[str]:
    return sorted(path for path in proc.stdout.split("\0") if path)


def worktree_status(target: Path) -> Tuple[Dict[str, object], List[Dict[str, str]]]:
    commands = {
        "staged": ("diff", "--cached", "--name-only", "-z"),
        "unstaged": ("diff", "--name-only", "-z"),
        "untracked": ("ls-files", "--others", "--exclude-standard", "-z"),
        "unmerged": ("diff", "--name-only", "--diff-filter=U", "-z"),
    }
    state: Dict[str, object] = {}
    proofs: List[Dict[str, str]] = []
    for name, command in commands.items():
        proc = run_git(target, *command)
        proofs.append(
            evidence(
                "命令输出",
                "git -C {} {}".format(target, " ".join(command)),
                "exit={}; paths={}".format(proc.returncode, len(list_paths(proc)) if not proc.returncode else "unknown"),
                "读取 {} 状态".format(name),
            )
        )
        if proc.returncode:
            raise DeliveryError("FAIL", str(target), "无法读取 {} 状态".format(name), "修复 Worktree 后重试", proofs)
        state[name] = list_paths(proc)
    state["clean"] = not any(state[name] for name in commands)
    return state, proofs


def reject_replace_and_grafts(repo: Path) -> List[Dict[str, str]]:
    common = run_git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir")
    replacements = run_git(repo, "for-each-ref", "--format=%(refname)", "refs/replace")
    proofs = [
        evidence("命令输出", "git rev-parse --path-format=absolute --git-common-dir", command_reference(common), "解析 Git common-dir"),
        evidence("命令输出", "git for-each-ref refs/replace", command_reference(replacements), "拒绝 object replacement refs"),
    ]
    if common.returncode or replacements.returncode:
        raise DeliveryError("BLOCKED", "git.replacement_state", "无法验证 Git replace/graft 状态", "修复 Git 元数据后重试", proofs)
    grafts = Path(common.stdout.strip()) / "info" / "grafts"
    if replacements.stdout.strip() or (grafts.is_file() and grafts.stat().st_size):
        raise DeliveryError("BLOCKED", "git.replacement_state", "Repo 含 refs/replace 或非空 info/grafts", "删除 replacement/graft 状态并以原生对象图重试", proofs)
    return proofs


def reject_foreign_identity_refs(repo: Path, work_item: str, issue: str, branch: str, base_branch: str, target_kind: str, target_id: str) -> List[Dict[str, str]]:
    suffix = "/{}/{}/{}/{}".format(branch, target_kind, target_id, base_branch)
    foreign, retired, symbolic = [], [], []
    proofs = []
    for namespace in ("refs/dsh/issue-bases", "refs/dsh/retired-topic-bindings/heads", "refs/dsh/retired-topic-bindings/bases"):
        listed = run_git(repo, "for-each-ref", "--format=%(refname)%00%(symref)", namespace)
        proofs.append(evidence("命令输出", "git for-each-ref {}".format(namespace), command_reference(listed), "枚举同 Branch/Target/Base 的 direct 协议 refs"))
        if listed.returncode:
            raise DeliveryError("BLOCKED", "identity_refs", "无法枚举完整身份 refs", "修复 Git ref database 后重试", proofs)
        prefix = namespace + "/"
        for row in listed.stdout.splitlines():
            fields = row.split("\0")
            if len(fields) != 2:
                raise DeliveryError("BLOCKED", "identity_refs", "无法解析协议 refs", "修复 Git ref database 后重试", proofs)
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
        raise DeliveryError("BLOCKED", "identity_refs", "协议 marker/binding 不能是 symbolic ref：{}".format(sorted(symbolic)), "修复为精确 direct refs；不得重定向协议操作", proofs)
    if retired:
        raise DeliveryError("BLOCKED", "retired_markers", "同一 Branch/Target/Base 存在 retired marker：{}".format(sorted(retired)), "仅 issue-worktree migrate-retired-binding 可消费 retired marker", proofs)
    if foreign:
        raise DeliveryError("BLOCKED", "identity_refs", "同一 Branch/Target/Base 已属于其他或无身份 owner：{}".format(sorted(foreign)), "使用原 owner 或新的 Issue topic；禁止创建第二身份", proofs)
    return proofs


def validate_base_binding(repo: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str, head: str) -> List[Dict[str, str]]:
    branch_name = run_git(repo, "check-ref-format", "--branch", base_branch)
    base_ref = direct_ref_oid(repo, "refs/heads/{}".format(base_branch))
    base_commit = run_git(repo, "rev-parse", "--verify", "{}^{{commit}}".format(base_sha))
    ref = "refs/dsh/issue-bases/{}/{}/{}/{}/{}/{}".format(work_item, issue, branch, target_kind, target_id, base_branch)
    ref_name = run_git(repo, "check-ref-format", ref)
    bound = direct_ref_oid(repo, ref, missing_ok=True)
    ancestor = run_git(repo, "merge-base", "--is-ancestor", base_sha, head)
    proofs = [
        evidence("命令输出", "git check-ref-format --branch <base>", command_reference(branch_name), "验证 Base Branch 名"),
        evidence("命令输出", "git for-each-ref + symbolic-ref refs/heads/<base>", "direct_oid={}".format(base_ref), "验证 direct Base Branch 存在"),
        evidence("命令输出", "git rev-parse <base-sha>^{commit}", command_reference(base_commit), "验证完整 Base SHA"),
        evidence("命令输出", "git for-each-ref + symbolic-ref <binding-ref>", "direct_oid={}".format(bound or "ABSENT"), "验证 direct Base/Target 绑定 Ref"),
        evidence("命令输出", "git merge-base --is-ancestor <base-sha> <head>", command_reference(ancestor), "验证 Base SHA 是当前 HEAD 祖先"),
    ]
    if branch_name.returncode or branch_name.stdout.strip() != base_branch or ref_name.returncode:
        raise DeliveryError("BLOCKED", "base_binding", "Base Branch 或绑定 Ref 不规范", "使用 Issue Worktree 记录的精确参数", proofs)
    if base_commit.returncode or base_commit.stdout.strip().lower() != base_sha:
        raise DeliveryError("BLOCKED", "base", "Base Branch/SHA 无法验证", "同步 Base Branch 并提供完整 Base SHA", proofs)
    if bound is not None and bound != base_sha:
        raise DeliveryError("BLOCKED", "binding", "完整 Work Item/Issue 身份绑定存在但 Base SHA 不匹配", "停止 Commit/Push handoff 并核对原始 identity-bound Evidence", proofs)
    if bound is None:
        legacy_ref = "refs/dsh/issue-bases/{}/{}/{}/{}".format(branch, target_kind, target_id, base_branch)
        legacy = direct_ref_oid(repo, legacy_ref, missing_ok=True)
        proofs.append(evidence("命令输出", "git for-each-ref + symbolic-ref <legacy-topic-binding-ref>", "direct_oid={}".format(legacy or "ABSENT"), "探测不可用于交付的旧 topic-only direct 绑定"))
        if legacy is not None:
            raise DeliveryError("BLOCKED", "binding", "旧 topic-only 绑定不能证明完整 Work Item/Issue 身份，禁止 Commit/Push handoff", "用 Issue Worktree cleanup 退休精确 clean registered Worktree，再 create 身份绑定", proofs)
        raise DeliveryError("BLOCKED", "binding", "完整 Work Item/Issue/Base/Target 绑定缺失或不匹配", "先通过 Issue Worktree 创建并验证身份绑定目标", proofs)
    if ancestor.returncode != 0:
        raise DeliveryError("BLOCKED", "base", "绑定 Base SHA 不是当前 HEAD 祖先", "停止交付并从精确 Base 重建", proofs)
    return proofs


def validate_association(repo: Path, target: Path, work_item: str, issue: str, branch: str, base_branch: str, base_sha: str, target_kind: str, target_id: str) -> Tuple[Dict[str, object], List[Dict[str, str]]]:
    if not repo.is_dir() or not (repo / ".git").is_dir() or (repo / ".git").is_symlink():
        raise DeliveryError(
            "BLOCKED",
            str(repo),
            "Repo 不存在或不是具有独立 .git/ 目录的基准 Worktree",
            "在 repos/<service>/ 放置独立、非 Submodule、非 linked worktree 的 Git Repo",
        )
    if not target.is_dir() or not (target / ".git").is_file() or (target / ".git").is_symlink():
        raise DeliveryError(
            "BLOCKED",
            str(target),
            "目标不存在或不是 linked Git Worktree",
            "先通过 Issue Worktree Skill 创建精确目标",
        )

    security_proofs = reject_replace_and_grafts(repo)
    security_proofs.extend(reject_foreign_identity_refs(repo, work_item, issue, branch, base_branch, target_kind, target_id))
    repo_top = run_git(repo, "rev-parse", "--show-toplevel")
    baseline = run_git(repo, "status", "--porcelain", "--untracked-files=all")
    target_top = run_git(target, "rev-parse", "--show-toplevel")
    common = run_git(target, "rev-parse", "--git-common-dir")
    current_branch = run_git(target, "symbolic-ref", "--quiet", "--short", "HEAD")
    local_sha = direct_ref_oid(target, "refs/heads/{}".format(branch))
    records, records_proof = read_records(repo)
    proofs = security_proofs + [
        evidence(
            "命令输出",
            "git -C {} rev-parse --show-toplevel".format(repo),
            command_reference(repo_top),
            "验证 Repo 顶层",
        ),
        evidence(
            "命令输出",
            "git -C {} status --porcelain --untracked-files=all".format(repo),
            "exit={}; entries={}".format(baseline.returncode, len(baseline.stdout.splitlines())),
            "验证 Repo 基准 clean",
        ),
        evidence(
            "命令输出",
            "git -C {} rev-parse --show-toplevel".format(target),
            command_reference(target_top),
            "验证 Worktree 顶层",
        ),
        evidence(
            "命令输出",
            "git -C {} rev-parse --git-common-dir".format(target),
            command_reference(common),
            "验证 Worktree 所属 Repo",
        ),
        evidence(
            "命令输出",
            "git -C {} symbolic-ref --quiet --short HEAD".format(target),
            command_reference(current_branch),
            "验证确定性 Branch",
        ),
        records_proof,
    ]
    if repo_top.returncode or Path(repo_top.stdout.strip()).resolve() != repo.resolve():
        raise DeliveryError("BLOCKED", str(repo), "Repo 顶层与固定路径不一致", "修复独立 Repo 布局", proofs)
    if baseline.returncode:
        raise DeliveryError("FAIL", str(repo), "无法读取 Repo 基准状态", "修复 Repo 后重试", proofs)
    if baseline.stdout.strip():
        raise DeliveryError(
            "BLOCKED",
            str(repo),
            "Repo 基准不是 clean 状态",
            "先处理 repos/<service>/ 中的现有改动",
            proofs,
        )
    if target_top.returncode or Path(target_top.stdout.strip()).resolve() != target.resolve():
        raise DeliveryError("BLOCKED", str(target), "目标不是固定路径对应的 Git Worktree", "重新创建精确 Worktree", proofs)
    if common.returncode or git_path(target, common.stdout) != (repo / ".git").resolve():
        raise DeliveryError("BLOCKED", str(target), "Worktree 不属于指定 Repo", "使用匹配的 service 重试", proofs)
    if current_branch.returncode or current_branch.stdout.strip() != branch:
        raise DeliveryError(
            "BLOCKED",
            str(target),
            "Worktree Branch 与确定性映射不一致",
            "恢复 Branch {} 后重试".format(branch),
            proofs,
        )
    proofs.append(evidence("命令输出", "git for-each-ref + symbolic-ref refs/heads/<deterministic>", "direct_oid={}".format(local_sha), "直接读取有效 Worktree Branch HEAD"))
    expected_ref = "refs/heads/{}".format(branch)
    record = next(
        (
            item
            for item in records
            if item.get("worktree") and Path(item["worktree"]).resolve() == target.resolve()
        ),
        None,
    )
    if record is None or record.get("branch") != expected_ref:
        raise DeliveryError("BLOCKED", str(target), "Git Worktree 登记关系不一致", "修复登记后重试", proofs)
    proofs.extend(validate_base_binding(repo, work_item, issue, branch, base_branch, base_sha, target_kind, target_id, local_sha.lower()))

    status, status_proofs = worktree_status(target)
    proofs.extend(status_proofs)
    return {
        "repo": str(repo),
        "worktree": str(target),
        "branch": branch,
        "base_branch": base_branch,
        "base_sha": base_sha,
        "target_kind": target_kind,
        "target_id": target_id,
        "work_item": work_item,
        "issue": issue,
        "git_common_dir": str((repo / ".git").resolve()),
        "local_sha": local_sha,
        "upstream_sha": None,
        "remote_sha": None,
        "upstream": {"status": "UNSET", "remote": None, "branch": None},
        "remote": None,
        "baseline_clean": True,
        "worktree_status": status,
    }, proofs


def require_remote(target: Path, remote: str, proofs: List[Dict[str, str]]) -> Tuple[str, str]:
    proc = run_git(target, "remote", "get-url", "--push", "--all", remote)
    proof = evidence(
        "命令输出",
        "git remote get-url --push --all <explicit>",
        "exit={}; status={}; target_count={}; target_fingerprint=unavailable".format(
            proc.returncode, "PASS" if proc.returncode == 0 else "FAIL", len(proc.stdout.splitlines())
        ),
        "解析显式 Remote 的实际 Push Target；URL 已脱敏",
    )
    proofs.append(proof)
    if proc.returncode:
        raise DeliveryError(
            "NOT_CONFIGURED",
            "remote.{}".format(remote),
            "显式 Remote 未配置：{}".format(remote),
            "为目标 Repo 配置该 Remote 后重试",
            proofs,
        )
    targets = [line for line in proc.stdout.splitlines() if line]
    if len(targets) != 1:
        raise DeliveryError(
            "BLOCKED",
            "remote.{}".format(remote),
            "显式 Remote 必须解析为唯一 Push Target，实际数量：{}".format(len(targets)),
            "保留一个已确认的 Push URL 后重试，避免向多个目标写入",
            proofs,
        )
    try:
        frozen_target = canonical_remote_target(targets[0], target)
        fingerprint = remote_target_fingerprint(frozen_target, target)
    except DeliveryError as exc:
        exc.proofs = proofs
        raise
    proof["reference"] = "exit=0; status=PASS; target_count=1; target_fingerprint={}".format(fingerprint)
    return frozen_target, fingerprint


def reject_mirror_remote(target: Path, remote: str, proofs: List[Dict[str, str]]) -> None:
    proc = run_git(target, "config", "--bool", "--get", "remote.{}.mirror".format(remote))
    proofs.append(
        evidence(
            "命令输出",
            "git -C {} config --bool --get remote.<explicit>.mirror".format(target),
            "exit={}; configured={}".format(proc.returncode, proc.stdout.strip() or "unset"),
            "检查显式 Remote 是否启用 Mirror Push",
        )
    )
    if proc.returncode == 0 and proc.stdout.strip() == "true":
        raise DeliveryError(
            "BLOCKED",
            "remote.{}.mirror".format(remote),
            "显式 Remote 启用了 Mirror Push，可能扩大 Ref 写入范围",
            "关闭 remote.<name>.mirror 后再执行精确 Branch Push",
            proofs,
        )
    if proc.returncode not in (0, 1) or (proc.returncode == 0 and proc.stdout.strip() != "false"):
        raise DeliveryError(
            "BLOCKED",
            "remote.{}.mirror".format(remote),
            "无法确定显式 Remote 的 Mirror 配置",
            "修复该 Git 配置为 false 或移除后重试",
            proofs,
        )


def read_remote_default_branch(
    target: Path,
    remote: str,
    remote_target: str,
    proofs: List[Dict[str, str]],
) -> str:
    proc = run_git(
        target,
        "ls-remote",
        "--symref",
        "--",
        remote_target,
        "HEAD",
        remote_action=True,
        isolated_transport=True,
    )
    proofs.append(
        evidence(
            "外部能力结果",
            "git ls-remote --symref <frozen-target> HEAD",
            remote_command_reference(proc, remote_target, len(proc.stdout.splitlines())),
            "解析实际 Push Target 的远端默认分支",
        )
    )
    if proc.returncode:
        raise DeliveryError(
            "BLOCKED",
            "remote.{}.HEAD".format(remote),
            "无法读取实际 Push Target 的远端默认分支",
            "修复 Remote 可访问性后先确认默认分支，再重试",
            proofs,
        )
    symbolic = [line.split() for line in proc.stdout.splitlines() if line.startswith("ref: ")]
    if (
        len(symbolic) != 1
        or len(symbolic[0]) != 3
        or symbolic[0][0] != "ref:"
        or symbolic[0][2] != "HEAD"
        or not symbolic[0][1].startswith("refs/heads/")
    ):
        raise DeliveryError(
            "BLOCKED",
            "remote.{}.HEAD".format(remote),
            "Remote HEAD 未解析为唯一现存默认 Branch",
            "由 Repository 管理者修复默认分支后重试；不得猜测",
            proofs,
        )
    return symbolic[0][1][len("refs/heads/") :]


def read_upstream(
    target: Path,
    branch: str,
    expected_remote: str,
    proofs: List[Dict[str, str]],
) -> Dict[str, object]:
    remote_proc = run_git(target, "config", "--get", "branch.{}.remote".format(branch))
    merge_proc = run_git(target, "config", "--get", "branch.{}.merge".format(branch))
    proofs.append(
        evidence(
            "命令输出",
            "git -C {} config --get branch.<deterministic>.{{remote,merge}}".format(target),
            "remote_exit={}; merge_exit={}".format(remote_proc.returncode, merge_proc.returncode),
            "读取 Branch Upstream 配置",
        )
    )
    if remote_proc.returncode not in (0, 1) or merge_proc.returncode not in (0, 1):
        raise DeliveryError("FAIL", branch, "无法读取 Branch Upstream 配置", "修复 Git 配置后重试", proofs)
    actual_remote = remote_proc.stdout.strip() if remote_proc.returncode == 0 else None
    merge_ref = merge_proc.stdout.strip() if merge_proc.returncode == 0 else None
    actual_branch = merge_ref[len("refs/heads/") :] if merge_ref and merge_ref.startswith("refs/heads/") else merge_ref
    if actual_remote is None and actual_branch is None:
        return {"status": "UNSET", "remote": None, "branch": None, "sha": None}

    expected = (expected_remote, branch)
    actual = (actual_remote, actual_branch)
    state: Dict[str, object] = {
        "status": "MATCH" if actual == expected else "MISMATCH",
        "remote": actual_remote,
        "branch": actual_branch,
        "sha": None,
    }
    if state["status"] == "MATCH":
        tracking_ref = "refs/remotes/{}/{}".format(expected_remote, branch)
        tracking = direct_ref_oid(target, tracking_ref, missing_ok=True)
        state["sha"] = tracking
        proofs.append(
            evidence(
                "命令输出",
                "git for-each-ref + symbolic-ref refs/remotes/<remote>/<deterministic>",
                "direct_oid={}".format(tracking or "ABSENT"),
                "直接读取本地 Upstream SHA",
            )
        )
    return state


def ensure_upstream_after_url_push(
    target: Path,
    branch: str,
    remote: str,
    local_sha: str,
    upstream_before: Dict[str, object],
    proofs: List[Dict[str, str]],
) -> Tuple[Dict[str, object], List[str]]:
    changed: List[str] = []
    tracking_ref = "refs/remotes/{}/{}".format(remote, branch)
    previous_tracking_sha = direct_ref_oid(target, tracking_ref, missing_ok=True)
    if previous_tracking_sha != local_sha:
        updated = run_git(
            target,
            "update-ref",
            "--no-deref",
            tracking_ref,
            local_sha,
            previous_tracking_sha or ("0" * len(local_sha)),
            reconcile_timeout=True,
        )
        observed_tracking_sha = direct_ref_oid(target, tracking_ref, missing_ok=True)
        proofs.append(
            evidence(
                "命令输出",
                "git update-ref refs/remotes/<remote>/<deterministic> <verified-remote-sha> <old>",
                "exit={}; observed={}".format(updated.returncode, observed_tracking_sha or "ABSENT"),
                "以 compare-and-swap 同步并回读 Frozen Target 的本地 Remote Tracking Ref",
            )
        )
        if observed_tracking_sha != previous_tracking_sha:
            changed.append("{}@{}".format(tracking_ref, observed_tracking_sha or "ABSENT"))
        if updated.returncode or observed_tracking_sha != local_sha:
            raise DeliveryError(
                "FAIL",
                tracking_ref,
                "Push 已成功，但本地 Remote Tracking Ref 更新失败、超时或回读不一致",
                "保留远端 SHA，依据回读状态修复本地 Tracking Ref；不得盲目重试 Push",
                proofs,
                changed_targets=changed,
            )

    if upstream_before["status"] == "UNSET":
        configured = run_git(
            target,
            "branch",
            "--set-upstream-to={}/{}".format(remote, branch),
            branch,
            reconcile_timeout=True,
        )
        proofs.append(
            evidence(
                "命令输出",
                "git branch --set-upstream-to=<remote>/<deterministic> <deterministic>",
                "exit={}; output=<redacted>".format(configured.returncode),
                "URL Push 成功后配置原 Remote Tracking Branch；未写入 Push Target URL",
            )
        )
    else:
        configured = subprocess.CompletedProcess([], 0, "", "")

    upstream_after = read_upstream(target, branch, remote, proofs)
    if upstream_after != upstream_before:
        changed.append(
            "branch.{}.upstream={}/{}@{}".format(
                branch,
                upstream_after.get("remote") or "UNSET",
                upstream_after.get("branch") or "UNSET",
                upstream_after.get("sha") or "ABSENT",
            )
        )
    if configured.returncode or upstream_after["status"] != "MATCH" or upstream_after["sha"] != local_sha:
        raise DeliveryError(
            "FAIL",
            branch,
            "Push 已成功，但本地 Branch Upstream 配置失败、超时或回读不一致",
            "保留远端 SHA 与本地状态，修复 Upstream 后先 inspect；不得盲目重试 Push",
            proofs,
            changed_targets=changed,
        )
    return upstream_after, changed


def read_remote_refs(
    target: Path,
    remote: str,
    remote_target: str,
    proofs: List[Dict[str, str]],
    failure_status: str = "BLOCKED",
) -> Dict[str, str]:
    proc = run_git(
        target,
        "ls-remote",
        "--refs",
        "--",
        remote_target,
        remote_action=True,
        isolated_transport=True,
    )
    proofs.append(
        evidence(
            "外部能力结果",
            "git ls-remote --refs <frozen-target>",
            remote_command_reference(proc, remote_target, len(proc.stdout.splitlines())),
            "读取实际 Push Target 的真实 Ref 快照，排除符号 HEAD 与 peeled 伪 Ref",
        )
    )
    if proc.returncode:
        raise DeliveryError(
            failure_status,
            "remote.{}".format(remote),
            "无法读取显式 Remote 的真实 Branch Ref",
            "检查认证、网络、权限和 Remote 状态后重试",
            proofs,
        )
    refs: Dict[str, str] = {}
    for line in proc.stdout.splitlines():
        row = line.split()
        if len(row) != 2 or not SHA_RE.fullmatch(row[0]) or not row[1]:
            raise DeliveryError(
                failure_status,
                "remote.{}".format(remote),
                "Remote Ref 返回无法验证的结果",
                "保留 Evidence 并检查 Remote Provider",
                proofs,
            )
        if row[1] in refs and refs[row[1]] != row[0]:
            raise DeliveryError(
                failure_status,
                "remote.{}".format(remote),
                "Remote Ref 快照包含冲突的重复 Ref",
                "保留 Evidence 并检查 Remote Provider",
                proofs,
            )
        refs[row[1]] = row[0]
    return refs


def read_remote_sha(
    target: Path,
    remote: str,
    remote_target: str,
    branch: str,
    proofs: List[Dict[str, str]],
    failure_status: str = "BLOCKED",
) -> Optional[str]:
    refs = read_remote_refs(target, remote, remote_target, proofs, failure_status=failure_status)
    return refs.get("refs/heads/{}".format(branch))


def changed_remote_targets(remote: str, before: Dict[str, str], after: Dict[str, str]) -> List[str]:
    changed = []
    for ref in sorted(set(before) | set(after)):
        if before.get(ref) != after.get(ref):
            changed.append("{}:{}@{}".format(remote, ref, after.get(ref) or "ABSENT"))
    return changed


def reject_active_git_operation(target: Path, proofs: List[Dict[str, str]]) -> None:
    active = []
    markers = ("MERGE_HEAD", "CHERRY_PICK_HEAD", "REVERT_HEAD", "rebase-merge", "rebase-apply", "sequencer")
    for marker in markers:
        proc = run_git(target, "rev-parse", "--git-path", marker)
        if proc.returncode or not proc.stdout.strip():
            raise DeliveryError("FAIL", str(target), "无法检查 Git 操作状态", "修复 Git 元数据后重试", proofs)
        if git_path(target, proc.stdout).exists():
            active.append(marker)
    proofs.append(
        evidence(
            "命令输出",
            "git -C {} rev-parse --git-path <operation-markers>".format(target),
            "active={}".format(",".join(active) if active else "none"),
            "检查 Merge、Cherry-pick、Revert、Rebase 与 Sequencer 状态",
        )
    )
    if active:
        raise DeliveryError(
            "BLOCKED",
            str(target),
            "检测到进行中的 Git 操作：{}".format(", ".join(active)),
            "先安全完成或中止现有 Git 操作，再提交普通单父 Commit",
            proofs,
        )


def inspect_action(target: Path, branch: str, remote: str, details: Dict[str, object], proofs: List[Dict[str, str]]) -> Dict[str, object]:
    remote_target, remote_target_fingerprint_before = require_remote(target, remote, proofs)
    remote_sha = read_remote_sha(target, remote, remote_target, branch, proofs)
    upstream = read_upstream(target, branch, remote, proofs)
    details.update(
        {
            "remote": remote,
            "remote_target_fingerprint": remote_target_fingerprint_before,
            "remote_sha": remote_sha,
            "remote_ref_status": "PRESENT" if remote_sha else "ABSENT",
            "upstream": upstream,
            "upstream_sha": upstream["sha"],
        }
    )
    if upstream["status"] == "MISMATCH":
        raise DeliveryError(
            "BLOCKED",
            branch,
            "Branch Upstream 与显式 Remote/确定性 Branch 不一致",
            "恢复为 {}/{} 或移除错误 Upstream 后重试".format(remote, branch),
            proofs,
            details=details,
        )
    return result(
        "PASS",
        "已只读检查本地、Upstream 与真实远端 Git 状态",
        proofs=proofs,
        next_action=(
            "先处理 Worktree 中未交付的变更"
            if not details["worktree_status"]["clean"]
            else ("执行 push 并验证真实远端 Ref" if remote_sha != details["local_sha"] else None)
        ),
        details=details,
    )


def commit_action(target: Path, branch: str, message: Optional[str], details: Dict[str, object], proofs: List[Dict[str, str]]) -> Dict[str, object]:
    if message is None or not message.strip() or "\x00" in message:
        raise DeliveryError("BLOCKED", "message", "commit 需要非空且不含 NUL 的 Message", "通过 --message 提供明确 Commit Message", proofs, details=details)
    reject_active_git_operation(target, proofs)
    status = details["worktree_status"]
    if status["unmerged"]:
        raise DeliveryError("BLOCKED", str(target), "Index 存在未解决冲突", "先解决冲突并显式 staged", proofs, details=details)
    if status["unstaged"] or status["untracked"]:
        raise DeliveryError("BLOCKED", str(target), "存在 unstaged 或 untracked 变更，拒绝不透明提交", "明确处理全部变更并只保留本次 staged 内容", proofs, details=details)
    if not status["staged"]:
        raise DeliveryError("BLOCKED", str(target), "Index 为空，拒绝创建空 Commit", "先显式 staged 本次变更", proofs, details=details)

    index_tree = run_git(target, "write-tree")
    expected_tree = index_tree.stdout.strip().lower()
    proofs.append(evidence("命令输出", "git -C {} write-tree".format(target), command_reference(index_tree), "冻结调用前 staged Index Tree"))
    if index_tree.returncode or not SHA_RE.fullmatch(expected_tree):
        raise DeliveryError("FAIL", str(target), "无法冻结 staged Index Tree", "修复 Index 后重试", proofs, details=details)
    details["frozen_tree"] = expected_tree

    try:
        guarded = guard_tree(Path(str(details["repo"])), target, str(details["work_item"]), str(details["issue"]), str(details["target_kind"]), str(details["target_id"]), branch, str(details["base_branch"]), str(details["base_sha"]), expected_tree)
    except GuardError as exc:
        raise DeliveryError(exc.status, exc.location, exc.cause, exc.fix, proofs + exc.evidence, details=details) from exc
    proofs.extend(guarded["evidence"])
    details["guard"] = guarded["details"]

    previous_sha = str(details["local_sha"])
    head_before = direct_ref_oid(target, "refs/heads/{}".format(branch))
    if head_before != previous_sha:
        raise DeliveryError("BLOCKED", branch, "冻结 Tree 后 Issue HEAD 已变化", "重新检查、冻结并提交", proofs, details=details)

    created = run_git(target, "commit-tree", expected_tree, "-p", previous_sha, "-F", "-", input_text=message.rstrip() + "\n", reconcile_timeout=True)
    new_sha = created.stdout.strip().lower()
    proofs.append(evidence("命令输出", "git commit-tree <frozen-tree> -p <head> -F -", "exit={}; output=<redacted>".format(created.returncode), "从已 guard 的冻结 Tree 创建单父 Commit 对象"))
    if SHA_RE.fullmatch(new_sha) and new_sha != previous_sha:
        details["dangling_commit_sha"] = new_sha
    if created.returncode or not SHA_RE.fullmatch(new_sha) or new_sha == previous_sha:
        raise DeliveryError("FAIL", branch, "无法确认从冻结 Tree 创建 Commit 对象", "检查 dangling_commit_sha 与对象状态；Branch 尚未由本动作更新", proofs, details=details)

    parents = run_git(target, "rev-list", "--parents", "-n", "1", new_sha)
    committed_tree = run_git(target, "rev-parse", "{}^{{tree}}".format(new_sha))
    if parents.returncode or parents.stdout.split() != [new_sha, previous_sha] or committed_tree.returncode or committed_tree.stdout.strip().lower() != expected_tree:
        raise DeliveryError("FAIL", branch, "新 Commit 对象未精确绑定冻结 Tree/Parent", "保留悬空对象并进入 Troubleshooting", proofs, details=details)

    updated = run_git(target, "update-ref", "--no-deref", "refs/heads/{}".format(branch), new_sha, previous_sha, reconcile_timeout=True)
    update_reference = "exit=124; timeout=30s; output=<redacted>" if getattr(updated, "timed_out", False) else command_reference(updated, hide_output=True)
    proofs.append(evidence("命令输出", "git update-ref refs/heads/<issue> <new> <old>", update_reference, "以 compare-and-swap 原子推进 Issue Branch"))
    observed_sha = direct_ref_oid(target, "refs/heads/{}".format(branch))
    if updated.returncode or observed_sha != new_sha:
        details["local_sha"] = observed_sha if SHA_RE.fullmatch(observed_sha) else previous_sha
        raise DeliveryError("FAIL", branch, "Branch 原子更新失败或后置 HEAD 不一致", "保留悬空 Commit SHA；重新 inspect，禁止盲目重试", proofs, changed_targets=[] if observed_sha == previous_sha else ["refs/heads/{}@{}".format(branch, observed_sha)], details=details)

    changed = ["refs/heads/{}@{}".format(branch, new_sha)]
    details.update({"local_sha": new_sha, "commit_sha": new_sha, "dangling_commit_sha": None})
    post_status, post_proofs = worktree_status(target)
    proofs.extend(post_proofs)
    details["worktree_status"] = post_status
    if not post_status["clean"]:
        raise DeliveryError("FAIL", str(target), "精确 Commit 已创建，但 Index/Worktree 在冻结后变化", "保留 Commit SHA 与并发改动，人工核对后再推进", proofs, changed_targets=changed, details=details)
    return result("PASS", "已从 guard 后冻结 Tree 创建并验证 Commit {}".format(new_sha), changed_targets=changed, proofs=proofs, next_action="先对该本地 SHA 执行 Independent Review", details=details)


def review_attempt(value: Optional[str], proofs: List[Dict[str, str]], details: Dict[str, object]) -> int:
    if not value or not value.isdigit() or int(value) < 1:
        raise DeliveryError("BLOCKED", "review_attempt", "Review attempt 必须是正整数", "提供当前 Independent Review 的正整数 attempt", proofs, details=details)
    return int(value)


def authorization_prefix(details: Dict[str, object]) -> str:
    return "refs/dsh/review-authorizations/{}/{}/".format(details["work_item"], details["issue"])


def authorization_ref(details: Dict[str, object], attempt: int, reviewed_sha: str) -> str:
    reference = "{}attempt-{}/{}".format(authorization_prefix(details), attempt, reviewed_sha)
    checked = run_git(Path(str(details["worktree"])), "check-ref-format", reference)
    if checked.returncode:
        raise DeliveryError("BLOCKED", "review_authorization.ref", "派生 Review authorization ref 不符合 Git ref 格式", "核对已验证 Work Item、Issue、attempt 与 SHA", details=details)
    return reference


def serialize_authorization(payload: Dict[str, object]) -> str:
    return json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"


def authorization_payload(details: Dict[str, object], reviewer: str, attempt: int, reviewed_sha: str, evidence_items: List[str]) -> Dict[str, object]:
    return {
        "schema_version": 1,
        "owner": "git-delivery",
        "work_item": str(details["work_item"]),
        "issue": str(details["issue"]),
        "reviewer": reviewer,
        "verdict": "APPROVED",
        "reviewed_sha": reviewed_sha,
        "attempt": attempt,
        "evidence": evidence_items,
    }


def read_authorization_ref(target: Path, reference: str, details: Dict[str, object], missing_ok: bool = False) -> Optional[Tuple[str, Dict[str, object], bytes]]:
    try:
        object_id = direct_ref_oid(target, reference, object_type="blob", missing_ok=missing_ok)
    except DeliveryError as exc:
        exc.location = "review_authorization"
        exc.details = details
        raise
    if object_id is None:
        return None
    content = run_git_bytes(target, "cat-file", "blob", object_id)
    confirmed = direct_ref_oid(target, reference, object_type="blob")
    if content.returncode:
        raise DeliveryError("BLOCKED", "review_authorization", "authority blob 不可读", "修复 Git object database 后重新授权", details=details)
    if confirmed != object_id:
        raise DeliveryError("BLOCKED", "review_authorization", "authority ref 在验证期间发生变化或不再是 direct ref", "保留现场并在并发写入停止后重试", details=details)
    try:
        payload = json.loads(content.stdout.decode("utf-8", errors="strict"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise DeliveryError("BLOCKED", "review_authorization", "authority blob 不是严格 UTF-8 JSON", "修复或删除损坏 ref 后重新授权", details=details) from exc
    if type(payload) is not dict:
        raise DeliveryError("BLOCKED", "review_authorization", "authority blob 必须是 JSON object", "修复或删除损坏 ref 后重新授权", details=details)
    return object_id, payload, content.stdout


def authorization_is_valid(payload: Dict[str, object], details: Dict[str, object], attempt: int, reviewed_sha: str) -> bool:
    expected = {
        "schema_version": 1,
        "owner": "git-delivery",
        "work_item": str(details["work_item"]),
        "issue": str(details["issue"]),
        "verdict": "APPROVED",
        "reviewed_sha": reviewed_sha,
        "attempt": attempt,
    }
    reviewer = payload.get("reviewer")
    evidence_items = payload.get("evidence")
    string_fields = ("owner", "work_item", "issue", "verdict", "reviewed_sha", "reviewer")
    return (
        set(payload) == set(expected) | {"reviewer", "evidence"}
        and type(payload.get("schema_version")) is int
        and type(payload.get("attempt")) is int
        and all(type(payload.get(key)) is str and bool(str(payload[key]).strip()) for key in string_fields)
        and all(payload.get(key) == value for key, value in expected.items())
        and REVIEWER_RE.fullmatch(str(reviewer)) is not None
        and type(evidence_items) is list
        and bool(evidence_items)
        and all(type(item) is str and bool(item.strip()) for item in evidence_items)
    )


def valid_authorization_blob(payload: Dict[str, object], serialized: bytes, details: Dict[str, object], attempt: int, reviewed_sha: str) -> bool:
    return authorization_is_valid(payload, details, attempt, reviewed_sha) and serialized == serialize_authorization(payload).encode("utf-8")


def authorize_review_action(details: Dict[str, object], proofs: List[Dict[str, str]], reviewer: Optional[str], reviewed_sha: Optional[str], attempt_value: Optional[str], evidence_items: Optional[List[str]]) -> Dict[str, object]:
    if not reviewer or not REVIEWER_RE.fullmatch(reviewer):
        raise DeliveryError("BLOCKED", "reviewer", "Reviewer identity 必须非空且符合安全字符约束", "提供实际 Independent Reviewer identity", proofs, details=details)
    if not reviewed_sha or not SHA_RE.fullmatch(reviewed_sha):
        raise DeliveryError("BLOCKED", "reviewed_sha", "reviewed SHA 必须是完整 Commit SHA", "提供 Independent Review 的精确完整 SHA", proofs, details=details)
    reviewed_sha = reviewed_sha.lower()
    if reviewed_sha != str(details["local_sha"]).lower():
        raise DeliveryError("BLOCKED", "reviewed_sha", "Review SHA 与当前 HEAD 不一致", "对当前 HEAD 重新 Independent Review", proofs, details=details)
    attempt = review_attempt(attempt_value, proofs, details)
    if not evidence_items or any(not isinstance(item, str) or not item.strip() for item in evidence_items):
        raise DeliveryError("BLOCKED", "review_evidence", "Review evidence 必须至少包含一条非空引用", "通过 --review-evidence 记录非空 Review Evidence", proofs, details=details)

    target = Path(str(details["worktree"]))
    expected = authorization_payload(details, reviewer, attempt, reviewed_sha, [item.strip() for item in evidence_items])
    serialized = serialize_authorization(expected)
    reference = authorization_ref(details, attempt, reviewed_sha)
    identified = run_git(target, "hash-object", "--stdin", input_text=serialized)
    blob_id = identified.stdout.strip().lower()
    proofs.append(evidence("命令输出", "git hash-object --stdin", command_reference(identified, hide_output=True), "计算 canonical Review authorization blob ID；尚未写入 object database 或 authority ref"))
    if identified.returncode or not SHA_RE.fullmatch(blob_id):
        raise DeliveryError("FAIL", "review_authorization.blob", "无法计算 canonical authority blob ID", "修复 Git object database 后重试", proofs, details=details)

    before = read_authorization_ref(target, reference, details, missing_ok=True)
    if before is not None:
        existing_id, existing_payload, existing_serialized = before
        details.update({"review_authorization": existing_payload, "review_authorization_ref": reference, "review_authorization_blob": existing_id})
        if existing_id == blob_id and existing_serialized == serialized.encode("utf-8") and existing_payload == expected and valid_authorization_blob(existing_payload, existing_serialized, details, attempt, reviewed_sha):
            proofs.append(evidence("本地 Gate", reference, "blob={}; reviewed_sha={}; attempt={}".format(existing_id, reviewed_sha, attempt), "已存在 authority ref 精确指向 byte-equivalent canonical payload"))
            return result("PASS", "相同 Independent Review authority ref 已存在，幂等确认", proofs=proofs, details=details)
        raise DeliveryError("BLOCKED", "review_authorization", "同一 Work Item/Issue/attempt/SHA 的 authority ref 已存在且内容冲突", "保留现有 ref 并人工核对；不得覆盖", proofs, details=details)

    written = run_git(target, "hash-object", "-w", "--stdin", input_text=serialized)
    written_id = written.stdout.strip().lower()
    proofs.append(evidence("命令输出", "git hash-object -w --stdin", command_reference(written, hide_output=True), "写入 canonical Review authorization blob；blob 单独不构成授权"))
    if written.returncode or written_id != blob_id:
        raise DeliveryError("FAIL", "review_authorization.blob", "canonical authority blob 写入失败或 object ID 不一致", "修复 Git object database 后重试", proofs, details=details)

    zero_id = "0" * len(blob_id)
    updated = run_git(target, "update-ref", "--no-deref", reference, blob_id, zero_id, reconcile_timeout=True)
    update_reference = "exit=124; timeout=30s; output=<redacted>" if getattr(updated, "timed_out", False) else command_reference(updated, hide_output=True)
    proofs.append(evidence("命令输出", "git update-ref <authority-ref> <blob> <zero>", update_reference, "以 compare-and-swap 从不存在状态创建 authority ref"))
    observed = read_authorization_ref(target, reference, details, missing_ok=True)
    changed = ["{}@{}".format(reference, observed[0])] if observed is not None else []
    if observed is None:
        raise DeliveryError("FAIL", "review_authorization", "authority ref CAS 未生效且后置回读仍缺失", "检查 Git ref transaction 失败原因后重试", proofs, details=details)
    observed_id, payload, observed_serialized = observed
    details.update({"review_authorization": payload, "review_authorization_ref": reference, "review_authorization_blob": observed_id})
    if observed_id != blob_id or observed_serialized != serialized.encode("utf-8") or payload != expected or not valid_authorization_blob(payload, observed_serialized, details, attempt, reviewed_sha):
        raise DeliveryError("FAIL", "review_authorization", "authority ref CAS 失败或竞争者写入了冲突 payload", "保留 observed ref 并人工核对；不得覆盖", proofs, changed_targets=changed, details=details)
    proofs.append(evidence("本地 Gate", reference, "blob={}; reviewed_sha={}; attempt={}".format(observed_id, reviewed_sha, attempt), "后置回读验证 ref 直接指向 byte-equivalent canonical blob"))
    summary = "已原子记录并验证 local-only Git authority ref" if updated.returncode == 0 else "CAS 非零或超时后回读确认 authority ref 已精确生效"
    return result("PASS", summary, changed_targets=changed, proofs=proofs, next_action="执行 push；Issue Markdown 仅作非权威投影", details=details)


def validate_review_authorization(details: Dict[str, object], attempt_value: Optional[str], proofs: List[Dict[str, str]]) -> None:
    attempt = review_attempt(attempt_value, proofs, details)
    local_sha = str(details["local_sha"]).lower()
    target = Path(str(details["worktree"]))
    reference = authorization_ref(details, attempt, local_sha)
    observed = read_authorization_ref(target, reference, details)
    assert observed is not None
    blob_id, payload, serialized = observed
    if not valid_authorization_blob(payload, serialized, details, attempt, local_sha):
        raise DeliveryError("BLOCKED", "review_authorization", "authority blob 的 canonical bytes、精确身份、Reviewer 或 Evidence 不匹配", "为当前 HEAD 与 attempt 记录有效 APPROVED authorization", proofs, details=details)

    proofs.append(evidence("本地 Gate", reference, "blob={}; reviewed_sha={}; attempt={}".format(blob_id, local_sha, attempt), "Remote access 前消费显式选择的 exact direct ref 与 canonical Git blob；attempt 仅为审计选择器"))
    details.update({"review_authorization": payload, "review_authorization_ref": reference, "review_authorization_blob": blob_id})


def push_action(target: Path, branch: str, remote: str, details: Dict[str, object], proofs: List[Dict[str, str]], attempt_value: Optional[str]) -> Dict[str, object]:
    validate_review_authorization(details, attempt_value, proofs)
    if not details["worktree_status"]["clean"]:
        raise DeliveryError(
            "BLOCKED",
            str(target),
            "Push 前目标 Worktree 必须 clean",
            "先提交或以可恢复方式处理全部本地变更",
            proofs,
            details=details,
        )
    local_sha = str(details["local_sha"]).lower()
    ensure_branch_fresh(target, branch, local_sha, details, proofs, "before-remote-access")
    remote_target, remote_target_fingerprint_before = require_remote(target, remote, proofs)
    reject_mirror_remote(target, remote, proofs)
    branch_ref = "refs/heads/{}".format(branch)
    remote_default_branch = read_remote_default_branch(target, remote, remote_target, proofs)
    details["remote_default_branch"] = remote_default_branch
    details["remote_target_fingerprint"] = remote_target_fingerprint_before
    if remote_default_branch == branch:
        raise DeliveryError(
            "BLOCKED",
            "remote.{}.HEAD".format(remote),
            "确定性 Issue Branch 是实际 Push Target 的默认分支",
            "更正目标 Repository 或默认分支；禁止向默认分支直接 Push",
            proofs,
            details=details,
        )
    before_refs = read_remote_refs(target, remote, remote_target, proofs)
    before_sha = before_refs.get(branch_ref)
    upstream_before = read_upstream(target, branch, remote, proofs)
    details.update(
        {
            "remote": remote,
            "remote_sha": before_sha,
            "remote_ref_status": "PRESENT" if before_sha else "ABSENT",
            "upstream": upstream_before,
            "upstream_sha": upstream_before["sha"],
        }
    )
    if upstream_before["status"] == "MISMATCH":
        raise DeliveryError(
            "BLOCKED",
            branch,
            "Branch Upstream 与显式 Remote/确定性 Branch 不一致",
            "恢复为 {}/{} 或移除错误 Upstream 后重试".format(remote, branch),
            proofs,
            details=details,
        )

    ensure_branch_fresh(target, branch, local_sha, details, proofs, "before-push")
    refspec = "{}:refs/heads/{}".format(local_sha, branch)
    push_args = (
        "-c",
        "push.followTags=false",
        "-c",
        "push.recurseSubmodules=no",
        "-c",
        "push.gpgSign=false",
        "-c",
        "push.pushOption=",
        "push",
        "--no-all",
        "--no-mirror",
        "--no-delete",
        "--no-tags",
        "--no-force",
        "--no-force-with-lease",
        "--no-force-if-includes",
        "--recurse-submodules=no",
        "--no-prune",
        "--no-follow-tags",
        "--no-signed",
        "--no-atomic",
        "--no-push-option",
        "--porcelain",
        "--",
        remote_target,
        refspec,
    )
    proc = run_git(
        target,
        *push_args,
        remote_action=True,
        reconcile_timeout=True,
        isolated_transport=True,
    )
    proofs.append(
        evidence(
            "外部能力结果",
            "git <isolated-transport-config> push <negative-safety-flags> <frozen-target> <local-sha>:refs/heads/<deterministic>",
            "exit={}; status={}; {}target_fingerprint={}".format(
                proc.returncode,
                "PASS" if proc.returncode == 0 else "FAIL",
                "timeout=30s; " if getattr(proc, "timed_out", False) else "",
                remote_target_fingerprint_before,
            ),
            "按动作前 Target 指纹执行非强制同名 Branch Push；实际 Target 以后置指纹和 Ref 回读为准",
        )
    )
    after_refs: Optional[Dict[str, str]] = None
    upstream_after: Optional[Dict[str, object]] = None
    observation_errors = []
    remote_target_changed = False
    remote_target_after: Optional[str] = None
    try:
        remote_target_after, remote_target_fingerprint_after = require_remote(target, remote, proofs)
        details["remote_target_fingerprint_after"] = remote_target_fingerprint_after
        remote_target_changed = remote_target_fingerprint_after != remote_target_fingerprint_before
    except DeliveryError as exc:
        details["remote_target_observation"] = "INCOMPLETE"
        observation_errors.append(exc)
    try:
        after_refs = read_remote_refs(target, remote, remote_target, proofs, failure_status="FAIL")
    except DeliveryError as exc:
        observation_errors.append(exc)
    try:
        upstream_after = read_upstream(target, branch, remote, proofs)
    except DeliveryError as exc:
        observation_errors.append(exc)

    changed: List[str] = []
    changed_refs = set()
    after_sha: Optional[str] = None
    if after_refs is not None:
        changed.extend(changed_remote_targets(remote_target_fingerprint_before, before_refs, after_refs))
        changed_refs = {
            ref for ref in set(before_refs) | set(after_refs) if before_refs.get(ref) != after_refs.get(ref)
        }
        after_sha = after_refs.get(branch_ref)
        details.update(
            {
                "remote_sha": after_sha,
                "remote_ref_status": "PRESENT" if after_sha else "ABSENT",
                "remote_ref_changes": sorted(changed_refs),
            }
        )
    else:
        details["remote_observation"] = "INCOMPLETE"

    if upstream_after is not None:
        if upstream_after != upstream_before:
            changed.append(
                "branch.{}.upstream={}/{}@{}".format(
                    branch,
                    upstream_after.get("remote") or "UNSET",
                    upstream_after.get("branch") or "UNSET",
                    upstream_after.get("sha") or "ABSENT",
                )
            )
        details.update({"upstream": upstream_after, "upstream_sha": upstream_after["sha"]})
    else:
        details["upstream_observation"] = "INCOMPLETE"

    target_observations = [
        {
            "fingerprint": remote_target_fingerprint_before,
            "branch_sha": after_sha,
        }
    ]
    if remote_target_changed and remote_target_after is not None:
        try:
            changed_target_refs = read_remote_refs(
                target,
                "{}-post-change".format(remote),
                remote_target_after,
                proofs,
                failure_status="FAIL",
            )
            changed_target_sha = changed_target_refs.get(branch_ref)
            target_observations.append(
                {
                    "fingerprint": details["remote_target_fingerprint_after"],
                    "branch_sha": changed_target_sha,
                }
            )
        except DeliveryError as exc:
            observation_errors.append(exc)
    details["remote_target_branch_observations"] = target_observations

    if proc.returncode:
        raise DeliveryError(
            "BLOCKED" if observation_errors and not remote_target_changed else "FAIL",
            "remote.{}".format(remote),
            "Push 返回失败；已尽力回读实际 Push Target、Remote 与 Upstream 状态",
            (
                "后置状态不完整；修复认证或网络后先执行 inspect，确认 SHA 再决定是否重试"
                if observation_errors
                else "依据回读 Evidence 处理远端拒绝；若已发生变化，不得盲目重试"
            ),
            proofs,
            changed_targets=changed,
            details=details,
        )
    if remote_target_changed:
        raise DeliveryError(
            "FAIL",
            "remote.{}".format(remote),
            "Push 执行期间显式 Remote 的实际 Push Target 已变化",
            "保留前后 Target 指纹和原 Target 后置 Evidence；修复并发配置后先 inspect，不得盲目重试",
            proofs,
            changed_targets=changed,
            details=details,
        )
    if observation_errors:
        raise DeliveryError(
            "FAIL",
            "remote.{}".format(remote),
            "Push 返回成功，但无法完整回读 Remote 或 Upstream 后置状态",
            "先执行 inspect 恢复完整 Evidence；禁止假定 Push 成功或盲目重试",
            proofs,
            changed_targets=changed,
            details=details,
        )

    protected_changes = {
        ref for ref in changed_refs if ref.startswith("refs/heads/") or ref.startswith("refs/tags/")
    }
    unexpected_refs = protected_changes - {branch_ref}
    details["non_branch_tag_ref_changes"] = sorted(changed_refs - protected_changes)
    if unexpected_refs:
        raise DeliveryError(
            "FAIL",
            "remote.{}".format(remote),
            "Push 后检测到目标 Branch 以外的 Branch 或 Tag 变化",
            "保留完整 Ref 差异并进入 Troubleshooting；Provider 派生 Ref 只记录、不归因于客户端",
            proofs,
            changed_targets=changed,
            details=details,
        )
    if after_sha != local_sha:
        raise DeliveryError(
            "FAIL",
            "remote.{}".format(remote),
            "Push 返回成功，但本地与 Frozen Target 的真实远端 SHA 不一致",
            "保留全部 SHA Evidence 并进入 Troubleshooting；禁止 Force Push",
            proofs,
            changed_targets=changed,
            details=details,
        )
    try:
        upstream_after, upstream_changes = ensure_upstream_after_url_push(
            target, branch, remote, local_sha, upstream_after, proofs
        )
    except DeliveryError as exc:
        exc.changed_targets = changed + exc.changed_targets
        exc.details = details
        raise
    changed.extend(upstream_changes)
    details.update({"upstream": upstream_after, "upstream_sha": upstream_after["sha"]})
    if upstream_after["status"] != "MATCH" or upstream_after["sha"] != local_sha:
        raise DeliveryError(
            "FAIL",
            branch,
            "Frozen Target Push 成功，但本地 Upstream 回读不一致",
            "保留远端 SHA 与本地配置 Evidence 并进入 Troubleshooting；禁止重复 Push",
            proofs,
            changed_targets=changed,
            details=details,
        )
    try:
        ensure_branch_fresh(target, branch, local_sha, details, proofs, "before-pass")
    except DeliveryError as exc:
        exc.changed_targets = changed
        raise
    return result(
        "PASS",
        "已 Push 并验证本地、Upstream、真实远端 SHA 一致：{}".format(local_sha),
        changed_targets=changed,
        proofs=proofs,
        next_action="使用真实 Git Provider 创建或检查 PR / MR",
        details=details,
    )


def parse_args(argv: List[str]) -> argparse.Namespace:
    parser = JsonParser(add_help=False, allow_abbrev=False)
    parser.add_argument("action", choices=("inspect", "commit", "authorize-review", "push"))
    parser.add_argument("--workspace-root", required=True)
    parser.add_argument("--work-item", required=True)
    parser.add_argument("--issue", required=True)
    parser.add_argument("--target-kind", choices=("workspace", "service"), required=True)
    parser.add_argument("--service")
    parser.add_argument("--base-branch", required=True)
    parser.add_argument("--base-sha", required=True)
    parser.add_argument("--message")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--reviewer")
    parser.add_argument("--reviewed-sha")
    parser.add_argument("--review-attempt")
    parser.add_argument("--review-evidence", action="append")
    return parser.parse_args(argv)


def main(argv: Optional[List[str]] = None) -> int:
    details: Dict[str, object] = {}
    try:
        args = parse_args(argv if argv is not None else sys.argv[1:])
        _, repo, target, branch, target_kind, target_id, base_branch, base_sha = resolve_inputs(args)
        details, proofs = validate_association(repo, target, args.work_item, args.issue, branch, base_branch, base_sha, target_kind, target_id)
        action = {
            "inspect": lambda: inspect_action(target, branch, args.remote, details, proofs),
            "commit": lambda: commit_action(target, branch, args.message, details, proofs),
            "authorize-review": lambda: authorize_review_action(details, proofs, args.reviewer, args.reviewed_sha, args.review_attempt, args.review_evidence),
            "push": lambda: push_action(target, branch, args.remote, details, proofs, args.review_attempt),
        }[args.action]
        output = action()
    except DeliveryError as exc:
        if not exc.details and details:
            exc.details = details
        output = fail(exc)
    except Exception as exc:  # 始终保留合同输出，不把未知异常伪装为成功。
        output = result(
            "FAIL",
            "未处理的本地执行错误",
            error={"location": "runtime", "cause": redact(str(exc)), "fix": "保留输出并进入 Troubleshooting"},
            next_action="保留输出并进入 Troubleshooting",
        )
    print(json.dumps(output, ensure_ascii=False, sort_keys=True))
    return 0 if output["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
