# 모든 파일 읽고 쓰는 Agent에게 안전한 Google Colab 집 지어주기

> **GDG Seoul 2026-12-06 Hands-on Lab** · 무료 Google 계정만으로 완주하는 75분 실습

최근 AI Agent에게 모든 파일 읽고 쓰기 권한을 주면서 작업을 맡기는 경우가 많습니다.
그런데 혹시나 내가 일을 시키고 자는 사이에 `rm -rf /`을 하지 않을지 걱정되는 분들도 많았을 겁니다.
그렇다고 Agent 하네스에 내장된 로컬 샌드박스를 쓰자니, 모든 읽고 쓰기 하나하나에 권한을 달라고 매번 허용해 주거나 임시 폴더 접근까지 신경 쓰이게 만드는 데 지쳤을 수 있습니다.

**그렇다면 내 컴퓨터가 아니라, 백업(휴지통·버전 관리) 기능이 기본으로 활성화되어 있는 Google Drive와 작업을 안전하게 격리해 돌릴 수 있는 Google Colab VM 환경에서 Agent를 실행하면 어떨까요?**

이 레포지토리는 **Colab Pro나 TPU 없이도 무료 Google 계정만으로** `google-colab-cli`를 이용해 AI Agent에게 안전하고 복구 가능한 클라우드 작업실("Colab 집")을 만들어 주는 75분 핸즈온 자료입니다.

> **Personal Agent 오프로드(Offload) 관점**: 내 맥북의 **Claude Code · Codex CLI · Antigravity CLI (agy)** 등에 스킬(`SKILL.md`)을 한 번만 설치해 두면, 내 노트북은 **지휘소(Control Plane)**로만 쓰고 실제 파일 조작·패키지 설치·장시간 실행은 **원격 Colab VM(Execution Plane)**으로 오프로드할 수 있습니다. 무료 계정($0)으로 시작하고, 필요할 때는 **Colab Pro / Pro+의 최대 24시간 백그라운드 실행**(커널 활성 유지 + Drive 체크포인트)과 GPU/TPU까지 같은 스킬 그대로 확장할 수 있습니다.

---

## 아키텍처 한눈에 보기

```text
+-------------------------------------------------------------------+
| 내 컴퓨터 (Local PC: macOS / Linux / WSL2)                          |
|                                                                   |
|  [범용 터미널 Agent]              [직접 만든 Mini Python Agent]     |
|  (Claude Code / Codex / agy)     (mini-agent/agent.py)            |
|        |                                 |                        |
|        +----------------+----------------+                        |
|                         |  colab CLI (HTTPS / WebSocket)          |
+-------------------------|-----------------------------------------+
                          v
+-------------------------------------------------------------------+
| Google Colab VM (무료 CPU 런타임 · 내 로컬 디스크와 완전 격리)        |
|                                                                   |
|  /content/sandbox                    (임시 실험·스크래치 영역)      |
|  /content/drive/MyDrive/             (Google Drive FUSE 마운트)    |
|      └── colab-agent-house/          (Agent 전용 영구 작업실)       |
+-----------------------------------------|-------------------------+
                                          | 자동 동기화
                                          v
+-------------------------------------------------------------------+
| Google Drive 안전망                                                |
|  - 휴지통(Trash) 30일 보관 및 원클릭 복원                           |
|  - 버전 관리(Version History)로 덮어쓴 파일 이전 리비전 복구         |
+-------------------------------------------------------------------+
```

### 핵심 설계 원칙: Human Bootstraps, Agent Operates

`google-colab-cli`에서 세션 생성(`colab new`)과 Google Drive 마운트(`colab drivemount`)는 브라우저 OAuth 승인이 필요한 대화형 작업입니다.
따라서 역할 분리를 명확히 합니다.

1. **사람(Human)**: 무료 Colab 세션(`agent-house`)을 띄우고 Google Drive를 1회 마운트한다.
2. **에이전트(Agent)**: 이미 열려 있는 세션 안에서 비대화형 명령(`colab exec`, `colab ls`, `colab upload`, `colab download`)과 경로 가드레일만으로 작업한다.

---

## 75분 핸즈온 타임테이블

| 시간 | 단계 | 주제 및 가이드 |
| --- | --- | --- |
| 00–10분 | 오프닝 | 왜 로컬 샌드박스 대신 Colab + Drive인가? · [발표용 HTML 슬라이드](slides/index.html) / [학생용 Step-by-Step 가이드](slides/guide.html) / [Marp 초안](slides/deck.md) |
| 10–25분 | Step 1 | [무료 Colab 집 짓기 & Google Drive 마운트](docs/01-setup-and-colab-house.md) |
| 25–40분 | Step 2 | [범용 터미널 Agent에 `SKILL.md` 입히기](docs/02-agent-skill-integration.md) |
| 40–55분 | Step 3 | [안전성 & 복구 체감 시연 (VM 격리 + Drive 휴지통/버전 복구)](docs/03-safety-and-recovery-lab.md) |
| 55–70분 | Step 4 | [직접 만드는 미니 Python Agent (경로 가드레일 + Colab CLI Tool)](docs/04-mini-python-agent.md) |
| 70–75분 | 마무리 | 보안 경계·실전 운영 3원칙 정리 & Q&A |

---

## 사전 준비물 (Prerequisites)

- **운영체제**: macOS 또는 Linux
  - `google-colab-cli`는 현재 **macOS와 Linux만 공식 지원**합니다. Windows 사용자는 **WSL2(Ubuntu)** 터미널에서 동일하게 진행할 수 있습니다.
- **Google 계정**: 무료 계정이면 충분합니다.
  - 실습 안전성을 위해 **테스트용 무료 서브 Google 계정**을 권장합니다. 본계정을 쓸 경우에도 전용 하위 폴더(`/content/drive/MyDrive/colab-agent-house`)만 사용합니다.
- **로컬 도구**: Python 3.11+ 및 [`uv`](https://docs.astral.sh/uv/) (권장) 또는 `pip`
- **선택 도구**:
  - Step 2용: 터미널 AI Agent 1종 (Claude Code, Codex CLI, Antigravity CLI (agy) 등 — 없어도 Step 1, 3, 4는 100% 완주 가능)
  - Step 4용: 무료 Gemini API 키 ([Google AI Studio](https://aistudio.google.com/) 발급 — API 키가 없어도 `--demo-script` 모드로 모든 도구와 가드레일을 바로 실행 가능)

---

## 빠른 시작

```bash
# 1. 환경 점검
bash scripts/check_env.sh

# 2. google-colab-cli 설치 (uv 권장)
uv tool install google-colab-cli

# 3. 무료 CPU 세션 생성 및 Drive 마운트
colab new -s agent-house
colab drivemount -s agent-house

# 4. (필요 시) Python 재시도 스크립트로 마운트 검증 및 작업 폴더 생성
colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py

# 5. 실습용 샘플 파일 생성
colab exec -s agent-house -f scripts/setup_sandbox_files.py
```

---

## 레포지토리 구조

Codex CLI와 Antigravity CLI (agy)는 프로젝트의 `.agents/skills/`를 공유합니다. Antigravity CLI와 Claude Code에서는 `hooks/`의 설정 템플릿으로 프로젝트 밖 쓰기와 로컬 컴퓨팅을 차단할 수 있습니다. [Step 2 훅 설정 가이드](docs/02-agent-skill-integration.md)

```text
.
├── README.md                              # 전체 소개, 아키텍처, 타임테이블
├── docs/
│   ├── 01-setup-and-colab-house.md        # Step 1: 무료 세션 생성, Drive 마운트, 트러블슈팅
│   ├── 02-agent-skill-integration.md      # Step 2: 범용 터미널 Agent에 SKILL.md 연결
│   ├── 03-safety-and-recovery-lab.md      # Step 3: VM 리셋, Drive 휴지통/버전 복구 실습
│   └── 04-mini-python-agent.md            # Step 4: Python Tool Wrapper & Gemini Agent
├── skills/
│   └── colab-agent-house/
│       └── SKILL.md                       # Agent용 공통 스킬 지침서
├── hooks/                                 # PreToolUse 로컬 경로·실행 가드, 설정 템플릿과 테스트
├── scripts/
│   ├── check_env.sh                       # 로컬 환경 점검 스크립트
│   ├── mount_drive_retry.py               # Colab VM용 Drive 마운트 검증/재시도 스크립트
│   └── setup_sandbox_files.py             # 실습용 데모 파일 생성 스크립트
├── mini-agent/
│   ├── pyproject.toml                     # Python 프로젝트 설정
│   ├── .env.example                       # API 키 및 세션 환경변수 예시
│   ├── colab_tools.py                     # 경로 가드레일 내장 Colab CLI Tool Wrapper
│   ├── agent.py                           # Gemini Function Calling / --demo-script 실행기
│   └── tests/
│       └── test_colab_tools.py            # 단위 테스트 (표준 라이브러리 unittest)
└── slides/
    ├── index.html                         # 발표자용 오프라인 HTML 슬라이드 (←/→, N 노트, S 출처, G 목차, F 전체화면)
    ├── guide.html                         # 학생 따라하기용 Step-by-Step 가이드 슬라이드 (명령어 복사, 기대 출력, 완료 체크, SOS 해결)
    └── deck.md                            # Marp 발표 슬라이드 초안
```

---

## 공식 참고 문서

- [googlecolab/google-colab-cli (GitHub)](https://github.com/googlecolab/google-colab-cli)
- [Colab CLI 자동화 및 Drive 마운트 인증 설계 문서](https://github.com/googlecolab/google-colab-cli/blob/main/docs/04_automation_and_utility.md)
- [내장 공식 Agent Skill (`skills/colab-operator/SKILL.md`)](https://github.com/googlecolab/google-colab-cli/blob/main/skills/colab-operator/SKILL.md)
