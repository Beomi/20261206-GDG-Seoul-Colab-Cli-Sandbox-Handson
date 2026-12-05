# External Agent Bootstrap Runbook (`AGENT_SETUP.md`)

> **대상**: 이 문서는 **외부 AI Agent** (Antigravity CLI `agy`, Claude Code, Codex CLI 등)가 읽고 그대로 실행하여, 현재 프로젝트(또는 지정된 대상 프로젝트)에 **1) `google-colab-cli` 설치 → 2) 스킬 설치 → 3) `PreToolUse` 가드 훅 설치 → 4) Google Drive 자동 연동·검증**까지 일괄 구축하기 위한 실행용 런북입니다.
>
> **사용법 (사람 → Agent)**:
> ```text
> AGENT_SETUP.md를 읽고 순서대로 실행해서 내 프로젝트에 Colab CLI, 스킬, 훅, Google Drive 자동 연동을 설정해줘.
> 브라우저 OAuth 승인이 필요한 단계가 나오면 멈추고 나에게 실행할 명령어를 알려줘.
> ```

---

## Agent 실행 원칙 (필수 준수)

1. **비대화형 단계는 직접 실행**: CLI 설치(Step 1), 스킬 복사(Step 2), 훅 설치·병합 및 테스트(Step 3), Drive 상태 검증 및 자동 재마운트(Step 4-3)는 에이전트가 직접 수행합니다.
2. **대화형 OAuth 단계는 사람에게 핸드오프**: `colab new`, `colab drivemount`, `colab auth`, `gcloud auth application-default login`처럼 브라우저 OAuth 또는 TTY 입력을 기다리는 명령은 **절대 에이전트가 직접 실행하지 마세요**(세션이 멈춥니다). 사용자에게 정확한 명령어를 안내하고, 완료 응답을 받은 뒤 검증 단계를 이어갑니다.
3. **기존 설정 파일 보존(병합 우선)**: 대상 프로젝트에 `.agents/hooks.json` 또는 `.claude/settings.json`이 이미 존재하면 `cp`로 덮어쓰지 말고 기존 JSON 키를 유지한 채 본 런북의 훅 항목만 병합합니다.
4. **지원 클라이언트**: Antigravity CLI (`agy`), Claude Code, Codex CLI 기준입니다. (레거시 Gemini CLI는 deprecated이므로 `.gemini/skills/` 대신 `.agents/skills/`를 사용하세요.)

---

## 변수 정의

에이전트는 작업을 시작할 때 아래 두 경로를 확인합니다.

- `SOURCE_REPO`: 이 레포지토리 루트 경로 (현재 디렉터리가 이 레포라면 `.`)
- `TARGET_DIR`: 스킬과 훅을 설치할 대상 프로젝트 루트 경로 (현재 레포 자체에 설치할 경우 `.`)
- `SESSION_NAME`: 사용할 Colab 세션명 (기본값 `agent-house`, `COLAB_GUARD_SESSION` 환경변수로 변경 가능)

---

## Step 1: `google-colab-cli` 설치 및 환경 확인

1. 운영체제와 Python/`uv` 환경을 점검합니다. (`google-colab-cli`는 macOS, Linux, Windows WSL2 지원)

```bash
bash "${SOURCE_REPO}/scripts/check_env.sh"
```

2. `colab` 명령이 없으면 설치합니다 (`uv` 권장, 미설치 시 `pip` 폴백).

```bash
if ! command -v colab >/dev/null 2>&1; then
  if command -v uv >/dev/null 2>&1; then
    uv tool install google-colab-cli
  else
    pip install google-colab-cli
  fi
fi
```

3. 설치 검증:

```bash
colab version
```

- 기대 결과: 버전 문자열 출력 및 종료 코드 `0`.
- `colab`이 여전히 `PATH`에 없으면 `~/.local/bin`을 `PATH`에 추가하거나 사용자에게 셸 재시작을 안내합니다.

---

## Step 2: `colab-agent-house` 스킬 설치

사용 중인 에이전트 클라이언트에 맞는 경로로 `skills/colab-agent-house/`를 복사합니다. 여러 에이전트를 함께 쓴다면 해당하는 경로에 모두 복사해도 됩니다.

### Antigravity CLI (`agy`) / Codex CLI (공유 경로)

```bash
mkdir -p "${TARGET_DIR}/.agents/skills"
cp -R "${SOURCE_REPO}/skills/colab-agent-house" "${TARGET_DIR}/.agents/skills/colab-agent-house"
```

### Claude Code

```bash
mkdir -p "${TARGET_DIR}/.claude/skills"
cp -R "${SOURCE_REPO}/skills/colab-agent-house" "${TARGET_DIR}/.claude/skills/colab-agent-house"
```

### 설치 확인

```bash
test -f "${TARGET_DIR}/.agents/skills/colab-agent-house/SKILL.md" || test -f "${TARGET_DIR}/.claude/skills/colab-agent-house/SKILL.md"
```

---

## Step 3: `PreToolUse` 가드 훅 설치 및 검증

이 훅([hooks/colab_sandbox_guard.py](hooks/colab_sandbox_guard.py))은 **로컬 파일 편집은 프로젝트 디렉터리 내부로만 제한**하고, **임시 파일(`/tmp`)이나 로컬 컴퓨팅(`python`, `pytest`, `uv run`, `pip`, `node`, `make` 등)은 차단해 원격 Colab 세션(`colab exec -s agent-house`)으로 오프로드**하도록 강제합니다.

### 3-1. 훅 스크립트 배치 (외부 프로젝트에 설치할 경우)

`TARGET_DIR`이 `SOURCE_REPO`와 다른 별도 프로젝트라면 훅 스크립트와 Drive 재시도 스크립트를 대상 프로젝트에 복사합니다.

```bash
if [ "$(cd "${SOURCE_REPO}" && pwd)" != "$(cd "${TARGET_DIR}" && pwd)" ]; then
  mkdir -p "${TARGET_DIR}/hooks" "${TARGET_DIR}/scripts"
  cp "${SOURCE_REPO}/hooks/colab_sandbox_guard.py" "${TARGET_DIR}/hooks/colab_sandbox_guard.py"
  cp "${SOURCE_REPO}/hooks/test_colab_sandbox_guard.py" "${TARGET_DIR}/hooks/test_colab_sandbox_guard.py"
  cp "${SOURCE_REPO}/scripts/mount_drive_retry.py" "${TARGET_DIR}/scripts/mount_drive_retry.py"
  chmod +x "${TARGET_DIR}/hooks/colab_sandbox_guard.py"
fi
```

### 3-2. 클라이언트별 `PreToolUse` 훅 등록

#### Antigravity CLI (`agy`) → `.agents/hooks.json`

- `.agents/hooks.json`이 **없으면** 템플릿 복사:
  ```bash
  mkdir -p "${TARGET_DIR}/.agents"
  cp "${SOURCE_REPO}/hooks/agy-hooks.json" "${TARGET_DIR}/.agents/hooks.json"
  ```
- `.agents/hooks.json`이 **이미 있으면** 최상위 JSON 객체에 `"colab-sandbox-guard"` 키만 병합:
  ```json
  {
    "colab-sandbox-guard": {
      "PreToolUse": [
        {
          "matcher": "write_file|edit_file|run_command|write_to_file|replace_file_content|multi_replace_file_content",
          "hooks": [
            {
              "type": "command",
              "command": "python3 ../hooks/colab_sandbox_guard.py --client agy",
              "timeout": 10
            }
          ]
        }
      ]
    }
  }
  ```
  > Antigravity CLI는 `hooks.json`이 위치한 `.agents/`를 작업 디렉터리로 삼아 핸들러를 실행하므로 `../hooks/colab_sandbox_guard.py` 경로를 사용합니다.

#### Claude Code → `.claude/settings.json`

- `.claude/settings.json`이 **없으면** 템플릿 복사:
  ```bash
  mkdir -p "${TARGET_DIR}/.claude"
  cp "${SOURCE_REPO}/hooks/claude-settings.json" "${TARGET_DIR}/.claude/settings.json"
  ```
- `.claude/settings.json`이 **이미 있으면** `hooks.PreToolUse` 배열에 아래 항목만 추가:
  ```json
  {
    "matcher": "Write|Edit|MultiEdit|NotebookEdit|Bash",
    "hooks": [
      {
        "type": "command",
        "command": "python3 hooks/colab_sandbox_guard.py --client claude"
      }
    ]
  }
  ```

### 3-3. 훅 동작 검증

> 주의: 아래 `python3` 테스트는 **훅이 아직 새 세션에 로드되기 전**에 실행하거나, 사람이 로컬 터미널에서 실행합니다.

```bash
# 1) 단위 테스트 (표준 라이브러리만 사용)
python3 -m unittest discover -s "${TARGET_DIR}/hooks" -v

# 2) JSON 문법 검증 (설치한 클라이언트 파일 확인)
test -f "${TARGET_DIR}/.agents/hooks.json" && python3 -m json.tool "${TARGET_DIR}/.agents/hooks.json" >/dev/null
test -f "${TARGET_DIR}/.claude/settings.json" && python3 -m json.tool "${TARGET_DIR}/.claude/settings.json" >/dev/null

# 3) agy 프로토콜 스모크 테스트 (로컬 python 실행 차단 확인)
printf '%s\n' '{"toolCall":{"name":"run_command","args":{"CommandLine":"python3 train.py"}},"cwd":"'"$(cd "${TARGET_DIR}" && pwd)"'"}' \
  | python3 "${TARGET_DIR}/hooks/colab_sandbox_guard.py" --client agy
```

기대 출력: `"decision": "deny"`와 `colab exec -s agent-house` 안내가 포함된 JSON.

---

## Step 4: Google Drive 연동 자동화 (스킬 사용 시마다 자동 인증·마운트 유지)

Google Drive 연동을 "스킬을 쓸 때마다 매번 수동 로그인하지 않도록" 자동화하려면 **3계층**으로 구성합니다.

### 4-1. CLI 인증 토큰 영속화 (재로그인 방지)

먼저 현재 인증 상태를 확인합니다.

```bash
colab whoami
```

- **정상 로그인 상태 (권장: 기본 OAuth2 + OS Keyring)**:
  - 이메일이 출력되면 이미 OS Keyring(macOS Keychain / Linux `SecretService`)에 토큰이 저장되어 있어 이후 모든 `colab` 호출에서 자동 인증됩니다.
  - macOS에서 Keychain 접근 팝업이 뜨면 사용자에게 **"항상 허용"**을 선택하도록 안내하세요.
- **키링이 없거나 잠겨 있는 헤드리스/컨테이너 환경 (`--auth=adc` 대안)**:
  - 매 호출마다 재인증이 요구된다면, 사용자에게 아래 `gcloud` ADC 로그인을 **1회** 실행해 달라고 안내합니다.
  ```bash
  gcloud auth application-default login \
    --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory
  ```
  - 이후 모든 CLI 명령은 `colab --auth=adc ...` 형태로 키링 없이 자동 인증됩니다 (`hooks/colab_sandbox_guard.py`도 `colab --auth=adc`를 허용합니다).

### 4-2. 최초 1회 세션 부트스트랩 & Drive OAuth 승인 (Human-in-the-loop)

에이전트가 먼저 기존 세션 생존 여부를 비대화형으로 확인합니다.

```bash
colab status -s agent-house
```

- **세션이 `READY` 상태면** 바로 4-3으로 넘어갑니다.
- **세션이 없거나(`404`) 인증이 안 되어 있으면**, 에이전트는 실행을 멈추고 사용자에게 로컬 터미널에서 아래 2줄을 **최초 1회** 실행해 달라고 요청합니다.

```bash
colab new -s agent-house
colab drivemount -s agent-house
```

> **보안 경계**: Google 보안 정책상 완전히 새 Colab VM 런타임이 생성될 때 최초 1회는 브라우저 OAuth로 Drive 접근을 승인해야 합니다. 에이전트는 브라우저 OAuth를 우회하거나 자동 클릭하지 말고, 새 VM이 필요할 때만 사용자에게 위 2줄을 안내합니다.

### 4-3. 스킬/세션 시작 시 자동 Drive 검증·재마운트 자동화

한 번 OAuth 승인이 끝난 VM 런타임 안에서는 브라우저 개입 없이 `scripts/mount_drive_retry.py`가 `/content/drive` 마운트 상태를 확인하고, 마운트가 풀려 있거나 지연된 경우 `google.colab.drive.mount('/content/drive', timeout_ms=30000)`으로 **자동 재마운트 + `/content/drive/MyDrive/colab-agent-house` 생성**까지 완료합니다.

#### 방법 A: 스킬 프리플라이트 자동화 (모든 에이전트 공통 · 권장)

`colab-agent-house` 스킬을 사용하는 작업을 시작할 때마다 에이전트가 첫 명령으로 아래 한 줄을 자동 실행합니다. (이 명령은 `PreToolUse` 가드 훅에서도 그대로 허용됩니다.)

```bash
colab status -s agent-house && colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py
```

- 출력에 `Drive mounted: True`와 `Agent house directory ready: /content/drive/MyDrive/colab-agent-house`가 나오면 준비 완료입니다.
- 실패(세션 만료 `404` 또는 최초 Drive OAuth 미완료) 시 즉시 사용자에게 4-2의 2줄 명령을 안내합니다.

#### 방법 B: Antigravity CLI (`agy`) `SessionStart` 훅으로 자동 점검

새 대화가 시작될 때마다 자동으로 세션과 Drive 마운트를 점검·재마운트하고, 상태를 에이전트 컨텍스트에 주입하려면 아래 헬퍼 스크립트를 만들고 `.agents/hooks.json`에 `SessionStart` 훅을 추가합니다.

1. 헬퍼 스크립트 생성 (`${TARGET_DIR}/scripts/ensure_colab_drive.sh`, `chmod +x`):

```bash
#!/usr/bin/env bash
set -euo pipefail

SESSION="${COLAB_GUARD_SESSION:-agent-house}"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"

if ! command -v colab >/dev/null 2>&1; then
  MSG="[colab-agent-house] colab CLI가 설치되지 않았습니다. AGENT_SETUP.md Step 1을 실행하세요."
elif colab status -s "${SESSION}" >/dev/null 2>&1 \
  && colab exec -s "${SESSION}" --timeout 45 -f "${PROJECT_ROOT}/scripts/mount_drive_retry.py" >/dev/null 2>&1; then
  MSG="[colab-agent-house] 세션 '${SESSION}' 및 /content/drive/MyDrive/colab-agent-house 마운트 준비 완료."
else
  MSG="[colab-agent-house] 세션 '${SESSION}' 또는 Drive 마운트가 비활성 상태입니다. 사용자에게 'colab new -s ${SESSION} && colab drivemount -s ${SESSION}' 실행을 요청하세요."
fi

python3 -c 'import json, sys; print(json.dumps({"injectSteps": [{"systemMessage": {"systemMessage": sys.argv[1]}}]}, ensure_ascii=False))' "${MSG}"
```

2. `.agents/hooks.json`에 `SessionStart` 추가 (기존 `colab-sandbox-guard` 유지):

```json
{
  "colab-sandbox-guard": {
    "SessionStart": [
      {
        "type": "command",
        "command": "../scripts/ensure_colab_drive.sh",
        "timeout": 60
      }
    ],
    "PreToolUse": [
      {
        "matcher": "write_file|edit_file|run_command|write_to_file|replace_file_content|multi_replace_file_content",
        "hooks": [
          {
            "type": "command",
            "command": "python3 ../hooks/colab_sandbox_guard.py --client agy",
            "timeout": 10
          }
        ]
      }
    ]
  }
}
```

---

## Step 5: 최종 종단 검증 체크리스트

모든 단계를 마친 뒤 에이전트는 아래 항목을 확인하고 사용자에게 결과를 표로 보고합니다.

| 항목 | 확인 명령 | 기대 결과 |
| --- | --- | --- |
| 1. `colab` CLI 설치 | `colab version` | 버전 출력 (exit 0) |
| 2. CLI 인증 상태 | `colab whoami` (또는 `colab --auth=adc whoami`) | 로그인된 Google 계정 표시 |
| 3. 스킬 설치 | `ls -la .agents/skills/colab-agent-house/SKILL.md` 또는 `.claude/skills/colab-agent-house/SKILL.md` | 파일 존재 |
| 4. `PreToolUse` 훅 설정 | `python3 -m json.tool .agents/hooks.json` 또는 `.claude/settings.json` | 유효한 JSON |
| 5. 훅 단위 테스트 | `python3 -m unittest discover -s hooks -v` | 전체 테스트 `OK` |
| 6. Colab 세션 & Drive 마운트 | `colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py` | `Drive mounted: True` 및 `colab-agent-house` 준비 완료 |
