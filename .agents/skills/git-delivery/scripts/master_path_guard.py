#!/usr/bin/env python3
"""拒绝目标 master 的 Index 跟踪真实 Work Item 实例。"""

import argparse
import datetime
import json
from pathlib import Path
import shutil
import subprocess
import sys


ALLOWED = {
    "work/README.md",
    "work/requirements/README.md",
    "work/bugs/README.md",
    "work/incidents/README.md",
    "work/tech-debt/README.md",
    "work/maintenance/README.md",
}


def output(status, summary, blocked=None):
    return {
        "status": status,
        "summary": summary,
        "changed_targets": [],
        "evidence": [{
            "type": "command-output",
            "source": "git ls-files --cached -z -- work",
            "timestamp": datetime.datetime.now(datetime.timezone.utc).astimezone().isoformat(timespec="seconds"),
            "reference": "blocked_paths={}".format(len(blocked or [])),
            "summary": "检查目标树中已跟踪的 work/ 路径",
        }],
        "error": None if status == "PASS" else {
            "location": "work/",
            "cause": summary,
            "fix": "从目标 master 的 Index 移除 Work Item 实例；仅保留允许的 README",
        },
        "next_action": None if status == "PASS" else "修正精确暂存后重新运行 guard",
        "details": {"blocked_paths": blocked or []},
    }


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--repository-root", required=True)
    parser.add_argument("--target-branch", required=True)
    args = parser.parse_args()
    root = Path(args.repository_root).resolve()
    if shutil.which("git") is None:
        result = output("NOT_CONFIGURED", "Git CLI 未配置")
    elif args.target_branch != "master":
        result = output("PASS", "目标不是 master；允许业务分支跟踪 Work Item 实例")
    elif not root.is_dir():
        result = output("BLOCKED", "Repository 根目录不存在")
    else:
        proc = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "-z", "--", "work"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            check=False,
        )
        if proc.returncode:
            result = output("FAIL", "无法读取目标 Index 的 work/ 路径")
        else:
            tracked = [path.decode("utf-8", "surrogateescape") for path in proc.stdout.split(b"\0") if path]
            blocked = sorted(path for path in tracked if path not in ALLOWED)
            result = output(
                "BLOCKED" if blocked else "PASS",
                "目标 master 跟踪了 Work Item 实例" if blocked else "目标 master 的 work/ 路径仅包含允许的 README",
                blocked,
            )
    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
