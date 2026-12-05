---
marp: true
theme: default
paginate: true
size: 16:9
header: "GDG Seoul 2026 Hands-on | Google Colab CLI Agent Sandbox"
footer: "모든 파일 읽고 쓰는 Agent에게 안전한 Google Colab 집 지어주기"
style: |
  section {
    font-family: "Pretendard", "Apple SD Gothic Neo", "Noto Sans KR", sans-serif;
    padding: 44px 56px;
    color: #202124;
    background-color: #ffffff;
  }
  h1 {
    color: #1a73e8;
    font-size: 1.75em;
    margin-bottom: 0.35em;
  }
  h2 {
    color: #174ea6;
    font-size: 1.25em;
  }
  code {
    background: #f1f3f4;
    padding: 0.1em 0.35em;
    border-radius: 4px;
    font-size: 0.88em;
  }
  pre {
    background: #f8f9fa;
    border: 1px solid #dadce0;
    border-radius: 8px;
    padding: 14px 18px;
  }
  table {
    width: 100%;
    font-size: 0.86em;
  }
  th {
    background: #e8f0fe;
    color: #174ea6;
  }
  .cols {
    display: flex;
    gap: 24px;
    align-items: stretch;
  }
  .col {
    flex: 1;
    background: #f8f9fa;
    border: 1px solid #dadce0;
    border-radius: 10px;
    padding: 16px 20px;
  }
  .card-blue {
    border-left: 6px solid #1a73e8;
    background: #e8f0fe;
    padding: 14px 18px;
    border-radius: 8px;
  }
  .card-green {
    border-left: 6px solid #34a853;
    background: #e6f4ea;
    padding: 14px 18px;
    border-radius: 8px;
  }
  .card-red {
    border-left: 6px solid #ea4335;
    background: #fce8e6;
    padding: 14px 18px;
    border-radius: 8px;
  }
  .card-yellow {
    border-left: 6px solid #fbbc04;
    background: #fef7e0;
    padding: 14px 18px;
    border-radius: 8px;
  }
  .lead-cover h1 {
    font-size: 2.15em;
    line-height: 1.25;
  }
---

<!-- _class: lead-cover -->
<!-- _paginate: false -->

# 모든 파일 읽고 쓰는 Agent에게
# 안전한 Google Colab 집 지어주기

### GDG Seoul 2026-12-06 Hands-on Lab

- **준비물**: 무료 Google 계정, macOS / Linux (또는 Windows WSL2), Python 3.11+
- **목표**: 로컬 PC 손상 걱정 없이 Agent가 마음껏 읽고 쓰며, 실수해도 복구되는 클라우드 작업실 구축

<!--
오프닝 멘트: 오늘은 AI Agent에게 마음 놓고 파일 읽기/쓰기 권한을 주는 현실적인 방법, 무료 Google Colab과 Google Drive를 결합한 Agent 전용 집 짓기를 75분 동안 함께 실습합니다.
-->

---

# 자는 사이에 Agent가 `rm -rf /`을 치면 어떡하지?

최근 AI Agent에게 모든 파일 읽고 쓰기 권한을 주면서 작업을 맡기는 경우가 많습니다.

<div class="cols">
<div class="col">

### 😱 불안감
- 밤새 작업 돌려놓고 자는데
  시스템 파일이나 내 소중한 프로젝트를 날리면?
- 경로 오타 한 번으로 복구 불가능한 사고가 나면?

</div>
<div class="col">

### 😫 승인 피로감
- Agent 하네스의 로컬 샌드박스를 켜면
  읽기·쓰기마다 권한 허용 팝업
- 임시 폴더(`/tmp`) 접근까지 일일이 승인해야 하는 피로

</div>
</div>

<!--
청중 공감: 자율성을 주자니 무섭고, 샌드박스 승인을 켜자니 자는 동안 멈춰 버리는 딜레마를 짚습니다.
-->

---

# 로컬 샌드박스의 딜레마

| 방식 | 안전성 | 자율성 (무인 실행) | 피로도 |
| --- | --- | --- | --- |
| 로컬 전체 권한 (`yolo`) | ❌ 사고 시 복구 난감 | ✅ 막힘없이 실행 | ⚠️ 심리적 불안 |
| 로컬 샌드박스 + 매번 승인 | ✅ 매 단계 통제 | ❌ 사람 없으면 정지 | ❌ 승인 지옥 |
| Docker 로컬 볼륨 마운트 | △ 마운트 폴더는 위험 | ✅ 비교적 자유로움 | ⚠️ 환경 세팅·디스크 부담 |

<br>

> **질문**: 내 컴퓨터의 파일을 지킬 수 있고, 지워져도 자동 백업에서 되살릴 수 있는 공간은 없을까요?

---

# 발상의 전환: 내 PC 대신 Google Colab + Drive에 집 지어주기

<div class="card-blue">

**내 컴퓨터가 아니라, 백업 기능이 기본적으로 활성화되어 있는 Google Drive와 작업을 안전하게 돌릴 수 있는 Google Colab VM 환경에서 Agent를 실행하면 어떨까요?**

</div>

<br>

- **Google Colab VM**: 내 노트북과 물리적으로 분리된 클라우드 Linux VM → 망가져도 `colab stop` 후 10초 만에 새 VM 생성
- **Google Drive**: **휴지통(30일 복구)** + **버전 관리(이전 리비전 복원)** 기본 탑재 → 실수로 지우거나 덮어써도 복원 가능

<!--
핵심 아이디어 소개: 백업과 격리를 직접 구축하는 대신 이미 무료로 제공되는 Google 생태계 도구를 조합합니다.
-->

---

# 무료 Google 계정으로도 100% 가능합니다!

기존의 고사양 TPU / 프로 플랜 예제 대신, **누구나 바로 따라 할 수 있는 무료 구성**으로 설계했습니다.

| 항목 | 무료 계정 지원 범위 | 이번 핸즈온 사용 방식 |
| --- | --- | --- |
| `colab new -s agent-house` | ✅ 표준 CPU 런타임 무료 | 기본 작업 환경으로 사용 |
| `--gpu T4` | △ 가용량에 따라 무료 사용 가능 | 확장 아이디어에서 소개 |
| `--high-mem` / TPU / A100 | ❌ Pro / Pro+ 필요 | **사용하지 않음** |
| Google Drive | ✅ 기본 15GB 무료 | 전용 폴더 `colab-agent-house` |

<!--
Pro나 TPU가 없어도 오늘 모든 단계(1~4)를 100% 완주할 수 있음을 명확히 안내합니다.
-->

---

# Agent 일 시키기: Agent 서비스와 작업 환경을 분리하자

```text
유저 ──▶ "이거 좀 해줘" ──▶ 봇 "넵!" ──▶ [ 작업 환경 : 컴퓨터 ]
         └──────── Agent Services ────────┘   └─ 오늘의 작업 환경 = Google Colab ─┘

외부 컴퓨터 (2코어·1.45GB 수준)  ◀── 피클 / Muse / Dots          ─┐
내 컴퓨터   (⚡ 전기비·24시간 켜두기) ◀── Hermes / Pi · Remote Control ─┴─⇔ colab CLI 연결 ─▶ Google Colab VM + Drive
```

![h:44](assets/logo-pickle.png) 피클 &nbsp; ![h:44](assets/logo-muse.png) Muse &nbsp; ![h:44](assets/logo-dots.png) Dots

- Agent 서비스는 무엇이든 그대로 두고, **작업 환경만 Colab CLI로 Google Colab에 연결**
- 외부 컴퓨터형은 자원이 작고, 내 컴퓨터형은 전기비·상시 가동·내 파일 위험을 떠안음

---

# 왜 외부 서버가 필요할까? Agent의 컴퓨터는 생각보다 작다

![bg right:35% fit](assets/pickle-agent-specs.jpg)

**Q.** 피클 앱에 Colab CLI 연동을 붙이려는데… 그냥 피클 컴퓨터에 맡기면 안 되나?
**A. 안 됩니다.** 2코어 · RAM 1.45GB (여유 약 540MB) · GPU 없음 → 여유가 거의 없음

| 실행 위치 | 자원 | Agent가 실수하면? |
|-|-|-|
| Agent 앱 컨테이너 | 2코어 · 1.45GB · GPU ✕ | 앱 세션 멈춤 (OOM) |
| 내 노트북 | 넉넉하지만 IDE·브라우저와 경쟁 | ❌ 내 파일 전체 위험 |
| **Colab VM (무료)** | **RAM 약 12GB급, GPU·Pro 24시간 확장** | ✅ VM만 리셋 |

- 대화·판단은 가벼운 Agent가, **패키지 설치·데이터 분석·ML·장시간 작업**은 `colab exec`로 외부 VM에 오프로드

<!--
실측 사례: 피클 Agent 앱에게 직접 자원을 물어본 결과. 2코어/1.45GB로는 pandas 하나 띄우기도 빠듯합니다.
-->

---

# 왜 Google Drive 연동인가? 저절로 동기화되는 안전한 작업 창고

```text
Colab VM                                   Google Drive              내 기기
/content/sandbox  (런타임 종료 시 삭제)      휴지통 30일               💻 맥북 Drive 폴더
/content/drive/MyDrive/colab-agent-house -> 버전 관리 (리비전 복원) -> 📱 휴대폰 Drive 앱
                  (결과물 영구 보존)                                 👥 팀원 공유 링크
```

- **WHY 01 · 편한 동기화**: `colab download` 없이 Agent가 Drive에 쓰는 순간 맥북·휴대폰에서 바로 열람. VM이 종료돼도 결과물은 남음
- **WHY 02 · 안전한 스토리지**: `rm`해도 휴지통 30일, 덮어써도 버전 관리로 원클릭 복원 (Step 3에서 직접 체험)

---

# 전체 아키텍처 한눈에 보기

```text
+-------------------------------------------------------------------+
| LOCAL PC (macOS / Linux / WSL2)  ·  CLOUD PC (서비스 회사 서버)     |
|  [Personal CLI Agent: Claude Code · Codex · agy]  (LOCAL PC)      |
|  [Personal Agent 앱: 피클 · Muse · Dots]          (CLOUD PC)      |
|  [직접 만든 Mini Python Agent]                    (LOCAL PC)      |
|           |                                                       |
|           +-----> colab CLI (HTTPS / WebSocket)                   |
+-------------------------------------------------------------------+
                    |
                    v
+-------------------------------------------------------------------+
| Google Colab VM (무료 CPU 런타임 · 내 로컬 디스크와 완전 격리)        |
|  - /content/sandbox                   (임시 스크래치 영역)          |
|  - /content/drive/MyDrive/            (Google Drive 마운트)       |
|      └── colab-agent-house/           (Agent 전용 영구 작업실)     |
+-------------------------------------------------------------------+
                    | 자동 동기화
                    v
         Google Drive 휴지통(30일) & 버전 관리
```

---

# 핵심 설계 원칙: Human Bootstraps, Agent Operates

`google-colab-cli`의 세션 생성과 Drive 마운트는 브라우저 OAuth 승인이 필요한 **사람의 영역**입니다.

<div class="cols">
<div class="col">

### 1. 사람 (Human Bootstraps)
- `colab new -s agent-house` (1회)
- `colab drivemount -s agent-house` (1회)
- 브라우저 로그인 & Drive 권한 승인

</div>
<div class="col">

### 2. 에이전트 (Agent Operates)
- `colab exec -s agent-house` 로 코드·명령 실행
- `colab ls / upload / download` 로 파일 제어
- **대화형 명령(`drivemount`, `auth`, `repl`) 호출 금지**

</div>
</div>

<!--
에이전트가 colab drivemount를 직접 호출하다가 TTY 입력 대기로 멈추는 실수를 방지하기 위한 가장 중요한 설계 원칙입니다.
-->

---

# 오늘의 75분 핸즈온 로드맵

| 시간 | 단계 | 핵심 내용 |
| --- | --- | --- |
| 00–10분 | 오프닝 | 문제 공감 & 아키텍처 이해 |
| 10–25분 | **Step 1** | `google-colab-cli` 설치, 무료 세션 생성, Drive 마운트 & 트러블슈팅 |
| 25–40분 | **Step 2** | 범용 터미널 Agent에 `SKILL.md` 입히고 실전 작업 시키기 |
| 40–55분 | **Step 3** | 안전성 & 복구 체감: VM 리셋 + Drive 휴지통/버전 관리 복원 |
| 55–70분 | **Step 4** | 경로 가드레일이 내장된 미니 Python Agent 만들기 |
| 70–75분 | 마무리 | 보안 경계 3원칙 정리 & Q&A |

---

# 1. 무료 Colab 집 짓기 — 두 갈래

- **1-A Cloud PC** (피클 · OpenAI Dots · Meta Muse): 서비스 회사의 컴퓨터에서 도는 Agent → **채팅으로** 짓기
- **1-B Local PC** (macOS · Linux · WSL2): 내 컴퓨터의 Claude Code · Codex · agy → **터미널로** 짓기
- 본인 Agent가 도는 곳에 맞는 파트만 따라 하면 됩니다. 원칙은 같습니다: **Human Bootstraps, Agent Operates**

---

# 1-A Cloud PC: 채팅으로 Agent에게 Colab 집 짓게 하기

![h:40](assets/logo-pickle.png) 피클 &nbsp; ![h:40](assets/logo-dots.png) OpenAI Dots &nbsp; ![h:40](assets/logo-muse.png) Meta Muse

| 단계 | 누가 | 내용 |
|-|-|-|
| 1 | 🤖 Agent | Cloud PC 안에서 `git clone` → `pip install google-colab-cli` → `colab version` |
| 2 | 🤖 → 🙋 | `colab new -s agent-house` 실행 후 OAuth URL만 채팅으로 전달 |
| 3 | 🙋 → 🤖 | 휴대폰에서 테스트용 계정으로 승인 → 코드를 채팅에 회신 → `Session READY` |
| 4 | 같은 방식 | `colab drivemount` URL↔코드 릴레이 → `mount_drive_retry.py`로 검증 |
| 5 | 🤖 Agent | `SKILL.md`를 읽힌 뒤 무거운 작업은 전부 `colab exec -s agent-house`로 |

- 명령 실행은 Cloud PC의 Agent가, **브라우저 승인만 사람이 휴대폰에서**. Cloud PC(2코어 · 1.45GB)에는 CLI만.

---

# 1-A Cloud PC: 그대로 붙여넣는 채팅 프롬프트 & 주의사항

```text
[1] https://github.com/Beomi/20261206-GDG-Seoul-Colab-Cli-Sandbox-Handson 를 클론하고
    google-colab-cli를 pip로 설치한 뒤 colab version 결과를 알려줘.
[2] colab new -s agent-house 를 실행해서 로그인 URL만 보내줘.
    내가 승인하고 받은 코드를 보내면 그대로 입력해줘.
[3] colab drivemount -s agent-house 도 같은 방식으로 진행하고, 끝나면
    colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py 결과를 알려줘.
[4] skills/colab-agent-house/SKILL.md 를 읽고 앞으로 이 규칙대로 일해줘.
    무거운 작업은 전부 colab exec -s agent-house 로 보내.
```

- **보안**: Google 인증 정보가 서비스 회사의 Cloud PC에 저장됨 → 테스트용 서브 계정, 끝나면 `colab logout` + Google 계정 서드파티 액세스 해제
- **매번 로그인을 다시 물으면**: 컨테이너에 OS 키링 없음 → gcloud ADC(4개 스코프) 후 `colab --auth=adc`
- **컨테이너 재시작 시** 설치·토큰이 사라질 수 있음 → [1]~[3] 다시 보내기

---

# 1-B Local PC 설치 ①: 레포 클론 & `google-colab-cli` 설치

```bash
# 1. 실습 레포 클론
git clone https://github.com/Beomi/20261206-GDG-Seoul-Colab-Cli-Sandbox-Handson.git
cd 20261206-GDG-Seoul-Colab-Cli-Sandbox-Handson

# 2. 환경 점검 (OS · python3 · uv · colab CLI)
bash scripts/check_env.sh

# 3. uv가 없다면 설치 (macOS는 brew install uv 도 OK)
curl -LsSf https://astral.sh/uv/install.sh | sh

# 4. google-colab-cli 설치 (pip install google-colab-cli 도 가능)
uv tool install google-colab-cli

# 5. 설치 + OAuth 로그인 확인 (colab sessions 호출)
bash scripts/check_env.sh --check-auth
```

- 요구사항: macOS / Linux(Windows는 WSL2) + Python 3.11+, 무료 테스트용 Google 계정 권장
- `[OK]` 4줄(OS · python3 · uv · colab CLI)이면 설치 완료
- `colab: command not found` → `uv tool update-shell` 후 터미널 재시작

<!--
레포 클론 후 check_env.sh로 누락된 도구를 확인하고, uv tool install로 colab CLI를 설치합니다. --check-auth로 OAuth 로그인까지 확인합니다.
-->

---

# 1-B Local PC 설치 ②: Agent 스킬·훅 & 미니 Agent 의존성

```bash
# Claude Code
mkdir -p .claude/skills && cp -R skills/colab-agent-house .claude/skills/
cp hooks/claude-settings.json .claude/settings.json

# Codex CLI / Antigravity CLI (agy) 공유
mkdir -p .agents/skills && cp -R skills/colab-agent-house .agents/skills/
cp hooks/agy-hooks.json .agents/hooks.json

# 훅 · 미니 Agent 단위 테스트 (표준 라이브러리)
python3 -m unittest discover -s hooks -v
python3 -m unittest discover -s mini-agent/tests -v

# 선택: Gemini 연동용 의존성 + API 키
cd mini-agent && uv sync && cp .env.example .env && cd ..
```

- 기존 `.claude/settings.json` / `.agents/hooks.json`이 있으면 덮어쓰지 말고 `PreToolUse` 항목만 병합
- API 키가 없어도 `--demo-script`로 Step 4 완주 가능

---

# 1-B Local PC 실습: 첫 무료 세션 만들기

```bash
# 1. 설치 확인 (설치 ① 완료 후)
bash scripts/check_env.sh --check-auth

# 2. 무료 CPU 세션 생성 (가속기/high-mem 플래그 생략)
colab new -s agent-house
```

- 처음 실행 시 터미널에 Google OAuth 링크가 출력됩니다.
- 브라우저로 승인 후 나온 일회용 코드를 터미널에 붙여넣으면 `Session READY`!
- **팁**: `-s agent-house`처럼 세션 이름을 명시해야 Agent가 헷갈리지 않습니다.

<!--
Step 1 진행: 참가자들이 uv tool install과 colab new -s agent-house를 따라 치며 OAuth copy-paste 흐름을 통과하도록 돕습니다.
-->

---

# Step 1: Google Drive 마운트 & 실전 트러블슈팅

```bash
# 1. Drive 마운트 요청 (브라우저에서 동일 Google 계정 승인 후 Enter)
colab drivemount -s agent-house

# 2. 마운트 검증 + 전용 작업실(/content/drive/MyDrive/colab-agent-house) 준비
colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py
```

<div class="card-yellow">

**2026-11-24 실전 검증 트러블슈팅**
1. **`ValueError: mount failed`인데 CLI 종료 코드가 0인 경우**: 인증 정보는 이미 VM에 전달됐을 수 있습니다. `scripts/mount_drive_retry.py`로 같은 런타임에서 `drive.mount(..., timeout_ms=30000)`을 재시도하면 해결됩니다.
2. **OS 키링이 없어 매번 인증을 묻는 경우**: 키체인 허용 또는 `--auth=adc`(`gcloud auth application-default login` 4개 스코프)를 사용하세요.
3. **`401/403` 오류 디버깅**: `colab whoami`로 현재 계정·스코프를 즉시 확인하세요.

</div>

<!--
2026-11-24 실제 실험에서 겪었던 drivemount 실패 후 Python 재시도 해결법과 키링 부재 문제를 공유합니다.
-->

---

# Step 2: 범용 터미널 Agent에 `SKILL.md` 입히기

`google-colab-cli` 내장 공식 스킬(`colab skill`) 위에 **안전 규칙(`skills/colab-agent-house/SKILL.md`)**을 얹습니다.

```bash
# Claude Code
mkdir -p .claude/skills && cp -R skills/colab-agent-house .claude/skills/

# Codex CLI / Antigravity CLI (agy) 공유 경로
mkdir -p .agents/skills && cp -R skills/colab-agent-house .agents/skills/
```

선택 실습: `hooks/`의 agy 또는 Claude Code 템플릿을 복사하면 프로젝트 밖 쓰기와 로컬 컴퓨팅을 호출 전에 차단합니다. [설정 방법](../docs/02-agent-skill-integration.md)

그다음 샘플 파일을 생성해 두고 Agent에게 자연어로 일을 시켜 봅니다:
```bash
colab exec -s agent-house -f scripts/setup_sandbox_files.py
```

---

# Step 2: `colab-agent-house` 집 규칙 4가지

1. **사람이 먼저 연다**: `colab drivemount`, `colab auth`, `colab repl`, 단독 `colab ssh` 실행 금지
2. **로컬 범위 제한**: 프로젝트 안의 소스·문서만 편집 (`colab download` 요청 시에만 결과물 수신)
3. **전용 폴더 한정**: `/content/sandbox`와 `/content/drive/MyDrive/colab-agent-house` 안에서만 작업
4. **동기화 & 감사 로그**: Drive 쓰기 후 `os.sync()` 호출, 완료 후 `colab log -s agent-house -o session_audit.md`

```text
실습 프롬프트 예시:
"colab-agent-house 스킬을 써서 /content/drive/MyDrive/colab-agent-house/data/expenses.csv 를
분석하고, 카테고리별 합계 표를 report.md 아래에 추가해줘. 로컬 파일은 건드리지 마."
```

---

# Agent에게 명령 내리기: 어디서든 말하면, 일은 Colab에서

| 채널 | 방식 | 시작 방법 |
|-|-|-|
| **피클 (Pickle)** | 메신저형 Agent 앱, 채팅으로 지시 | 앱 컨테이너는 대화만, 무거운 일은 Colab CLI 연동으로 위임 |
| **Hermes Agent** | Nous Research 오픈소스 self-hosted Agent, Telegram·Discord·Slack | `hermes gateway setup` |
| **AGY Remote Control** | 브라우저에서 내 agy 세션 조종 | `agy --remote-control` / `/remote-control` |
| **Claude Code Remote Control** | 휴대폰 Claude 앱·claude.ai/code에서 로컬 세션 이어서 | `claude --remote-control` / `/remote-control` |

```text
사람(휴대폰·브라우저·메신저) -> Agent + SKILL.md + 훅 -> colab exec -> Colab VM -> Drive 앱으로 결과 확인
```

> "colab-agent-house 스킬로 작업해줘. agent-house 세션에서 data/expenses.csv 카테고리별 합계를 계산하고 report.md 아래에 표로 추가한 뒤, 끝나면 Drive 경로만 알려줘. 내 로컬 파일은 건드리지 마."

---

# Step 3: 안전성 체감 시연 — 일부러 사고를 내보자!

"백업이 된다"는 말만 듣지 말고, **직접 지우고 덮어쓴 뒤 3단계로 되살려 봅니다.**

1. **Lab A (VM 격리)**: `/content/sandbox` 전체 삭제 → 내 PC 확인 + 10초 만에 VM 초기화
2. **Lab B (Drive 휴지통)**: **Drive 웹에서 `drafts`가 보이는지 확인한 뒤** `/content/drive/MyDrive/colab-agent-house/drafts` 삭제 → 휴지통에서 30일 내 원클릭 복원
   - 업로드(비동기) 전에 지우면 휴지통에 남지 않음: 3초 뒤 삭제 ✗ / 3분 뒤 삭제 ✓ (2026-12-05 피클 실측)
3. **Lab C (Drive 버전 관리)**: `report.md` 잘못 덮어쓰기 → 버전 관리에서 이전 리비전 복원

<!--
Step 3에서는 참가자들이 실제로 데이터를 지워보고 복원되는 경험을 하면서 심리적 안정감을 얻게 합니다.
-->

---

# Step 3-①: VM 격리 & 10초 리셋

```bash
# Colab VM 내부의 /content/sandbox 통째로 삭제
colab exec -s agent-house <<'PY'
import os, shutil
shutil.rmtree("/content/sandbox", ignore_errors=True)
print("/content/sandbox exists?", os.path.exists("/content/sandbox"))
PY
```

- **내 노트북(로컬 PC)**: 피해 **0%** (단 1바이트도 변하지 않음)
- **Google Drive 작업실**: 피해 **0%**
- **OS 환경까지 망가졌다면?**
  ```bash
  colab stop -s agent-house && colab new -s agent-house
  ```
  10초 만에 깨끗한 새 Linux VM이 열립니다!

---

# Step 3-② & ③: Drive 휴지통 30일 복구 & 버전 관리 복원

<div class="cols">
<div class="col">

### 🗑️ 휴지통 복구 (삭제 사고)
1. `drafts/` 폴더 삭제 (`shutil.rmtree` + `os.sync()`)
2. `drive.google.com/drive/trash` 열기
3. `drafts` 우클릭 → **복원(Restore)**
4. `colab exec`로 파일 복귀 즉시 확인!

</div>
<div class="col">

### 🕒 버전 관리 복원 (덮어쓰기 사고)
1. 15초 이상 간격 후 `report.md` 덮어쓰기 + `os.sync()`
2. Drive 웹에서 `report.md` 우클릭 → **파일 정보 > 버전 관리**
3. 이전 버전(v1) 확인 및 복원
4. *참고*: 너무 빠른 연속 쓰기는 병합될 수 있어 코드·문서는 `git` 병행 권장!

</div>
</div>

---

# 잠깐! 솔직한 보안 경계 & 실전 운영 3원칙

<div class="card-red">

**중요한 한계**: Drive가 `/content/drive`에 마운트된 상태에서 제한 없는 Agent가 진짜 `rm -rf /`을 치면, 마운트된 `/content/drive` 아래까지 순회하며 개인 Drive 파일들을 휴지통으로 보낼 수 있습니다. (복구는 가능해도 대량 복원은 고통!)

</div>

<br>

### 실전 안전 운영 3원칙
1. **계정 분리**: 가능하면 **무료 Google 서브 계정**을 Agent 전용 계정으로 사용하세요.
2. **프롬프트 + 코드 가드레일 병행**: `SKILL.md`(부탁) + Python Tool Wrapper(강제 차단).
3. **비밀키 격리**: 프로덕션 API 키나 장기 OAuth 토큰을 VM 디스크에 평문 저장하지 마세요.

<!--
장점만 과장하지 않고 실제 파일시스템 마운트 구조상 생길 수 있는 리스크와 현실적인 방어선을 정직하게 공유합니다.
-->

---

# Step 4: 직접 만드는 미니 Python Agent

`mini-agent/`는 Gemini API 키 없이도 `--demo-script` 모드로 모든 도구와 가드레일을 실행할 수 있습니다.

```bash
# 1. 단위 테스트 (표준 라이브러리 unittest)
python3 -m unittest discover -s mini-agent/tests -v

# 2. 드라이런 데모 (로컬에서 가드레일 동작 확인)
python3 mini-agent/agent.py --demo-script --dry-run

# 3. 실제 무료 Colab 세션(agent-house)에 연결해 데모 실행
python3 mini-agent/agent.py --demo-script --session agent-house
```

- Gemini API 키를 `.env`에 넣으면 `uv run python agent.py --session agent-house`로 자연어 대화형 Agent까지 바로 실행!

---

# Step 4: 프롬프트("부탁") vs 코드 가드레일("강제")

`mini-agent/colab_tools.py`의 `validate_remote_path()`는 실행 전에 허용 경계를 코드로 검사합니다.

```python
normalized = posixpath.normpath(path)
for root in normalized_roots:
    if normalized == root or normalized.startswith(root + "/"):
        matched_root = root
        break
if matched_root is None:
    raise SandboxSecurityError(f"허용된 작업실 밖의 경로입니다: {normalized!r}")
```

- `/etc/passwd` → ❌ **차단 (`SandboxSecurityError`)**
- `/content/sandbox/../etc/shadow` → ❌ **`normpath` 후 차단**
- `/content/sandbox-evil/a.txt` → ❌ **접두사 우회 차단 (`root + "/"`)**
- `/content/drive/MyDrive/secret.pdf` → ❌ **전용 폴더 외 개인 Drive 차단**

---

# 다음 단계 & 확장 아이디어

무료 CPU + Drive 집이 익숙해졌다면 아래와 같이 확장해 보세요!

- **GPU 한 스푼 추가**: `colab new -s gpu-lab --gpu T4` (무료/기본 한도 내 추론·임베딩 실습)
- **일회성 배치 실행**: `colab run -s job analyze.py` (생성 → 실행 → 종료 원커맨드)
- **노트북 감사 리포트**: `colab log -s agent-house -o report.ipynb`
- **브라우저/IDE로 들여다보기**: `colab url -s agent-house --open` 또는 `colab ssh -s agent-house`

---

<!-- _class: lead-cover -->

# 감사합니다! Q&A

### 오늘 함께 만든 안전 공식
**격리된 무료 Colab VM + 백업되는 Google Drive + 코드 경로 가드레일**

- **레포지토리**: `README.md` 및 `docs/01~04` 단계별 가이드 참고
- **공식 CLI 문서**: `https://github.com/googlecolab/google-colab-cli`
- **마무리 잊지 마세요**: 실습이 끝나면 `colab stop -s agent-house`로 세션을 정리하세요!
