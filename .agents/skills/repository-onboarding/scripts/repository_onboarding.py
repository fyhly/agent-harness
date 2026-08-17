#!/usr/bin/env python3
"""Materialize repos/<service> from the minimal services.yaml registry."""

import argparse
import contextlib
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, Iterable, List, Optional, Tuple
from urllib.parse import urlsplit


SERVICE_RE = re.compile(r"^[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
SHA_RE = re.compile(r"^[0-9a-fA-F]{40,64}$")
CONTROL_RE = re.compile(r"[\x00-\x1f\x7f]")
BUSINESS_BRANCH_RE = re.compile(r"^feature/[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")


class OnboardingError(Exception):
    def __init__(
        self,
        status: str,
        location: str,
        cause: str,
        fix: str,
        evidence: Optional[List[dict]] = None,
        changed_targets: Optional[List[str]] = None,
        details: Optional[dict] = None,
    ) -> None:
        super().__init__(cause)
        self.status = status
        self.location = location
        self.cause = cause
        self.fix = fix
        self.evidence = evidence or []
        self.changed_targets = changed_targets or []
        self.details = details or {}


class JsonParser(argparse.ArgumentParser):
    def error(self, message: str) -> None:
        raise OnboardingError(
            "BLOCKED", "input", message, "按 SKILL.md 提供完整且有效的参数"
        )


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).astimezone().isoformat(timespec="seconds")


def evidence(reference: str, summary: str, kind: str = "command-output") -> dict:
    return {
        "type": kind,
        "source": "repository-onboarding",
        "timestamp": now(),
        "reference": reference,
        "summary": summary,
    }


def output(
    status: str,
    summary: str,
    changed_targets: Optional[List[str]] = None,
    evidence_items: Optional[List[dict]] = None,
    error: Optional[dict] = None,
    next_action: Optional[str] = None,
    details: Optional[dict] = None,
) -> dict:
    return {
        "status": status,
        "summary": summary,
        "changed_targets": changed_targets or [],
        "evidence": evidence_items or [],
        "error": error,
        "next_action": next_action,
        "details": details or {"config": None, "workspace_branch": None, "services": []},
    }


def fail(error: OnboardingError) -> dict:
    return output(
        error.status,
        error.cause,
        error.changed_targets,
        error.evidence,
        {"location": error.location, "cause": error.cause, "fix": error.fix},
        error.fix,
        error.details,
    )


def fingerprint(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]


def validate_service(service: str) -> None:
    if not SERVICE_RE.fullmatch(service):
        raise OnboardingError(
            "BLOCKED",
            "service",
            "Service ID 必须是小写 kebab-case",
            "提供例如 order-service 的 Service ID",
        )


def normalize_repository(repository: str) -> str:
    if not repository or CONTROL_RE.search(repository) or repository.startswith("-"):
        raise OnboardingError(
            "BLOCKED", "repository", "Repository 来源无效", "提供不含控制字符的 Git URL 或绝对本地路径"
        )

    local = Path(repository)
    if local.is_absolute():
        resolved = local.resolve(strict=False)
        return str(resolved)

    if re.fullmatch(r"[^/@\s]+@[^/:\s]+:.+", repository):
        return repository.rstrip("/")

    try:
        parsed = urlsplit(repository)
        host = (parsed.hostname or "").lower()
        port_value = parsed.port
    except ValueError:
        raise OnboardingError(
            "BLOCKED", "repository", "Repository URL 格式无效", "提供包含有效 Host 和 Port 的 Git URL"
        )
    if parsed.scheme not in {"https", "ssh", "git", "file"} or not parsed.path:
        raise OnboardingError(
            "BLOCKED",
            "repository",
            "Repository 必须是受支持的 Git URL 或绝对本地路径",
            "使用 https://、ssh://、git://、file://、scp 风格地址或绝对本地路径",
        )
    if parsed.query or parsed.fragment or parsed.password:
        raise OnboardingError(
            "BLOCKED", "repository", "Repository URL 不得包含凭据、查询或片段", "改用 Git 凭据存储或 SSH Agent"
        )
    if parsed.scheme == "https" and parsed.username:
        raise OnboardingError(
            "BLOCKED", "repository", "HTTPS Repository URL 不得包含身份信息", "移除 URL 中的用户名或 Token"
        )
    if parsed.scheme != "file" and not host:
        raise OnboardingError("BLOCKED", "repository", "Repository URL 缺少 Host", "提供完整 Git URL")
    user = ""
    if parsed.scheme == "ssh" and parsed.username:
        user = parsed.username + "@"
    port = "" if port_value is None else ":{}".format(port_value)
    return "{}://{}{}{}{}".format(parsed.scheme.lower(), user, host, port, parsed.path.rstrip("/"))


def config_value(repository: str) -> str:
    """Preserve an explicit source while rejecting values unsafe to commit."""
    normalize_repository(repository)
    return repository


def require_git() -> str:
    binary = shutil.which("git")
    if not binary:
        raise OnboardingError(
            "NOT_CONFIGURED", "git-cli", "未找到 Git CLI", "安装 Git 并确保 git 位于 PATH"
        )
    return binary


def git(
    binary: str,
    args: List[str],
    cwd: Optional[Path] = None,
    timeout: int = 60,
    reconcile_timeout: bool = False,
) -> subprocess.CompletedProcess:
    command = [binary, "-c", "core.hooksPath=/dev/null"] + args
    try:
        return subprocess.run(
            command,
            cwd=None if cwd is None else str(cwd),
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            timeout=timeout,
            check=False,
        )
    except subprocess.TimeoutExpired as error:
        if reconcile_timeout:
            stdout = error.stdout or ""
            stderr = error.stderr or ""
            if isinstance(stdout, bytes):
                stdout = stdout.decode(errors="replace")
            if isinstance(stderr, bytes):
                stderr = stderr.decode(errors="replace")
            completed = subprocess.CompletedProcess(command, 124, stdout, stderr)
            completed.timed_out = True
            return completed
        raise OnboardingError(
            "BLOCKED", "git-cli", "Git 命令超时，结果不可验证", "恢复网络或 Git Provider 后先执行 inspect"
        )


def require_success(proc: subprocess.CompletedProcess, location: str, fix: str) -> str:
    if proc.returncode != 0:
        raise OnboardingError(
            "BLOCKED", location, "Git 命令失败，退出码 {}".format(proc.returncode), fix
        )
    return proc.stdout.strip()


def remote_head(binary: str, repository: str) -> Tuple[str, str, dict]:
    normalized = normalize_repository(repository)
    proc = git(binary, ["ls-remote", "--symref", repository, "HEAD"])
    stdout = require_success(proc, "remote-head", "检查 Repository 地址、认证和网络后重试")
    branch = None
    sha = None
    for line in stdout.splitlines():
        fields = line.split("\t")
        if len(fields) != 2 or fields[1] != "HEAD":
            continue
        if fields[0].startswith("ref: refs/heads/"):
            branch = fields[0][len("ref: refs/heads/") :]
        elif SHA_RE.fullmatch(fields[0]):
            sha = fields[0].lower()
    if not branch or not sha or branch.startswith("-") or ".." in branch:
        raise OnboardingError(
            "BLOCKED", "remote-head", "无法唯一解析 Remote HEAD", "为 Repository 设置有效默认分支后重试"
        )
    fp = fingerprint(normalized)
    return branch, sha, evidence("remote:{}".format(fp), "已验证 Remote HEAD 分支与 Commit")


def parse_scalar(raw: str, line_number: int) -> str:
    raw = raw.strip()
    if not raw:
        raise OnboardingError(
            "BLOCKED", "services.yaml:{}".format(line_number), "Repository 值不能为空", "补充 Git Repository 来源"
        )
    if raw.startswith('"'):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            raise OnboardingError(
                "BLOCKED", "services.yaml:{}".format(line_number), "Repository 引号格式无效", "使用有效 JSON 双引号字符串"
            )
        if not isinstance(value, str):
            raise OnboardingError(
                "BLOCKED", "services.yaml:{}".format(line_number), "Repository 必须是字符串", "填写 Git Repository 字符串"
            )
        return value
    if " #" in raw:
        raw = raw.split(" #", 1)[0].rstrip()
    return raw


def load_services(path: Path) -> Dict[str, str]:
    if path.is_symlink() or not path.is_file():
        raise OnboardingError(
            "BLOCKED", "services.yaml", "services.yaml 必须是普通文件", "恢复 docs/system/services.yaml"
        )
    lines = path.read_text(encoding="utf-8").splitlines()
    schema_seen = False
    services_seen = False
    services_mode = None
    services: Dict[str, str] = {}
    for index, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        if line == "schema_version: 1":
            if schema_seen or services_seen:
                raise OnboardingError("BLOCKED", "services.yaml:{}".format(index), "schema_version 位置或数量无效", "使用最小 Schema")
            schema_seen = True
            continue
        if line in {"services:", "services: {}"}:
            if not schema_seen or services_seen:
                raise OnboardingError("BLOCKED", "services.yaml:{}".format(index), "services 位置或数量无效", "使用最小 Schema")
            services_seen = True
            services_mode = "block" if line == "services:" else "empty"
            continue
        match = re.fullmatch(r"  ([a-z][a-z0-9]*(?:-[a-z0-9]+)*):\s*(.+)", line)
        if not match or not services_seen:
            raise OnboardingError(
                "BLOCKED", "services.yaml:{}".format(index), "services.yaml 不符合最小 Schema", "仅保留 schema_version 和 service → repository mapping"
            )
        service, raw = match.groups()
        if services_mode == "empty":
            raise OnboardingError(
                "BLOCKED", "services.yaml:{}".format(index), "services: {} 后不得再包含映射", "改用 services: block mapping"
            )
        if service in services:
            raise OnboardingError("BLOCKED", "services.yaml:{}".format(index), "Service ID 重复", "删除重复映射")
        value = parse_scalar(raw, index)
        config_value(value)
        services[service] = value
    if not schema_seen or not services_seen:
        raise OnboardingError("BLOCKED", "services.yaml", "services.yaml 缺少必需顶层字段", "使用 schema_version: 1 和 services mapping")
    if services_mode == "block" and not services:
        raise OnboardingError(
            "BLOCKED", "services.yaml", "services: 空值不是合法 mapping", "空注册表使用 services: {}"
        )
    fingerprints: Dict[str, str] = {}
    for service, repository in services.items():
        fp = fingerprint(normalize_repository(repository))
        if fp in fingerprints:
            raise OnboardingError(
                "BLOCKED", "services.yaml", "同一 Repository 被多个 Service ID 引用", "保留唯一映射：{}".format(fingerprints[fp])
            )
        fingerprints[fp] = service
    return services


def serialize_services(services: Dict[str, str]) -> str:
    if not services:
        return "schema_version: 1\nservices: {}\n"
    lines = ["schema_version: 1", "services:"]
    for service, repository in services.items():
        lines.append("  {}: {}".format(service, json.dumps(repository, ensure_ascii=False)))
    return "\n".join(lines) + "\n"


def atomic_write(path: Path, content: str) -> None:
    mode = path.stat().st_mode & 0o777
    fd, temporary = tempfile.mkstemp(prefix=".services.yaml.", dir=str(path.parent))
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            handle.write(content)
            handle.flush()
            os.fsync(handle.fileno())
        os.chmod(temporary, mode)
        os.replace(temporary, path)
        directory_fd = os.open(str(path.parent), os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


@contextlib.contextmanager
def exclusive_lock(path: Path) -> Iterable[None]:
    try:
        fd = os.open(str(path), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        raise OnboardingError("BLOCKED", str(path), "同一目标已有接入动作进行中", "等待现有动作结束后重试")
    try:
        os.write(fd, str(os.getpid()).encode("ascii"))
        os.close(fd)
        fd = -1
        yield
    finally:
        if fd >= 0:
            os.close(fd)
        try:
            path.unlink()
        except FileNotFoundError:
            pass


def workspace(args: argparse.Namespace) -> Tuple[Path, Path, Path]:
    raw = Path(args.workspace_root)
    if ".." in raw.parts:
        raise OnboardingError("BLOCKED", "workspace-root", "Workspace 路径不得包含 ..", "提供规范 Workspace 路径")
    root = raw.resolve(strict=True)
    if not root.is_dir():
        raise OnboardingError("BLOCKED", "workspace-root", "Workspace 根不是目录", "提供 Agent Harness 根目录")
    docs = root / "docs"
    system = docs / "system"
    repos = root / "repos"
    config = system / "services.yaml"
    for location, candidate in (("docs", docs), ("docs/system", system), ("repos", repos), ("services.yaml", config)):
        if candidate.is_symlink():
            raise OnboardingError("BLOCKED", location, "Workspace 受控路径不得为符号链接", "恢复 Workspace 内的真实路径")
        try:
            resolved = candidate.resolve(strict=True)
            resolved.relative_to(root)
        except (FileNotFoundError, ValueError):
            raise OnboardingError("BLOCKED", location, "Workspace 受控路径缺失或越界", "恢复 Workspace 内的真实路径")
    if not repos.is_dir():
        raise OnboardingError("BLOCKED", "repos", "repos 必须是普通目录且不得为符号链接", "恢复 Workspace repos/ 目录")
    load_services(config)
    return root, repos, config


def require_workspace_branch(
    binary: str, root: Path, config: Path, action: str
) -> Tuple[str, dict]:
    proc = git(binary, ["symbolic-ref", "--quiet", "--short", "HEAD"], cwd=root)
    if proc.returncode != 0 or not proc.stdout.strip():
        raise OnboardingError(
            "BLOCKED",
            "workspace-branch",
            "Agent Harness 必须位于明确 Branch",
            "切换到用户确认的业务分支后重试",
        )
    branch = proc.stdout.strip()
    item = evidence("workspace-branch:{}".format(branch), "已验证外层 Agent Harness Branch")
    services = load_services(config)
    branch_details = {
        "config": str(config),
        "workspace_branch": branch,
        "services": [],
    }
    if not BUSINESS_BRANCH_RE.fullmatch(branch) and services:
        raise OnboardingError(
            "BLOCKED",
            "services.yaml",
            "非业务分支必须保持空 Service 注册表",
            "把具体 Service 配置保留在 feature/<business-id> 业务分支",
            [item],
            details=branch_details,
        )
    if not BUSINESS_BRANCH_RE.fullmatch(branch) and action == "onboard":
        raise OnboardingError(
            "BLOCKED",
            "workspace-branch",
            "只允许在 feature/<business-id> 业务分支接入项目",
            "从已验证 master 创建或切换到用户确认的 feature/<business-id> 分支",
            [item],
            details=branch_details,
        )
    return branch, item


def git_value(binary: str, repo: Path, args: List[str], location: str) -> str:
    return require_success(git(binary, args, cwd=repo), location, "修复 Repository Git 状态后重试")


def repo_state(
    binary: str,
    root: Path,
    repo: Path,
    service: str,
    repository: str,
    fetch_remote: bool = True,
    enforce_name: bool = True,
) -> Tuple[dict, List[dict]]:
    if repo.is_symlink() or not repo.is_dir() or not (repo / ".git").is_dir() or (repo / ".git").is_symlink():
        raise OnboardingError(
            "BLOCKED", str(repo), "目标必须是具有真实 .git/ 目录的独立 Git Repository", "移除路径冲突或重新接入"
        )
    if repo.resolve().parent != (root / "repos").resolve() or (enforce_name and repo.name != service):
        raise OnboardingError("BLOCKED", str(repo), "Repository 路径超出固定边界", "使用 repos/<service> 固定路径")
    top = Path(git_value(binary, repo, ["rev-parse", "--show-toplevel"], "repo-root")).resolve()
    if top != repo.resolve():
        raise OnboardingError("BLOCKED", str(repo), "Repository 顶层与固定目标不一致", "修复独立 Git Repository")
    origin = git_value(binary, repo, ["remote", "get-url", "origin"], "origin")
    expected_fp = fingerprint(normalize_repository(repository))
    actual_fp = fingerprint(normalize_repository(origin))
    if actual_fp != expected_fp:
        raise OnboardingError("BLOCKED", "origin", "Origin 与 services.yaml 不一致", "恢复配置或 Origin 的唯一正确来源")
    status = git_value(binary, repo, ["status", "--porcelain=v1", "--untracked-files=all"], "repo-status")
    clean = not status
    if not clean:
        raise OnboardingError("BLOCKED", "repo-status", "基准 Repository 存在未提交变更", "先处理基准 Repo 的 tracked/untracked 变更")
    branch, remote_sha, remote_evidence = remote_head(binary, repository)
    current_branch = git_value(binary, repo, ["symbolic-ref", "--quiet", "--short", "HEAD"], "current-branch")
    local_sha = git_value(binary, repo, ["rev-parse", "HEAD"], "local-head").lower()
    if current_branch != branch:
        raise OnboardingError("BLOCKED", "current-branch", "基准 Repository 不在 Remote 默认分支", "切换到默认分支且保持 clean 后重试")
    details = {
        "service": service,
        "repo": str(repo),
        "runbook": str(root / "docs" / "runbooks" / "{}-deployment.md".format(service)),
        "remote_fingerprint": expected_fp,
        "default_branch": branch,
        "local_sha": local_sha,
        "remote_sha": remote_sha,
        "clean": clean,
    }
    items = [remote_evidence, evidence("repo:{}".format(service), "已验证独立 Git、Origin、默认分支、HEAD 与 clean 状态")]
    if not fetch_remote and local_sha != remote_sha:
        raise OnboardingError("BLOCKED", "local-head", "Local HEAD 与 Remote HEAD 不一致", "执行 sync 更新基准 Repository", items, details=details)
    return details, items


def clone_repo(binary: str, root: Path, repos: Path, service: str, repository: str) -> Tuple[dict, List[dict], List[str]]:
    target = repos / service
    temporary = Path(tempfile.mkdtemp(prefix=".onboard-{}-".format(service), dir=str(repos)))
    moved = False
    try:
        branch, _, preflight = remote_head(binary, repository)
        proc = git(
            binary,
            [
                "clone",
                "--no-recurse-submodules",
                "--no-hardlinks",
                "--no-tags",
                "--single-branch",
                "--branch",
                branch,
                "--origin",
                "origin",
                repository,
                str(temporary),
            ],
            timeout=120,
        )
        require_success(proc, "clone", "检查 Repository 访问权限和网络后重试")
        details, items = repo_state(
            binary, root, temporary, service, repository, enforce_name=False
        )
        items.insert(0, preflight)
        if details["local_sha"] != details["remote_sha"]:
            raise OnboardingError("BLOCKED", "clone-head", "Clone HEAD 与 Remote HEAD 不一致", "Remote 稳定后重试", items)
        if target.exists() or target.is_symlink():
            raise OnboardingError("BLOCKED", str(target), "目标路径在 Clone 期间被占用", "检查并发接入或路径冲突")
        os.rename(str(temporary), str(target))
        moved = True
        details, post_items = repo_state(
            binary, root, target, service, repository, fetch_remote=False
        )
        items.extend(post_items)
        items.append(evidence("repo:{}".format(service), "已从配置 Clone 并原子落位 Repository"))
        return details, items, [str(target)]
    except OnboardingError as error:
        if moved:
            error.changed_targets.append(str(target))
        elif temporary.exists():
            try:
                shutil.rmtree(str(temporary))
            except OSError:
                error.status = "FAIL"
                error.cause = "{}；本次 Clone 临时目录清理失败".format(error.cause)
                error.fix = "检查并仅清理已报告的临时目录后重试"
                error.changed_targets.append(str(temporary))
                error.evidence.append(evidence("temp:{}".format(service), "Clone 失败且临时目录仍存在", "file"))
        raise
    except Exception as error:
        changed = []
        if moved:
            changed.append(str(target))
        elif temporary.exists():
            try:
                shutil.rmtree(str(temporary))
            except OSError:
                changed.append(str(temporary))
        raise OnboardingError(
            "FAIL",
            "clone-finalize",
            "Clone 落位发生本地异常：{}".format(type(error).__name__),
            "先执行 inspect；仅处理 changed_targets 中的目标",
            changed_targets=changed,
        )


def sync_existing(binary: str, root: Path, repo: Path, service: str, repository: str) -> Tuple[dict, List[dict], List[str]]:
    details, items = repo_state(binary, root, repo, service, repository)
    branch = details["default_branch"]
    tracking = "refs/remotes/origin/{}".format(branch)
    before_tracking_proc = git(binary, ["rev-parse", "--verify", tracking], cwd=repo)
    before_tracking = before_tracking_proc.stdout.strip().lower() if before_tracking_proc.returncode == 0 else None
    fetch = git(
        binary,
        ["fetch", "--no-tags", "origin", "refs/heads/{0}:{1}".format(branch, tracking)],
        cwd=repo,
        timeout=120,
        reconcile_timeout=True,
    )
    fetched_proc = git(binary, ["rev-parse", "--verify", tracking], cwd=repo)
    fetched = fetched_proc.stdout.strip().lower() if fetched_proc.returncode == 0 else None
    changed = []
    if before_tracking != fetched:
        changed.append("{}#{}".format(repo, tracking))
    items.append(
        evidence(
            "git-fetch:{}".format(service),
            "Fetch 退出码 {}{}；已回读 Tracking Ref".format(
                fetch.returncode, "（超时）" if getattr(fetch, "timed_out", False) else ""
            ),
        )
    )
    if fetch.returncode != 0 or not fetched or not SHA_RE.fullmatch(fetched):
        details["tracking_sha"] = fetched
        uncertain_or_changed = bool(getattr(fetch, "timed_out", False) or changed)
        raise OnboardingError(
            "FAIL" if uncertain_or_changed or fetch.returncode == 0 else "BLOCKED",
            "fetch",
            "Fetch 未成功；已回读 Tracking Ref",
            "恢复 Repository 访问能力后先执行 inspect",
            items,
            changed,
            details,
        )
    try:
        remote_branch, remote_sha, remote_item = remote_head(binary, repository)
    except OnboardingError as error:
        details["tracking_sha"] = fetched
        error.evidence = items + error.evidence
        error.changed_targets = list(dict.fromkeys(changed + error.changed_targets))
        error.details = details
        raise
    items.append(remote_item)
    if remote_branch != branch or fetched != remote_sha:
        raise OnboardingError("BLOCKED", "fetch", "Fetch 期间 Remote HEAD 发生变化", "Remote 稳定后重新执行 sync", items, changed, details)
    local = details["local_sha"]
    if local != remote_sha:
        ancestor = git(binary, ["merge-base", "--is-ancestor", local, remote_sha], cwd=repo)
        if ancestor.returncode != 0:
            raise OnboardingError("BLOCKED", "fast-forward", "Local 分支 ahead 或与 Remote 分叉", "人工核对基准 Repo；禁止 Reset/Rebase", items, changed, details)
        merge = git(
            binary,
            ["merge", "--ff-only", "--no-edit", tracking],
            cwd=repo,
            reconcile_timeout=True,
        )
        observed_head = git(binary, ["rev-parse", "HEAD"], cwd=repo)
        observed_sha = observed_head.stdout.strip().lower() if observed_head.returncode == 0 else None
        observed_status = git(binary, ["status", "--porcelain=v1", "--untracked-files=all"], cwd=repo)
        details["local_sha"] = observed_sha
        details["clean"] = observed_status.returncode == 0 and not observed_status.stdout
        if (
            not observed_sha
            or observed_sha != local
            or observed_status.returncode != 0
            or bool(observed_status.stdout)
        ):
            changed.append(str(repo))
        items.append(
            evidence(
                "git-merge:{}".format(service),
                "fast-forward 退出码 {}{}；已回读 HEAD 与状态".format(
                    merge.returncode, "（超时）" if getattr(merge, "timed_out", False) else ""
                ),
            )
        )
        if merge.returncode != 0:
            raise OnboardingError("FAIL", "fast-forward", "fast-forward 失败，实际 HEAD 已重新读取", "先执行 inspect 并人工处理", items, changed, details)
    try:
        final, final_items = repo_state(
            binary, root, repo, service, repository, fetch_remote=False
        )
    except OnboardingError as error:
        error.evidence = items + error.evidence
        error.changed_targets = list(dict.fromkeys(changed + error.changed_targets))
        if not error.details:
            error.details = details
        raise
    items.extend(final_items)
    if final["local_sha"] != final["remote_sha"]:
        raise OnboardingError("FAIL", "post-sync", "同步后 Local/Remote HEAD 不一致", "先执行 inspect 并人工处理", items, changed, final)
    return final, items, list(dict.fromkeys(changed))


def sync_one(binary: str, root: Path, repos: Path, service: str, repository: str) -> Tuple[dict, List[dict], List[str]]:
    validate_service(service)
    lock = repos / ".repository-onboarding-{}.lock".format(service)
    with exclusive_lock(lock):
        target = repos / service
        if target.is_symlink():
            raise OnboardingError("BLOCKED", str(target), "目标路径是符号链接", "移除符号链接冲突后重试")
        if target.exists():
            return sync_existing(binary, root, target, service, repository)
        return clone_repo(binary, root, repos, service, repository)


def inspect_one(binary: str, root: Path, repos: Path, service: str, repository: str) -> Tuple[dict, List[dict]]:
    validate_service(service)
    target = repos / service
    if not target.exists() and not target.is_symlink():
        raise OnboardingError("BLOCKED", str(target), "配置已登记但本地 Repository 不存在", "执行 sync 物化配置")
    return repo_state(binary, root, target, service, repository, fetch_remote=False)


def select_services(services: Dict[str, str], selected: Optional[str]) -> List[Tuple[str, str]]:
    if selected:
        validate_service(selected)
        if selected not in services:
            raise OnboardingError("BLOCKED", "services.yaml", "Service 未登记", "先执行 onboard 登记项目")
        return [(selected, services[selected])]
    return list(services.items())


def details(config: Path, service_details: List[dict]) -> dict:
    return {"config": str(config), "services": service_details}


def onboard(args: argparse.Namespace, binary: str, root: Path, repos: Path, config: Path) -> dict:
    if not args.service or not args.repository:
        raise OnboardingError("BLOCKED", "input", "onboard 必须提供 service 和 repository", "补齐两个输入")
    validate_service(args.service)
    repository = config_value(args.repository)
    normalized = normalize_repository(repository)
    _, _, preflight = remote_head(binary, repository)
    config_lock = config.parent / ".services.yaml.lock"
    added = False
    config_changed = False
    with exclusive_lock(config_lock):
        services = load_services(config)
        wanted_fp = fingerprint(normalized)
        if args.service in services:
            if fingerprint(normalize_repository(services[args.service])) != wanted_fp:
                raise OnboardingError("BLOCKED", "services.yaml", "Service 已映射到不同 Repository", "使用新 Service ID 或人工确认配置变更", [preflight])
            repository = services[args.service]
        else:
            for other, existing in services.items():
                if fingerprint(normalize_repository(existing)) == wanted_fp:
                    raise OnboardingError("BLOCKED", "services.yaml", "Repository 已映射到 Service {}".format(other), "复用现有 Service ID", [preflight])
            services[args.service] = repository
            atomic_write(config, serialize_services(services))
            added = True
            config_changed = True
    try:
        service_details, items, changed = sync_one(binary, root, repos, args.service, repository)
    except OnboardingError as error:
        if added:
            with exclusive_lock(config_lock):
                current = load_services(config)
                if current.get(args.service) == repository:
                    del current[args.service]
                    atomic_write(config, serialize_services(current))
                    error.evidence.append(evidence("config:services.yaml", "同步失败后已回滚本次 Service 映射", "file"))
                    error.changed_targets.append(str(config))
        error.evidence.insert(0, preflight)
        observed = error.details if error.details.get("service") else None
        error.details = details(config, [observed] if observed else [])
        raise
    changed_targets = ([str(config)] if config_changed else []) + changed
    items.insert(0, preflight)
    if config_changed:
        items.append(evidence("config:services.yaml", "已原子登记 Service Repository", "file"))
    return output(
        "PASS",
        "Repository 已登记并同步；仍需 Workflow 验证 Deployment Runbook",
        list(dict.fromkeys(changed_targets)),
        items,
        next_action="基于真实 Evidence 创建并验证五部分 Deployment Runbook",
        details=details(config, [service_details]),
    )


def sync(args: argparse.Namespace, binary: str, root: Path, repos: Path, config: Path) -> dict:
    services = load_services(config)
    selected = select_services(services, args.service)
    all_details: List[dict] = []
    all_items: List[dict] = []
    all_changed: List[str] = []
    for service, repository in selected:
        try:
            item_details, items, changed = sync_one(binary, root, repos, service, repository)
        except OnboardingError as error:
            error.evidence = all_items + error.evidence
            error.changed_targets = list(dict.fromkeys(all_changed + error.changed_targets))
            error.details = details(config, all_details + ([error.details] if error.details else []))
            raise
        all_details.append(item_details)
        all_items.extend(items)
        all_changed.extend(changed)
    return output(
        "PASS",
        "已同步并验证 {} 个 Repository".format(len(selected)),
        list(dict.fromkeys(all_changed)),
        all_items,
        next_action="检查对应 Deployment Runbook 是否存在且有真实 Evidence",
        details=details(config, all_details),
    )


def inspect(args: argparse.Namespace, binary: str, root: Path, repos: Path, config: Path) -> dict:
    services = load_services(config)
    selected = select_services(services, args.service)
    all_details: List[dict] = []
    all_items: List[dict] = []
    for service, repository in selected:
        try:
            item_details, items = inspect_one(binary, root, repos, service, repository)
        except OnboardingError as error:
            error.evidence = all_items + error.evidence
            error.details = details(config, all_details + ([error.details] if error.details else []))
            raise
        all_details.append(item_details)
        all_items.extend(items)
    return output(
        "PASS",
        "已只读检查 {} 个 Repository".format(len(selected)),
        evidence_items=all_items,
        next_action="检查对应 Deployment Runbook 是否存在且有真实 Evidence",
        details=details(config, all_details),
    )


def parse_args(argv: Optional[List[str]] = None) -> argparse.Namespace:
    parser = JsonParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("action", choices=["onboard", "sync", "inspect"])
    parser.add_argument("--workspace-root", required=True)
    parser.add_argument("--service")
    parser.add_argument("--repository")
    args = parser.parse_args(argv)
    if args.action != "onboard" and args.repository:
        parser.error("--repository 仅用于 onboard")
    return args


def main(argv: Optional[List[str]] = None) -> int:
    try:
        args = parse_args(argv)
        root, repos, config = workspace(args)
        binary = require_git()
        branch, branch_item = require_workspace_branch(binary, root, config, args.action)
        try:
            if args.action == "onboard":
                result = onboard(args, binary, root, repos, config)
            elif args.action == "sync":
                result = sync(args, binary, root, repos, config)
            else:
                result = inspect(args, binary, root, repos, config)
        except OnboardingError as error:
            error.evidence.insert(0, branch_item)
            error.details.setdefault("config", str(config))
            error.details["workspace_branch"] = branch
            raise
        result["evidence"].insert(0, branch_item)
        result["details"]["workspace_branch"] = branch
    except OnboardingError as error:
        result = fail(error)
    except (OSError, UnicodeError) as error:
        result = output(
            "FAIL",
            "本地操作失败",
            error={"location": "local-runtime", "cause": type(error).__name__, "fix": "检查文件系统状态后执行 inspect"},
            next_action="检查文件系统状态后执行 inspect",
        )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
