import json
import os
import shlex
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import colab_sandbox_guard as guard


SCRIPT = Path(guard.__file__).resolve()


class PolicyTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name, "project")
        self.root.mkdir()
        self.outside = self.root.parent / "project-other"
        self.outside.mkdir()
        (self.root / "link").symlink_to(self.outside, target_is_directory=True)
        outside_file = self.outside / "shared.txt"
        outside_file.touch()
        os.link(outside_file, self.root / "shared.txt")
        env = patch.dict(os.environ, COLAB_GUARD_PROJECT_ROOT=str(self.root))
        env.start()
        self.addCleanup(env.stop)

    def check(self, name, args, **metadata):
        guard.inspect({"tool_name": name, "tool_input": args, **metadata}, "claude")

    def test_file_tools_and_path_aliases(self):
        for name in guard.WRITE_TOOLS:
            for key in guard.PATH_KEYS:
                with self.subTest(name=name, key=key):
                    self.check(name, {key: "docs/new file.md"})
                    for path in ("/tmp/a.py", "../escape.py", "~/.bashrc",
                                 str(self.outside / "x"), "link/x", "shared.txt"):
                        with self.subTest(path=path), self.assertRaises(guard.Denied):
                            self.check(name, {key: path})

    def test_file_tool_working_directory(self):
        nested = self.root / "docs"
        nested.mkdir()
        for name in guard.WRITE_TOOLS:
            with self.subTest(name=name):
                self.check(name, {"file_path": "../README.md"}, cwd=str(nested))
                with self.assertRaises(guard.Denied):
                    self.check(name, {"file_path": "../../escape.md"}, cwd=str(nested))

    def test_root_precedence(self):
        payload = {"toolCall": {"name": "write_file", "args": {"Path": str(self.root / "ok")}},
                   "cwd": str(self.root), "workspacePaths": [str(self.outside)]}
        guard.inspect(payload, "agy")
        with patch.dict(os.environ, COLAB_GUARD_PROJECT_ROOT=""):
            with self.assertRaises(guard.Denied):
                guard.inspect(payload, "agy")
            payload["workspacePaths"] = [str(self.root)]
            guard.inspect(payload, "agy")
            del payload["workspacePaths"]
            guard.inspect(payload, "agy")
            del payload["cwd"]
            with patch.object(os, "getcwd", return_value=str(self.root)):
                guard.inspect(payload, "agy")

    def test_allowed_commands(self):
        for command in ("git status", "ls -la", "find . -name '*.md'", "rg --files",
                        "mkdir -p docs && touch 'docs/my file'", "cp notes docs/copy",
                        "mv a b", "rm -f a", "echo a >> log", "cat README.md | wc -l",
                        "colab sessions && git status", "colab exec -s agent-house -f run.py",
                        "colab exec -s agent-house <<'PY'\nprint('/tmp; $HOME')\nPY",
                        "colab download -s agent-house /content/sandbox/out.txt ./out.txt"):
            with self.subTest(command=command):
                self.check("Bash", {"command": command})

    def test_denied_commands(self):
        compute = ("python", "python3", "pytest", "uv run", "uv pip", "pip", "pip3", "conda",
                   "mamba", "jupyter", "ipython", "node", "npm", "npx", "pnpm", "yarn",
                   "Rscript", "julia", "cargo", "go run", "make", "gcc", "g++", "clang",
                   "ffmpeg", "docker", "mktemp")
        for command in (*compute, "python3 train.py", "uv run pytest", "pip install pandas",
                        "touch /tmp/x", "echo a > /tmp/x", "tee link/log", "cp a ../dest",
                        "mv ../src .", "rm ~/.bashrc", "mkdir /var/tmp/a", "cat /tmp/x",
                        "colab sessions && python3 evil.py", "colab sessions;python train.py",
                        "colab sessions | node", "colab sessions\nmake", "echo a >> link/log",
                        "colab exec <<'PY'\npass\nPY\npython local.py", "echo $(pwd)",
                        "find . -delete", "git diff --output=../dest", "colab log -o ../out",
                        "colab download -s agent-house /content/sandbox/x link/x"):
            with self.subTest(command=command), self.assertRaises(guard.Denied):
                self.check("Bash", {"command": command})

    def test_shell_working_directory(self):
        nested = self.root / "docs"
        nested.mkdir()
        self.check("Bash", {"command": "touch ../ok"}, cwd=str(nested))
        with self.assertRaises(guard.Denied):
            self.check("Bash", {"command": "touch relative", "Cwd": str(self.outside)})
        with self.assertRaises(guard.Denied):
            self.check("Bash", {"command": "touch ../../escape"}, cwd=str(nested))


class ProtocolTests(unittest.TestCase):
    def invoke(self, data, client):
        cmd = [sys.executable, str(SCRIPT)]
        if client != "auto":
            cmd += ["--client", client]
        result = subprocess.run(cmd, input=data, text=True, capture_output=True, check=True,
                                env={**os.environ, "COLAB_GUARD_PROJECT_ROOT": os.getcwd(),
                                     "COLAB_GUARD_SESSION": "lab-session"})
        self.assertEqual(result.stderr, "")
        return json.loads(result.stdout)

    def test_native_and_auto_protocols(self):
        for native in ("agy", "claude"):
            for client in (native, "auto"):
                for command, decision in (("git status", "allow"), ("uv run pytest", "deny")):
                    with self.subTest(native=native, client=client, command=command):
                        if native == "agy":
                            payload = {"toolCall": {"name": "run_command",
                                                    "args": {"CommandLine": command}}}
                        else:
                            payload = {"tool_name": "Bash", "tool_input": {"command": command}}
                        result = self.invoke(json.dumps(payload), client)
                        if native == "claude":
                            result = result["hookSpecificOutput"]
                            self.assertEqual(result.pop("hookEventName"), "PreToolUse")
                            actual = result.pop("permissionDecision")
                            reason_key = "permissionDecisionReason"
                        else:
                            actual = result.pop("decision")
                            reason_key = "reason"
                        self.assertEqual(actual, decision)
                        if decision == "deny":
                            reason = result.pop(reason_key)
                            self.assertIn("colab exec -s lab-session -f", reason)
                            self.assertIn("/content/sandbox", reason)
                        self.assertEqual(result, {})

    def test_template_entry_points(self):
        root = SCRIPT.parent.parent
        with tempfile.TemporaryDirectory() as tmp:
            project = Path(tmp)
            (project / "hooks").symlink_to(root / "hooks", target_is_directory=True)
            (project / ".agents").mkdir()
            for client in ("agy", "claude"):
                with self.subTest(client=client):
                    if client == "agy":
                        config = json.loads((SCRIPT.parent / "agy-hooks.json").read_text())
                        rule = config["colab-sandbox-guard"]["PreToolUse"][0]
                        payload = {"toolCall": {"name": "run_command", "args": {"command": "ls"}}}
                        cwd = project / ".agents"
                        tool = "run_command"
                    else:
                        config = json.loads((SCRIPT.parent / "claude-settings.json").read_text())
                        rule = config["hooks"]["PreToolUse"][0]
                        payload = {"tool_name": "Bash", "tool_input": {"command": "ls"}}
                        cwd = project
                        tool = "Bash"
                    self.assertRegex(tool, rule["matcher"])
                    result = subprocess.run(shlex.split(rule["hooks"][0]["command"]),
                                            input=json.dumps(dict(payload, cwd=str(project))),
                                            cwd=cwd, text=True, capture_output=True, check=True,
                                            env={**os.environ, "COLAB_GUARD_PROJECT_ROOT": str(project)})
                    reply = json.loads(result.stdout)
                    if client == "agy":
                        self.assertEqual(reply, {"decision": "allow"})
                    else:
                        self.assertEqual(reply["hookSpecificOutput"]["permissionDecision"], "allow")

    def test_invalid_input_denied(self):
        for raw in ("{", "null", "{}", '{"tool_name":"Write","tool_input":{}}'):
            with self.subTest(raw=raw):
                result = self.invoke(raw, "claude")["hookSpecificOutput"]
                self.assertEqual(result["permissionDecision"], "deny")
                self.assertIn("permissionDecisionReason", result)
        self.assertEqual(self.invoke("{", "agy")["decision"], "deny")


if __name__ == "__main__":
    unittest.main()
