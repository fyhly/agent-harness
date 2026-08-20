#!/usr/bin/env python3
"""最小验收 master path guard。"""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("master_path_guard.py")
ALLOWED = (
    "work/README.md",
    "work/requirements/README.md",
    "work/bugs/README.md",
    "work/incidents/README.md",
    "work/tech-debt/README.md",
    "work/maintenance/README.md",
)


class MasterPathGuardTest(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="master-path-guard-")
        self.repo = Path(self.temporary.name)
        self.git("init")
        self.git("config", "user.email", "test@example.invalid")
        self.git("config", "user.name", "Test")

    def tearDown(self):
        self.temporary.cleanup()

    def git(self, *args):
        proc = subprocess.run(["git", "-C", str(self.repo), *args], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def invoke(self, target):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "--repository-root", str(self.repo), "--target-branch", target],
            capture_output=True,
            text=True,
        )
        result = json.loads(proc.stdout)
        self.assertEqual(proc.returncode == 0, result["status"] == "PASS")
        return result

    def test_master_allows_only_protocol_readmes(self):
        for path in ALLOWED:
            target = self.repo / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("# Protocol\n", encoding="utf-8")
        self.git("add", "work")
        self.assertEqual(self.invoke("master")["status"], "PASS")

    def test_master_rejects_tracked_and_staged_instances_but_business_allows_them(self):
        tracked = self.repo / "work/requirements/REQ-20260820-example/requirement.md"
        tracked.parent.mkdir(parents=True)
        tracked.write_text("tracked\n", encoding="utf-8")
        self.git("add", str(tracked.relative_to(self.repo)))
        self.git("commit", "-m", "tracked instance")
        staged = self.repo / "work/bugs/BUG-001/bug.md"
        staged.parent.mkdir(parents=True)
        staged.write_text("staged\n", encoding="utf-8")
        self.git("add", str(staged.relative_to(self.repo)))
        blocked = self.invoke("master")
        self.assertEqual(blocked["status"], "BLOCKED")
        self.assertEqual(
            blocked["details"]["blocked_paths"],
            ["work/bugs/BUG-001/bug.md", "work/requirements/REQ-20260820-example/requirement.md"],
        )
        self.assertEqual(self.invoke("feature/example")["status"], "PASS")


if __name__ == "__main__":
    unittest.main(verbosity=2)
