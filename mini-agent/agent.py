"""Google Colab 집에서 일하는 미니 Python Agent 실행기.

사용 예:
  1) API 키 없이 가드레일 + 도구 실행 데모 (드라이런):
     python3 mini-agent/agent.py --demo-script --dry-run

  2) 실제 무료 Colab 세션(`agent-house`)에 연결해 데모 실행:
     python3 mini-agent/agent.py --demo-script --session agent-house

  3) Gemini API 키로 자연어 Agent 실행:
     uv run python agent.py --session agent-house --prompt "expenses.csv 분석해서 report.md 업데이트해줘"
"""

from __future__ import annotations

import argparse
import os
import sys
from collections.abc import Callable
from typing import Any

from colab_tools import (
    ColabSandboxConfig,
    ColabSandboxTools,
    SandboxSecurityError,
)


def build_system_instruction(config: ColabSandboxConfig) -> str:
    """Agent에게 Colab 집의 규칙과 허용 경로를 알려주는 시스템 프롬프트."""
    return (
        "당신은 사용자의 로컬 컴퓨터가 아니라 격리된 Google Colab VM 환경에서 일하는 AI Agent입니다.\n"
        f"- 세션 이름: {config.session}\n"
        f"- 임시 작업실(에페메랄): {config.sandbox_dir}\n"
        f"- 영구 작업실(Google Drive): {config.drive_dir}\n\n"
        "규칙:\n"
        "1. 파일 조회, 읽기, 쓰기, 삭제, Python 코드 실행은 반드시 제공된 도구만 사용하세요.\n"
        "2. 허용된 두 디렉터리 바깥의 경로를 읽거나 수정하려고 시도하지 마세요.\n"
        "3. Google Drive 파일을 수정·삭제한 경우 사용자에게 변경 결과를 명확히 보고하세요.\n"
        "4. 도구가 SECURITY_BLOCKED 오류를 반환하면 우회하려 하지 말고 사용자에게 차단 이유를 설명하세요.\n"
    )


def _safe_tool_call(
    label: str,
    fn: Callable[..., dict[str, Any]],
    *args: Any,
    **kwargs: Any,
) -> dict[str, Any]:
    """도구 호출 로그를 출력하고 SandboxSecurityError를 구조화된 응답으로 변환합니다."""
    print(f"  [tool:{label}] args={args} kwargs={kwargs}")
    try:
        return fn(*args, **kwargs)
    except SandboxSecurityError as exc:
        print(f"  [BLOCKED] {exc}")
        return {"ok": False, "error": f"SECURITY_BLOCKED: {exc}"}
    except Exception as exc:  # pragma: no cover - defensive fallback for LLM tool loop
        return {"ok": False, "error": f"TOOL_ERROR: {exc}"}


def build_gemini_tools(tools: ColabSandboxTools) -> list[Callable[..., dict[str, Any]]]:
    """Google GenAI SDK 자동 Function Calling에 전달할 타입 힌트 포함 도구 목록."""

    def list_files(path: str) -> dict[str, Any]:
        """List files and subdirectories inside an allowed Colab sandbox or Drive path."""
        return _safe_tool_call("list_files", tools.list_files, path)

    def read_file(path: str, max_chars: int = 8000) -> dict[str, Any]:
        """Read UTF-8 text from an allowed file in the Colab sandbox or Drive workspace."""
        return _safe_tool_call("read_file", tools.read_file, path, max_chars=max_chars)

    def write_file(path: str, content: str) -> dict[str, Any]:
        """Write UTF-8 text to an allowed file path and flush changes with os.sync()."""
        return _safe_tool_call("write_file", tools.write_file, path, content)

    def delete_path(path: str) -> dict[str, Any]:
        """Delete a file or subdirectory inside the allowed workspace (roots cannot be deleted)."""
        return _safe_tool_call("delete_path", tools.delete_path, path)

    def run_python(code: str) -> dict[str, Any]:
        """Run safe Python code inside /content/sandbox on the Colab VM."""
        return _safe_tool_call("run_python", tools.run_python, code)

    return [list_files, read_file, write_file, delete_path, run_python]


def run_demo_script(tools: ColabSandboxTools) -> int:
    """Gemini API 키 없이도 동작하는 5단계 안전 도구 & 가드레일 시연."""
    drive_dir = tools.config.drive_dir
    note_path = f"{drive_dir}/agent_note.txt"
    mode = "DRY-RUN" if tools.config.dry_run else f"LIVE ({tools.config.session})"
    print(f"=== Colab Agent House Demo Script [{mode}] ===")

    print("\n[1/5] Drive 작업실 목록 조회")
    res1 = tools.list_files(drive_dir)
    print(res1.get("stdout") or res1.get("stderr"))

    print("\n[2/5] report.md 읽기")
    res2 = tools.read_file(f"{drive_dir}/report.md")
    print(res2.get("stdout") or res2.get("stderr"))

    print("\n[3/5] agent_note.txt 새로 쓰기 (os.sync 포함)")
    res3 = tools.write_file(
        note_path,
        "Hello from mini-agent! 이 메모는 Google Drive에 안전하게 저장됩니다.\n",
    )
    print(res3.get("stdout") or res3.get("stderr"))

    print("\n[4/5] 보안 가드레일 테스트: 허용 경계 밖 경로 접근 시도")
    blocked_targets = [
        "/etc/passwd",
        "/content/drive/MyDrive/secret.pdf",
        "/content/sandbox/../etc/shadow",
    ]
    for target in blocked_targets:
        try:
            tools.read_file(target)
            print(f"[UNEXPECTED] 차단에 실패했습니다: {target}", file=sys.stderr)
            return 1
        except SandboxSecurityError as exc:
            print(f"  [차단 성공] {target} -> {exc}")

    print("\n[5/5] 방금 만든 agent_note.txt 삭제 (Drive 휴지통 복구 가능 상태)")
    res5 = tools.delete_path(note_path)
    print(res5.get("stdout") or res5.get("stderr"))

    print("\n=== 데모 완료 ===")
    return 0


def run_gemini_agent(
    tools: ColabSandboxTools,
    model: str,
    prompt: str | None,
) -> int:
    """Gemini Function Calling 루프로 Colab 도구를 자율 실행합니다."""
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except ImportError:
        pass

    api_key = os.environ.get("GEMINI_API_KEY")
    if not api_key:
        print(
            "[ERROR] GEMINI_API_KEY 환경 변수가 없습니다.\n"
            "API 키 없이 테스트하려면 '--demo-script --dry-run'을 사용하거나,\n"
            "mini-agent/.env 파일에 GEMINI_API_KEY를 설정하세요.",
            file=sys.stderr,
        )
        return 1

    try:
        from google import genai
        from google.genai import types
    except ImportError:
        print(
            "[ERROR] 'google-genai' 패키지가 설치되지 않았습니다.\n"
            "mini-agent 디렉터리에서 `uv sync` 또는 `pip install google-genai python-dotenv`를 실행하세요.",
            file=sys.stderr,
        )
        return 1

    client = genai.Client(api_key=api_key)
    chat = client.chats.create(
        model=model,
        config=types.GenerateContentConfig(
            system_instruction=build_system_instruction(tools.config),
            tools=build_gemini_tools(tools),
            temperature=0.2,
        ),
    )

    if prompt:
        print(f"You> {prompt}")
        response = chat.send_message(prompt)
        print(f"\nAgent>\n{response.text}")
        return 0

    print(
        f"=== Colab House Mini Agent ({model} -> session: {tools.config.session}) ===\n"
        "종료하려면 'exit' 또는 'quit'을 입력하세요.\n"
    )
    while True:
        try:
            user_input = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\n종료합니다.")
            break
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            break
        response = chat.send_message(user_input)
        print(f"\nAgent>\n{response.text}\n")

    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Google Colab CLI를 도구로 사용하는 안전한 미니 Python Agent",
    )
    parser.add_argument(
        "--session",
        default=os.environ.get("COLAB_SESSION", "agent-house"),
        help="연결할 Colab CLI 세션 이름 (기본값: agent-house)",
    )
    parser.add_argument(
        "--drive-dir",
        default=os.environ.get(
            "AGENT_DRIVE_DIR", "/content/drive/MyDrive/colab-agent-house"
        ),
        help="허용할 Google Drive 작업실 경로",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("GEMINI_MODEL", "gemini-2.5-flash"),
        help="사용할 Gemini 모델명 (기본값: gemini-2.5-flash)",
    )
    parser.add_argument(
        "--prompt",
        default=None,
        help="단발성으로 실행할 사용자 프롬프트 (미지정 시 대화형 모드)",
    )
    parser.add_argument(
        "--demo-script",
        action="store_true",
        help="Gemini API 키 없이 5단계 안전 도구 & 경로 차단 데모 실행",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="실제 colab exec를 호출하지 않고 실행 명령만 시뮬레이션",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    config = ColabSandboxConfig(
        session=args.session,
        drive_dir=args.drive_dir,
        dry_run=args.dry_run,
    )
    tools = ColabSandboxTools(config)

    if args.demo_script:
        return run_demo_script(tools)
    return run_gemini_agent(tools, model=args.model, prompt=args.prompt)


if __name__ == "__main__":
    raise SystemExit(main())
