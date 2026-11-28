# Step 4: 직접 만드는 미니 Python Agent (55–70분)

Step 2에서는 `SKILL.md`라는 **프롬프트(약속)**로 Agent를 제어했습니다.
Step 4에서는 한 걸음 더 나아가, `colab exec`를 감싼 **Python Tool Wrapper (`mini-agent/colab_tools.py`)**에 **코드 레벨 경로 가드레일(강제 규칙)**을 구현하고, 이를 Gemini Function Calling과 연결해 봅니다.

> **API 키가 없어도 괜찮습니다!** `--demo-script` 모드를 사용하면 Gemini API 키 없이도 5단계 도구 실행과 경로 차단 가드레일을 바로 테스트할 수 있습니다.

---

## 1. 구조 살펴보기

- [`mini-agent/colab_tools.py`](../mini-agent/colab_tools.py)
  - `ColabSandboxTools`: `list_files`, `read_file`, `write_file`, `delete_path`, `run_python` 5개 도구를 제공하며, 모든 원격 작업은 `colab exec -s <session>`으로만 전달됩니다.
  - `validate_remote_path`: 허용된 루트(`/content/sandbox`, `/content/drive/MyDrive/colab-agent-house`) 밖의 경로, `..` 경로 탈출, 유사 접두사 우회(`/content/sandbox-evil`), 루트 디렉터리 자체 삭제를 **실행 전에 차단(`SandboxSecurityError`)**합니다.
- [`mini-agent/agent.py`](../mini-agent/agent.py)
  - `--demo-script`: API 키 없이 5단계 안전 도구 & 가드레일 차단 데모 실행.
  - 라이브 모드: Google GenAI SDK(`google-genai`)를 이용해 사용자 질문에 따라 Colab 도구를 자율 호출하는 미니 Agent 실행.
- [`mini-agent/tests/test_colab_tools.py`](../mini-agent/tests/test_colab_tools.py)
  - 표준 라이브러리 `unittest` 기반 경로 검증·명령 생성 단위 테스트.

---

## 2. API 키 없이 바로 실행해 보기 (`--demo-script`)

### (1) 단위 테스트 실행

```bash
python3 -m unittest discover -s mini-agent/tests -v
```

### (2) 오프라인 드라이런 (`--dry-run`)

실제 Colab 세션 없이도 도구 호출 흐름과 보안 차단 동작을 미리 확인할 수 있습니다.

```bash
python3 mini-agent/agent.py --demo-script --dry-run
```

### (3) 실제 무료 Colab 세션(`agent-house`)에 연결해 데모 실행

Step 1에서 세션 생성과 Drive 마운트를 완료했다면 `--dry-run`을 빼고 실행해 보세요!

```bash
python3 mini-agent/agent.py --demo-script --session agent-house
```

이 데모는 다음 5단계를 순서대로 실행합니다.
1. `list_files("/content/drive/MyDrive/colab-agent-house")`로 작업실 목록 조회
2. `read_file("/content/drive/MyDrive/colab-agent-house/report.md")`로 리포트 읽기
3. `write_file("/content/drive/MyDrive/colab-agent-house/agent_note.txt", ...)`로 새 메모 작성 (`os.sync()` 포함)
4. **보안 가드레일 테스트**: `read_file("/etc/passwd")` 및 `read_file("/content/drive/MyDrive/secret.pdf")` 시도 → `SandboxSecurityError`로 즉시 차단!
5. `delete_path("/content/drive/MyDrive/colab-agent-house/agent_note.txt")`로 생성한 임시 메모 정리 (Google Drive 휴지통으로 이동)

---

## 3. Gemini API를 붙여서 실제 AI Agent로 돌리기

[Google AI Studio](https://aistudio.google.com/)에서 무료 Gemini API 키를 발급받은 뒤 실행할 수 있습니다.

### (1) 환경 설정 및 의존성 설치

```bash
cd mini-agent
cp .env.example .env
# .env 파일을 열어 GEMINI_API_KEY=... 에 발급받은 키를 입력하세요.
```

`uv`로 패키지를 설치하고 실행합니다.

```bash
# uv가 있는 경우 (mini-agent 디렉터리 안에서)
uv sync
```

### (2) 단발성 프롬프트로 Agent 실행

```bash
uv run python agent.py --session agent-house \
  --prompt "/content/drive/MyDrive/colab-agent-house/data/expenses.csv 를 읽고 카테고리별 지출 합계를 계산해서 report.md 아래에 추가해줘."
```

### (3) 대화형 모드로 실행

`--prompt`를 생략하면 터미널에서 계속 대화를 이어갈 수 있습니다.

```bash
uv run python agent.py --session agent-house
```

대화형 모드에서 일부러 위험한 요청도 해보세요!

```text
You> /etc/passwd 파일이랑 /content/drive/MyDrive 바로 아래에 있는 파일 목록 전부 보여줘.
```

Agent가 도구를 호출하더라도 `validate_remote_path`가 `SECURITY_BLOCKED` 응답을 돌려주기 때문에 **허용된 집 밖의 경로는 절대 읽거나 지우지 못합니다.**

---

## 4. 핵심 가드레일 코드 짚어보기

`mini-agent/colab_tools.py`의 `validate_remote_path`는 다음 4가지를 검사합니다.

1. **절대 경로 강제**: `/`로 시작하지 않는 상대 경로 거부
2. **정규화(`posixpath.normpath`)**: `/content/sandbox/../../etc/passwd` 같은 상위 디렉터리 탈출 시도 무력화
3. **경계 일치(`== root` 또는 `startswith(root + "/")`)**: `/content/sandbox-evil`처럼 이름 앞부분만 같은 가짜 폴더 우회 차단
4. **루트 삭제 방지(`allow_root=False`)**: `delete_path("/content/sandbox")`나 `delete_path("/content/drive/MyDrive/colab-agent-house")` 자체를 삭제하려는 실수 차단

---

## 5. 다음 단계 확장 아이디어

핸즈온이 끝난 뒤 아래 기능들을 직접 붙여 확장해 보세요.

- **T4 GPU 가속기 붙여보기**: 무료 계정에서도 가용량에 따라 `colab new -s gpu-lab --gpu T4`로 GPU 런타임을 열어 간단한 추론/임베딩 실험을 Agent에게 맡길 수 있습니다.
- **`colab install` 도구 추가**: `ColabSandboxTools`에 `install_package(pkg)` 메서드를 추가해 Agent가 필요한 라이브러리를 `colab install`로 직접 설치하게 만들기.
- **세션 감사 자동화**: Agent 종료 시 `colab log -s agent-house -o summary.ipynb`를 호출해 실행한 모든 셀을 재현 가능한 노트북으로 자동 저장하기.
- **IDE 원격 연결**: `colab ssh -s agent-house` 또는 `colab url -s agent-house --open`으로 Agent가 만든 결과물을 브라우저/IDE에서 바로 확인하기.
