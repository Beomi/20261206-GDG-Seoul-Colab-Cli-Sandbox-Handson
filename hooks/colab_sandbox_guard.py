#!/usr/bin/env python3
"""PreToolUse policy for the Colab Agent House workshop."""
import argparse
import json
import os
import re
import shlex
import stat
import sys

WRITE_TOOLS = {"write_file", "edit_file", "write_to_file", "replace_file_content",
               "multi_replace_file_content", "Write", "Edit", "MultiEdit", "NotebookEdit"}
PATH_KEYS = ("Path", "file_path", "TargetFile", "path", "notebook_path")
SHELL_TOOLS = {"run_command", "Bash"}
READ_OPTIONS = {
    "ls": "laAFRrth1di", "pwd": "LP", "rg": "nilsSuvwxFHe", "grep": "EinirlsvwFxHe",
    "cat": "nbsuv", "head": "n", "tail": "n", "wc": "clmw", "tree": "adL",
    "stat": "Lf", "diff": "ruqUiw", "which": "a",
}
WRITE_OPTIONS = {"mkdir": "pv", "touch": "acm", "rm": "firdRv", "cp": "finpv",
                 "mv": "finv", "tee": "ai"}
# Only literal words and explicit operators. Keep quoted operators as arguments.
TOKEN = re.compile(r"""[ \t]+|\n|&&|\|\||>>|[;|>]|'[^']*'|"[^"$`\\!]*"|[\w./:@%+=,~^-]+""")
HEREDOC = re.compile(r"(?P<head>colab[ \t]+exec[ \t]+[^\n<>]*)<<[ \t]*'(?P<tag>[A-Za-z_]\w*)'[ \t]*\n")


class Denied(ValueError):
    pass


def value_string(value):
    if not isinstance(value, str) or not value.strip() or "\0" in value:
        raise Denied("비어 있거나 잘못된 문자열 인자")
    return value


def inside(path, base, root):
    value_string(path)
    resolved = os.path.realpath(os.path.join(base, os.path.expanduser(path)))
    if path.startswith("~") or os.path.commonpath((root, resolved)) != root:
        raise Denied(f"프로젝트 밖 경로: {path}")
    return resolved


def write_target(path, base, root):
    resolved = inside(path, base, root)
    try:
        info = os.stat(resolved)
    except FileNotFoundError:
        return resolved
    # Another hard link can expose the same inode outside the project.
    if stat.S_ISREG(info.st_mode) and info.st_nlink > 1:
        raise Denied(f"여러 경로가 공유하는 파일: {path}")
    return resolved


def check_options(args, letters, extra=()):
    for arg in args:
        if arg.startswith("-") and arg not in ("-", "--", *extra):
            if not re.fullmatch(f"-[{letters}0-9]+", arg):
                raise Denied(f"로컬에서 허용되지 않은 옵션: {arg}")


def check_colab(args, base, root):
    # These commands can materialize remote results on the local machine.
    if not args:
        return
    if args[0] == "--auth=adc":
        args = args[1:]
        if not args:
            raise Denied("Colab 하위 명령 누락")
    sub, *rest = args
    if sub.startswith("-") and args not in (["--help"], ["--version"], ["-h"]):
        raise Denied("Colab 하위 명령을 먼저 지정하세요")
    if sub in {"exec", "log", "download"}:
        operands = []
        it = iter(rest)
        for arg in it:
            flag, eq, val = arg.partition("=")
            if flag in {"-s", "--session", "--timeout", "-f", "--file", "-c", "--code", "-o", "--output",
                        "--output-image"}:
                val = val if eq else next(it, "")
                value_string(val)
                if flag in {"-f", "--file"} and re.match(r"^/(?:var/)?tmp(?:/|$)", val):
                    raise Denied("로컬 임시 스크립트 사용")
                if flag in {"-o", "--output", "--output-image"}:
                    write_target(val, base, root)
            elif arg.startswith("-") and arg not in {"--help", "-h", "--json", "--no-history"}:
                raise Denied(f"확인할 수 없는 Colab 옵션: {arg}")
            else:
                operands.append(arg)
        if sub == "download":
            if len(operands) != 2:
                raise Denied("download의 로컬 대상 파일을 명시하세요")
            target = write_target(operands[1], base, root)
            if os.path.isdir(target):
                write_target(os.path.basename(operands[0]), target, root)


def check_command(words, base, root):
    if not words:
        raise Denied("명령이 비어 있습니다")
    cmd, *args = words
    if cmd == "colab":
        check_colab(args, base, root)
        return
    if any(re.search(r"(?:^|=)/(?:var/)?tmp(?:/|$)", arg) for arg in words):
        raise Denied("로컬 임시 경로 사용")
    if cmd in WRITE_OPTIONS:
        check_options(args, WRITE_OPTIONS[cmd])
        paths = [write_target(arg, base, root) for arg in args if not arg.startswith("-")]
        if cmd in {"mv", "cp"} and paths and os.path.isdir(paths[-1]):
            for source in args:
                if not source.startswith("-"):
                    write_target(os.path.basename(source.rstrip("/")), paths[-1], root)
    elif cmd in READ_OPTIONS:
        check_options(args, READ_OPTIONS[cmd], ("--files", "--hidden") if cmd == "rg" else ())
    elif cmd == "find":
        for arg in args:
            if arg.startswith("-") and arg not in {"-name", "-iname", "-type", "-print",
                                                    "-maxdepth", "-mindepth", "-path"}:
                raise Denied(f"읽기 전용 find 조건만 허용: {arg}")
    elif cmd == "git" and args and args[0] in {"status", "diff", "log", "show", "ls-files",
                                               "rev-parse"}:
        check_options(args[1:], "sbpu", ("--short", "--branch", "--oneline", "--stat",
                                        "--name-only", "--cached", "--staged", "--show-toplevel"))
    elif cmd != "echo":
        raise Denied(f"로컬 실행 제한: {cmd}")


def check_shell(command, base, root):
    command = value_string(command).strip(" \t\n")
    match = HEREDOC.match(command)
    if match:
        body = command[match.end():].split("\n")
        if match["tag"] not in body or body.index(match["tag"]) != len(body) - 1:
            raise Denied("Colab heredoc 종료 후 로컬 명령은 별도로 호출하세요")
        command = match["head"]
        if any(c in command for c in ";&|'"):
            raise Denied("Colab heredoc은 단독 명령으로 호출하세요")

    segments = []
    words = []
    redirect = False
    pos = 0
    while pos < len(command):
        token = TOKEN.match(command, pos)
        if not token:
            raise Denied("로컬에서 해석할 수 없는 셸 구문")
        raw = token[0]
        pos = token.end()
        if raw[0] in " \t":
            continue
        if raw in {"&&", "||", ";", "|", "\n", ">", ">>"}:
            if redirect:
                raise Denied("리다이렉션 대상 누락")
            if raw in {">", ">>"}:
                redirect = True
            else:
                segments.append(words)
                words = []
            continue
        # Adjacent quoted/unquoted fragments are one shell word. Reject ambiguous forms.
        if pos < len(command) and command[pos] not in " \t\n;&|>":
            raise Denied("복합 셸 인자는 별도 호출로 분리하세요")
        word = raw[1:-1] if raw[0] in "'\"" else raw
        if raw.startswith("="):
            raise Denied("셸 경로 확장은 원격에서 실행하세요")
        if redirect:
            write_target(word, base, root)
            redirect = False
        else:
            words.append(word)
    if redirect:
        raise Denied("리다이렉션 대상 누락")
    segments.append(words)
    for words in segments:
        if len(segments) > 1 and words[:1] == ["mv"]:
            raise Denied("이동 후 경로를 다시 검사할 수 있도록 mv는 별도로 호출하세요")
        check_command(words, base, root)


def inspect(payload, client):
    workspaces = payload.get("workspacePaths", [])
    if not isinstance(workspaces, list):
        raise Denied("workspacePaths 형식 오류")
    candidate = (os.environ.get("COLAB_GUARD_PROJECT_ROOT")
                 or (value_string(workspaces[0]) if workspaces else None)
                 or payload.get("cwd") or os.getcwd())
    root = os.path.realpath(value_string(candidate))
    if client == "agy":
        name, args = payload["toolCall"]["name"], payload["toolCall"]["args"]
    else:
        name, args = payload["tool_name"], payload["tool_input"]
    value_string(name)
    if not isinstance(args, dict):
        raise Denied("도구 인자 형식 오류")
    if name in WRITE_TOOLS:
        paths = [args[key] for key in PATH_KEYS if key in args]
        if not paths:
            raise Denied("파일 경로 누락")
        base = inside(payload.get("cwd") or root, root, root)
        for path in paths:
            write_target(path, base, root)
    if name in SHELL_TOOLS:
        base = inside(payload.get("cwd") or root, root, root)
        if "Cwd" in args and "cwd" in args:
            raise Denied("실행 디렉터리를 하나만 지정하세요")
        for key in ("Cwd", "cwd"):
            if key in args:
                base = inside(args[key], base, root)
        commands = [args[key] for key in ("CommandLine", "command") if key in args]
        if len(commands) != 1:
            raise Denied("실행 명령을 하나만 지정하세요")
        check_shell(commands[0], base, root)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--client", choices=("auto", "agy", "claude"), default="auto")
    client = parser.parse_args().client
    reason = None
    try:
        payload = json.load(sys.stdin)
        if client == "auto":
            client = "claude" if "tool_name" in payload or "tool_input" in payload else "agy"
        inspect(payload, client)
    except Exception as exc:
        detail = str(exc) if isinstance(exc, Denied) else "훅 입력을 확인할 수 없습니다"
        session = shlex.quote(os.environ.get("COLAB_GUARD_SESSION") or "agent-house")
        reason = f"{detail}. 임시 작업은 원격 /content/sandbox에서 실행하세요: colab exec -s {session} -f <script.py>"
    decision = "deny" if reason else "allow"
    if client == "claude":
        output = {"hookEventName": "PreToolUse", "permissionDecision": decision}
        if reason:
            output["permissionDecisionReason"] = reason
        result = {"hookSpecificOutput": output}
    else:
        result = {"decision": decision}
        if reason:
            result["reason"] = reason
    print(json.dumps(result))


if __name__ == "__main__":
    main()
