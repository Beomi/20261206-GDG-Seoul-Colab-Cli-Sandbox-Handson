# Step 2: 범용 터미널 Agent에 `SKILL.md` 입히기 (25–40분)

Step 1에서 사람(Human)이 무료 Colab 세션(`agent-house`)과 Google Drive 마운트를 1회 완료했습니다.
이제 이 레포지토리에 포함된 [skills/colab-agent-house/SKILL.md](../skills/colab-agent-house/SKILL.md) 지침을 **범용 터미널 AI Agent**에 연결해, 내 컴퓨터 대신 Colab 집 안에서만 읽고 쓰며 일하도록 만들어 봅시다.

> 터미널 AI Agent가 아직 설치되어 있지 않다면 이 단계는 눈으로 구조를 확인한 뒤 [Step 3](03-safety-and-recovery-lab.md)과 [Step 4 (직접 만드는 미니 Python Agent)](04-mini-python-agent.md)로 바로 진행하셔도 됩니다.

---

## 1. 두 가지 스킬 계층 이해하기

`google-colab-cli`는 이미 패키지 내부에 공식 스킬(`colab skill` → `colab-operator`)을 내장하고 있습니다.
여기에 우리 핸즈온 전용 스킬인 `colab-agent-house/SKILL.md`를 추가하면 **안전 수칙**까지 함께 강제할 수 있습니다.

| 계층 | 출처 | 역할 |
| --- | --- | --- |
| `colab-operator` | `colab skill` (공식 내장) | `colab` CLI 전체 명령어와 인증/실행 동작 원리 |
| `colab-agent-house` | [skills/colab-agent-house/SKILL.md](../skills/colab-agent-house/SKILL.md) | **집 규칙**: 로컬 PC 무접촉, `/content/sandbox` + `/content/drive/MyDrive/colab-agent-house` 한정, 대화형 명령 금지, `os.sync()` 및 감사 로그 |

---

## 2. 사용 중인 터미널 Agent에 스킬 연결하기

대부분의 최신 터미널 코딩 Agent는 `SKILL.md` 규격 또는 프로젝트 루트의 지침 파일(`CLAUDE.md`, `AGENTS.md`, `GEMINI.md`)을 자동으로 읽습니다. 본인이 쓰는 도구에 맞는 한 줄만 실행하세요.

### Claude Code 사용자

```bash
mkdir -p .claude/skills
cp -R skills/colab-agent-house .claude/skills/colab-agent-house
```

### Codex CLI / 범용 `AGENTS.md` 기반 Agent 사용자

```bash
mkdir -p .agents/skills
cp -R skills/colab-agent-house .agents/skills/colab-agent-house
```

### Gemini CLI / `agy` CLI (Antigravity) 사용자

```bash
mkdir -p .gemini/skills
cp -R skills/colab-agent-house .gemini/skills/colab-agent-house
```

> **한 번만 설치하면 끝**: 위처럼 내 맥북의 Claude Code, Codex CLI, `agy` CLI, Gemini CLI 등에 스킬을 한 번만 설치해 두면, 이후에는 어떤 에이전트를 쓰든 무거운 작업이나 장시간 작업을 원격 Colab VM으로 자연스럽게 오프로드할 수 있습니다.
> - 장시간 실행 시에는 `colab exec -s agent-house --timeout 0`으로 무출력 타임아웃을 끄고, 커널이 활성 상태를 유지하도록 실행하세요(커널 밖 `nohup ... &`만 띄워놓고 커널이 `IDLE`이 되면 유휴 종료될 수 있습니다).
> - **Colab Pro / Pro+**를 쓰면 같은 스킬 그대로 **최대 24시간 백그라운드 실행**까지 확장할 수 있으며, 중간 결과를 `/content/drive/MyDrive/colab-agent-house`에 체크포인트로 저장해 두면 안전합니다.

> 위 스킬 폴더 자동 인식을 지원하지 않는 버전이라면, 각 도구의 지침 파일(`CLAUDE.md` / `AGENTS.md` / `GEMINI.md`) 맨 위에 아래 한 줄을 추가해 주세요.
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

## 잠깐! 프롬프트만으로 정말 안전할까요?

`SKILL.md`는 Agent에게 주는 **약속(프롬프트 지침)**입니다.
대부분 잘 따르지만, Agent가 실수하거나 프롬프트 인젝션에 휘말려 엉뚱한 경로를 건드리려고 할 때는 어떻게 될까요?

다음 [Step 3: 안전성 & 복구 체감 시연](03-safety-and-recovery-lab.md)에서는 일부러 사고를 내보고 **VM 격리**와 **Google Drive 휴지통/버전 관리**로 복구해 본 뒤, [Step 4](04-mini-python-agent.md)에서 **코드 레벨 경로 가드레일**을 직접 씌워 보겠습니다.
