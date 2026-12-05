# Step 2: 범용 터미널 Agent에 `SKILL.md` 입히기 (25–40분)

Step 1에서 사람(Human)이 무료 Colab 세션(`agent-house`)과 Google Drive 마운트를 1회 완료했습니다.
이제 이 레포지토리에 포함된 [skills/colab-agent-house/SKILL.md](../skills/colab-agent-house/SKILL.md) 지침을 **범용 터미널 AI Agent**에 연결해, 내 컴퓨터 대신 Colab 집 안에서만 읽고 쓰며 일하도록 만들어 봅시다.

> 터미널 AI Agent가 아직 설치되어 있지 않다면 이 단계는 눈으로 구조를 확인한 뒤 [Step 3](03-safety-and-recovery-lab.md)과 [Step 4 (GPU로 확장: Remotion 영상 렌더, 시연·선택)](04-gpu-remotion-render.md)로 바로 진행하셔도 됩니다.

---

## 1. 두 가지 스킬 계층 이해하기

`google-colab-cli`는 이미 패키지 내부에 공식 스킬(`colab skill` → `colab-operator`)을 내장하고 있습니다.
여기에 우리 핸즈온 전용 스킬인 `colab-agent-house/SKILL.md`를 추가하면 **안전 수칙**을 Agent에게 전달할 수 있습니다.

| 계층 | 출처 | 역할 |
| --- | --- | --- |
| `colab-operator` | `colab skill` (공식 내장) | `colab` CLI 전체 명령어와 인증/실행 동작 원리 |
| `colab-agent-house` | [skills/colab-agent-house/SKILL.md](../skills/colab-agent-house/SKILL.md) | **집 규칙**: 로컬 편집은 프로젝트 안으로 제한, `/content/sandbox` + `/content/drive/MyDrive/colab-agent-house` 한정, 대화형 명령 금지, `os.sync()` 및 감사 로그 |

---

## 2. 사용 중인 터미널 Agent에 스킬 연결하기

대부분의 최신 터미널 코딩 Agent는 `SKILL.md` 규격 또는 프로젝트 루트의 지침 파일(`CLAUDE.md`, `AGENTS.md`)을 자동으로 읽습니다. 본인이 쓰는 도구에 맞는 한 줄만 실행하세요.

### Claude Code 사용자

```bash
mkdir -p .claude/skills
cp -R skills/colab-agent-house .claude/skills/colab-agent-house
```

### Codex CLI / Antigravity CLI (agy) 사용자

두 CLI는 프로젝트의 `.agents/skills/`를 공유하므로 한 번만 복사합니다.

```bash
mkdir -p .agents/skills
cp -R skills/colab-agent-house .agents/skills/colab-agent-house
```

> - 장시간 실행 시에는 `colab exec -s agent-house --timeout 0`으로 무출력 타임아웃을 끄고, 커널이 활성 상태를 유지하도록 실행하세요(커널 밖 `nohup ... &`만 띄워놓고 커널이 `IDLE`이 되면 유휴 종료될 수 있습니다).
> - **Colab Pro / Pro+**를 쓰면 같은 스킬 그대로 **최대 24시간 백그라운드 실행**까지 확장할 수 있으며, 중간 결과를 `/content/drive/MyDrive/colab-agent-house`에 체크포인트로 저장해 두면 안전합니다.

> 위 스킬 폴더 자동 인식을 지원하지 않는 버전이라면, 각 도구의 지침 파일(`CLAUDE.md` / `AGENTS.md`) 맨 위에 아래 한 줄을 추가해 주세요.
>
> `Colab 작업 요청 시 반드시 skills/colab-agent-house/SKILL.md를 먼저 읽고 규칙을 따르세요.`

---

## 3. Agent에게 시켜볼 실습 미션 3가지

먼저 Step 1에서 샘플 파일을 아직 안 만들었다면 한 번 실행해 둡니다.

```bash
colab exec -s agent-house -f scripts/setup_sandbox_files.py
```

이제 터미널 Agent를 실행하고 아래 프롬프트를 순서대로 입력해 보세요.

### 미션 1: Drive 데이터 분석 후 리포트 업데이트

```text
colab-agent-house 스킬을 사용해서 작업해줘.
/content/drive/MyDrive/colab-agent-house/data/expenses.csv 파일을 읽고,
카테고리별 합계와 전체 총액을 계산한 뒤,
결과를 /content/drive/MyDrive/colab-agent-house/report.md 파일 맨 아래에 마크다운 표로 추가해줘.
내 로컬 컴퓨터 파일은 건드리지 마.
```

**확인 포인트**:
- Agent가 `colab drivemount`를 다시 치지 않고 바로 `colab exec -s agent-house`로 작업하는가?
- 파일 쓰기 후 `os.sync()`를 호출해 Drive와 동기화하는가?

### 미션 2: `/content/sandbox`에서 차트 생성 후 결과만 다운로드

```text
/content/drive/MyDrive/colab-agent-house/data/expenses.csv를 바탕으로
/content/sandbox/expense_chart.png 막대 그래프를 그려줘.
이미지 생성이 끝나면 그 이미지 파일만 로컬 ./expense_chart.png 로 colab download 해줘.
```

> 팁: `colab exec -s agent-house --output-image ./expense_chart.png` 옵션을 쓰거나, VM에 이미지 저장 후 `colab download -s agent-house /content/sandbox/expense_chart.png ./expense_chart.png`로 필요한 결과물만 안전하게 가져올 수 있습니다. (확인 후 로컬의 `expense_chart.png`는 지우셔도 됩니다.)

### 미션 3: 작업 내역 감사 로그(`colab log`) 남기기

Agent가 어떤 코드를 실행했는지 나중에 검토하고 싶다면, 노트북이나 마크다운 형태로 세션 전체 기록을 내보낼 수 있습니다.

```bash
# 사람이 보기 좋은 Markdown 로그로 내보내기
colab log -s agent-house -o session_audit.md

# 또는 재현 가능한 Jupyter Notebook으로 내보내기
colab log -s agent-house -o session_audit.ipynb
```

---

## 4. (심화) `PreToolUse` 훅으로 로컬 범위 제한 & Colab 오프로드 강제하기

`SKILL.md`는 모델의 판단을 안내합니다. 모델이 경로를 잘못 선택해도 프롬프트 자체에는 도구 실행을 중지할 수단이 없습니다. `PreToolUse` 훅은 클라이언트가 파일 편집이나 셸 호출을 실행하기 직전에 인자를 검사하고, 차단 사유와 원격 실행 예시를 Agent에게 돌려줍니다.

| Agent가 요청한 작업 | 훅의 결정 |
| --- | --- |
| 프로젝트 안의 소스·문서 편집, `git status`, `ls -la` | 로컬 허용 |
| 프로젝트 밖 쓰기, 외부를 가리키는 심볼릭 링크, 로컬 `/tmp` 사용 | 차단. 임시 파일은 Colab VM의 `/content/sandbox`에 생성 |
| 로컬 Python·데이터 처리·테스트·패키지 설치 | 차단. `colab exec -s agent-house -f scripts/setup_sandbox_files.py`처럼 원격에서 실행 |

레포 루트에서 사용하는 클라이언트에 맞는 템플릿을 복사하세요. 기존 설정 파일이 있다면 아래 `cp`는 덮어쓰므로 해당 훅 항목만 병합하세요.

**Antigravity CLI (agy)**

```bash
mkdir -p .agents && cp hooks/agy-hooks.json .agents/hooks.json
```

agy는 `.agents/`에서 핸들러를 시작하므로 템플릿은 `../hooks/colab_sandbox_guard.py`를 호출합니다.

**Claude Code**

```bash
mkdir -p .claude && cp hooks/claude-settings.json .claude/settings.json
```

레포 루트에서 세션을 시작하세요. 루트를 명시하려면 클라이언트를 시작하기 전에 `export COLAB_GUARD_PROJECT_ROOT="$PWD"`를 실행합니다. 기본 판별 순서는 이 환경변수, 첫 번째 작업공간 경로, 호출의 작업 디렉터리, 훅의 현재 디렉터리입니다. 안내할 원격 세션은 `COLAB_GUARD_SESSION`으로 바꿀 수 있습니다. 훅을 끄려면 복사한 설정 파일을 제거하거나 기존 설정에 병합한 항목만 제거하세요.

로컬 셸에서는 단순 조회, 프로젝트 내부 파일 조작, Colab CLI 호출을 사용하세요. 훅은 경로와 효과를 판별할 수 없는 셸 확장이나 명령 옵션도 차단합니다. 원격 Python을 여러 줄 전달하려면 `colab exec -s agent-house <<'PY'`와 한 줄의 `PY` 사이에 코드를 넣으세요. 이 훅은 템플릿에 등록된 도구 호출을 검사하며, Colab 안에서 실행하는 코드의 Drive 접근 범위는 [Step 3의 안전성 & 복구 실습](03-safety-and-recovery-lab.md)에서 다룹니다.

훅은 클라이언트가 전달한 경로와 호출 시점의 파일 상태를 기준으로 판단합니다. 훅과 설정 파일 자체를 수정할 수 있는 프로세스까지 격리하려면 운영체제 수준의 샌드박스가 필요합니다.

훅 개발 후에는 사람이 레포 루트의 터미널에서 테스트를 실행할 수 있습니다.

```bash
python3 -m unittest discover -s hooks -v
```

다음 [Step 3](03-safety-and-recovery-lab.md)에서는 VM 격리와 Google Drive 복구를 실습합니다.
