"""mini-agent 경로 가드레일 및 ColabSandboxTools 단위 테스트."""

from __future__ import annotations

import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

MINI_AGENT_DIR = Path(__file__).resolve().parents[1]
if str(MINI_AGENT_DIR) not in sys.path:
    sys.path.insert(0, str(MINI_AGENT_DIR))

import agent  # noqa: E402
from colab_tools import (  # noqa: E402
    ColabSandboxConfig,
    ColabSandboxTools,
    SandboxSecurityError,
    check_python_code_safety,
    validate_remote_path,
)

ALLOWED_ROOTS = (
    "/content/sandbox",
    "/content/drive/MyDrive/colab-agent-house",
)


class ValidateRemotePathTests(unittest.TestCase):
    def test_accepts_valid_sandbox_and_drive_paths(self) -> None:
        self.assertEqual(
            validate_remote_path("/content/sandbox", ALLOWED_ROOTS),
            "/content/sandbox",
        )
        self.assertEqual(
            validate_remote_path("/content/sandbox/a/../b.txt", ALLOWED_ROOTS),
            "/content/sandbox/b.txt",
        )
        self.assertEqual(
            validate_remote_path(
                "/content/drive/MyDrive/colab-agent-house/data/expenses.csv",
                ALLOWED_ROOTS,
            ),
            "/content/drive/MyDrive/colab-agent-house/data/expenses.csv",
        )

    def test_rejects_relative_and_traversal_paths(self) -> None:
        for bad_path in (
            "",
            "   ",
            "relative/file.txt",
            "/etc/passwd",
            "/content/sandbox/../etc/passwd",
            "/content/drive/MyDrive/colab-agent-house/../../secret.txt",
            "/content/sandbox\x00evil",
        ):
            with self.subTest(bad_path=bad_path):
                with self.assertRaises(SandboxSecurityError):
                    validate_remote_path(bad_path, ALLOWED_ROOTS)

    def test_rejects_sibling_prefix_bypass_and_personal_drive(self) -> None:
        for bad_path in (
            "/content/sandbox-evil/a.txt",
            "/content/drive/MyDrive/colab-agent-house2/a.txt",
            "/content/drive/MyDrive/personal.pdf",
            "/content/drive/MyDrive",
        ):
            with self.subTest(bad_path=bad_path):
                with self.assertRaises(SandboxSecurityError):
                    validate_remote_path(bad_path, ALLOWED_ROOTS)

    def test_rejects_root_modification_when_allow_root_false(self) -> None:
        for root in ALLOWED_ROOTS:
            with self.subTest(root=root):
                with self.assertRaises(SandboxSecurityError):
                    validate_remote_path(root, ALLOWED_ROOTS, allow_root=False)


class CheckPythonCodeSafetyTests(unittest.TestCase):
    def test_allows_safe_code_inside_allowed_roots(self) -> None:
        safe_code = (
            "import pandas as pd\n"
            "df = pd.read_csv('/content/drive/MyDrive/colab-agent-house/data/expenses.csv')\n"
            "print(df['amount_krw'].sum())\n"
        )
        check_python_code_safety(safe_code, ALLOWED_ROOTS)

    def test_blocks_dangerous_rm_and_outside_drive_references(self) -> None:
        dangerous_snippets = [
            "",
            "import os; os.system('rm -rf /')",
            "import os; os.system('rm -rf /content/drive')",
            "open('/content/drive/MyDrive/bank.csv').read()",
        ]
        for snippet in dangerous_snippets:
            with self.subTest(snippet=snippet):
                with self.assertRaises(SandboxSecurityError):
                    check_python_code_safety(snippet, ALLOWED_ROOTS)


class ColabSandboxToolsTests(unittest.TestCase):
    def test_dry_run_builds_expected_command_without_subprocess(self) -> None:
        tools = ColabSandboxTools(ColabSandboxConfig(session="demo-sess", dry_run=True))
        res = tools.list_files("/content/drive/MyDrive/colab-agent-house")
        self.assertTrue(res["ok"])
        self.assertTrue(res["dry_run"])
        self.assertEqual(
            res["command"],
            ["colab", "exec", "-s", "demo-sess", "--timeout", "30"],
        )

    @patch("colab_tools.subprocess.run")
    def test_write_file_escapes_quotes_and_newlines_via_json(
        self, mock_run: unittest.mock.MagicMock
    ) -> None:
        mock_run.return_value = subprocess.CompletedProcess(
            args=[], returncode=0, stdout="Wrote 20 chars\n", stderr=""
        )
        tools = ColabSandboxTools(ColabSandboxConfig(session="agent-house"))
        payload = 'line1 "quoted"\nline2 \'single\''
        res = tools.write_file(
            "/content/drive/MyDrive/colab-agent-house/note.txt", payload
        )

        self.assertTrue(res["ok"])
        mock_run.assert_called_once()
        _, kwargs = mock_run.call_args
        self.assertIn("os.sync()", kwargs["input"])
        self.assertIn('"line1 \\"quoted\\"\\nline2 \'single\'"', kwargs["input"])

    @patch("colab_tools.subprocess.run", side_effect=FileNotFoundError)
    def test_missing_colab_binary_returns_actionable_error(
        self, _mock_run: unittest.mock.MagicMock
    ) -> None:
        tools = ColabSandboxTools(ColabSandboxConfig(colab_bin="missing-colab"))
        res = tools.read_file("/content/sandbox/README.txt")
        self.assertFalse(res["ok"])
        self.assertEqual(res["returncode"], 127)
        self.assertIn("google-colab-cli", res["stderr"])

    def test_demo_script_dry_run_smoke(self) -> None:
        exit_code = agent.main(["--demo-script", "--dry-run"])
        self.assertEqual(exit_code, 0)


if __name__ == "__main__":
    unittest.main()
