"""Google Colab CLI Tool Wrapper with remote path and code safety guardrails.

이 모듈은 표준 라이브러리만으로 동작하며, AI Agent가 로컬 PC 대신
격리된 Google Colab VM(/content/sandbox)과 전용 Drive 폴더
(/content/drive/MyDrive/colab-agent-house) 안에서만 작업하도록 강제합니다.
"""

from __future__ import annotations

import json
import posixpath
import re
import subprocess
from collections.abc import Sequence
from dataclasses import dataclass
from typing import Any


class SandboxSecurityError(ValueError):
    """허용된 Colab 샌드박스/Drive 작업실 경계를 벗어난 접근 시 발생합니다."""


@dataclass(frozen=True)
class ColabSandboxConfig:
    """Colab 샌드박스 세션 및 허용 경로 설정."""

    session: str = "agent-house"
    sandbox_dir: str = "/content/sandbox"
    drive_dir: str = "/content/drive/MyDrive/colab-agent-house"
    timeout: int = 30
    dry_run: bool = False
    colab_bin: str = "colab"

    @property
    def allowed_roots(self) -> tuple[str, ...]:
        """정규화된 허용 루트 경로 튜플을 반환합니다."""
        return (
            posixpath.normpath(self.sandbox_dir),
            posixpath.normpath(self.drive_dir),
        )


def validate_remote_path(
    path: str,
    allowed_roots: Sequence[str],
    *,
    allow_root: bool = True,
) -> str:
    """원격 POSIX 경로가 허용된 루트 디렉터리 내부에 있는지 검증합니다.

    Args:
        path: 검증할 원격 파일/디렉터리 경로.
        allowed_roots: 접근을 허용할 루트 디렉터리 목록.
        allow_root: False이면 루트 디렉터리 자체를 지정할 때 차단합니다(삭제 보호용).

    Returns:
        정규화된 안전한 원격 경로.

    Raises:
        SandboxSecurityError: 상대 경로, 상위 디렉터리 탈출, 허용 범위 밖 경로인 경우.
    """
    if not isinstance(path, str) or not path.strip():
        raise SandboxSecurityError("경로는 비어 있을 수 없습니다.")
    if not path.startswith("/"):
        raise SandboxSecurityError(
            f"상대 경로는 허용되지 않습니다: {path!r}. 절대 경로를 사용하세요."
        )
    if "\x00" in path:
        raise SandboxSecurityError("경로에 NUL 바이트를 포함할 수 없습니다.")

    normalized = posixpath.normpath(path)
    normalized_roots = [posixpath.normpath(root) for root in allowed_roots]

    matched_root: str | None = None
    for root in normalized_roots:
        if normalized == root or normalized.startswith(root + "/"):
            matched_root = root
            break

    if matched_root is None:
        raise SandboxSecurityError(
            f"허용된 작업실 밖의 경로입니다: {normalized!r}. "
            f"허용 루트: {normalized_roots}"
        )

    if not allow_root and normalized in normalized_roots:
        raise SandboxSecurityError(
            f"작업실 루트 디렉터리 자체는 삭제하거나 변경할 수 없습니다: {normalized!r}"
        )

    return normalized


_DANGEROUS_SHELL_RE = re.compile(
    r"rm\s+-[a-zA-Z]*[rf][a-zA-Z]*\s+(?:/|\"/\"|'/'|/content/drive)(?=[\s'\"`;)]|$)",
    re.IGNORECASE,
)
_DRIVE_ROOT_REF_RE = re.compile(r"/content/drive(?:/MyDrive)?(?:/[^\s'\"`)]*)?")


def check_python_code_safety(code: str, allowed_roots: Sequence[str]) -> None:
    """`run_python`으로 전달된 코드에 명백히 위험한 패턴이 없는지 점검합니다.

    참고: 이 검사는 실수 방지용 심층 방어(defense-in-depth) 계층이며,
    근본적인 보안 경계는 Colab VM 격리 + 전용 Google 서브 계정 분리입니다.
    """
    if not isinstance(code, str) or not code.strip():
        raise SandboxSecurityError("실행할 Python 코드가 비어 있습니다.")

    if _DANGEROUS_SHELL_RE.search(code):
        raise SandboxSecurityError(
            "루트(/) 또는 전체 Drive(/content/drive)를 파괴할 수 있는 명령 패턴이 감지되었습니다."
        )

    normalized_roots = [posixpath.normpath(root) for root in allowed_roots]
    drive_roots = [r for r in normalized_roots if r.startswith("/content/drive/")]

    for match in _DRIVE_ROOT_REF_RE.finditer(code):
        ref = posixpath.normpath(match.group(0))
        if any(ref == dr or ref.startswith(dr + "/") for dr in drive_roots):
            continue
        raise SandboxSecurityError(
            f"허용된 Drive 작업실 밖의 Drive 경로 참조가 감지되었습니다: {ref!r}"
        )


class ColabSandboxTools:
    """`colab exec`를 안전하게 감싼 Agent용 원격 파일·코드 실행 도구 모음."""

    def __init__(self, config: ColabSandboxConfig | None = None) -> None:
        self.config = config or ColabSandboxConfig()

    def exec_python_raw(
        self,
        code: str,
        timeout: int | None = None,
    ) -> dict[str, Any]:
        """검증된 Python 코드를 `colab exec`로 원격 Colab 세션에 전달해 실행합니다."""
        effective_timeout = self.config.timeout if timeout is None else timeout
        cmd = [
            self.config.colab_bin,
            "exec",
            "-s",
            self.config.session,
            "--timeout",
            str(effective_timeout),
        ]

        if self.config.dry_run:
            return {
                "ok": True,
                "dry_run": True,
                "command": cmd,
                "stdout": f"[dry-run] would execute {len(code)} chars via {' '.join(cmd)}",
                "stderr": "",
                "returncode": 0,
            }

        try:
            proc = subprocess.run(
                cmd,
                input=code,
                text=True,
                capture_output=True,
                check=False,
            )
        except FileNotFoundError:
            return {
                "ok": False,
                "dry_run": False,
                "command": cmd,
                "stdout": "",
                "stderr": (
                    f"{self.config.colab_bin!r} 실행 파일을 찾을 수 없습니다. "
                    "`uv tool install google-colab-cli`로 설치했는지 확인하세요."
                ),
                "returncode": 127,
            }

        return {
            "ok": proc.returncode == 0,
            "dry_run": False,
            "command": cmd,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "returncode": proc.returncode,
        }

    def list_files(self, path: str) -> dict[str, Any]:
        """허용된 원격 디렉터리의 파일/하위 폴더 목록을 조회합니다."""
        safe_path = validate_remote_path(path, self.config.allowed_roots)
        code = (
            "import json, os\n"
            f"target = {json.dumps(safe_path)}\n"
            "if not os.path.exists(target):\n"
            "    print(json.dumps({'exists': False, 'entries': []}))\n"
            "elif os.path.isfile(target):\n"
            "    print(json.dumps({'exists': True, 'type': 'file', 'entries': [os.path.basename(target)]}))\n"
            "else:\n"
            "    items = []\n"
            "    for name in sorted(os.listdir(target)):\n"
            "        full = os.path.join(target, name)\n"
            "        items.append({'name': name, 'is_dir': os.path.isdir(full)})\n"
            "    print(json.dumps({'exists': True, 'type': 'dir', 'entries': items}, ensure_ascii=False))\n"
        )
        result = self.exec_python_raw(code)
        result["path"] = safe_path
        return result

    def read_file(self, path: str, max_chars: int = 8000) -> dict[str, Any]:
        """허용된 원격 파일 내용을 UTF-8 텍스트로 읽어옵니다."""
        safe_path = validate_remote_path(path, self.config.allowed_roots)
        if max_chars <= 0:
            raise ValueError("max_chars는 1 이상의 정수여야 합니다.")

        code = (
            "from pathlib import Path\n"
            f"p = Path({json.dumps(safe_path)})\n"
            f"limit = {int(max_chars)}\n"
            "if not p.exists():\n"
            "    raise FileNotFoundError(f'No such file: {p}')\n"
            "text = p.read_text(encoding='utf-8', errors='replace')\n"
            "truncated = len(text) > limit\n"
            "print(text[:limit])\n"
            "if truncated:\n"
            "    print(f'\\n...[truncated {len(text) - limit} chars]')\n"
        )
        result = self.exec_python_raw(code)
        result["path"] = safe_path
        return result

    def write_file(self, path: str, content: str) -> dict[str, Any]:
        """허용된 원격 경로에 UTF-8 파일을 생성/덮어쓰고 `os.sync()`로 플러시합니다."""
        safe_path = validate_remote_path(
            path,
            self.config.allowed_roots,
            allow_root=False,
        )
        code = (
            "import os\n"
            "from pathlib import Path\n"
            f"p = Path({json.dumps(safe_path)})\n"
            f"content = {json.dumps(content)}\n"
            "p.parent.mkdir(parents=True, exist_ok=True)\n"
            "p.write_text(content, encoding='utf-8')\n"
            "os.sync()\n"
            "print(f'Wrote {len(content)} chars to {p}')\n"
        )
        result = self.exec_python_raw(code)
        result["path"] = safe_path
        return result

    def delete_path(self, path: str) -> dict[str, Any]:
        """허용된 원격 파일 또는 하위 폴더를 삭제합니다(루트 자체 삭제는 차단)."""
        safe_path = validate_remote_path(
            path,
            self.config.allowed_roots,
            allow_root=False,
        )
        code = (
            "import os, shutil\n"
            "from pathlib import Path\n"
            f"p = Path({json.dumps(safe_path)})\n"
            "if not p.exists():\n"
            "    print(f'Not found (nothing deleted): {p}')\n"
            "elif p.is_dir():\n"
            "    shutil.rmtree(p)\n"
            "    os.sync()\n"
            "    print(f'Deleted directory: {p}')\n"
            "else:\n"
            "    p.unlink()\n"
            "    os.sync()\n"
            "    print(f'Deleted file: {p}')\n"
        )
        result = self.exec_python_raw(code)
        result["path"] = safe_path
        return result

    def run_python(self, code: str) -> dict[str, Any]:
        """안전 검사를 통과한 Python 코드를 `/content/sandbox` 작업 디렉터리에서 실행합니다."""
        check_python_code_safety(code, self.config.allowed_roots)
        wrapped = (
            "import os\n"
            f"os.makedirs({json.dumps(self.config.sandbox_dir)}, exist_ok=True)\n"
            f"os.chdir({json.dumps(self.config.sandbox_dir)})\n"
            f"{code}\n"
        )
        return self.exec_python_raw(wrapped)
