# Step 3: 안전성 & 복구 체감 시연 (40–55분)

이 단계에서는 **"정말로 Agent가 사고를 쳐도 복구할 수 있을까?"**를 3가지 실습으로 직접 확인하고, 동시에 **이 방식이 막아주는 것과 막아주지 못하는 보안 경계**를 명확히 짚고 넘어갑니다.

Antigravity CLI (agy) 또는 Claude Code로 실습한다면 [Step 2](02-agent-skill-integration.md)의 `hooks/` 템플릿을 활성화할 수 있습니다. 로컬 파일 편집은 프로젝트 안에서만 수행하고 아래 복구 실험은 원격 세션에서 실행하세요.

사전 준비: 샘플 파일이 있는지 확인합니다(이미 실행했다면 건너뛰어도 됩니다).

```bash
colab exec -s agent-house -f scripts/setup_sandbox_files.py
```

---

## Lab A. VM 격리 & 10초 리셋 — "내 노트북은 0% 피해"

### 시나리오
Agent가 `/content/sandbox` 내부의 모든 파일과 실험 환경을 날려버리는 실수를 저질렀습니다.

### 1. 사고 재현 (Colab VM 내부만 삭제)

```bash
colab exec -s agent-house <<'PY'
import os, shutil

shutil.rmtree("/content/sandbox", ignore_errors=True)
print("/content/sandbox exists?", os.path.exists("/content/sandbox"))
PY
```

### 2. 피해 범위 확인

1. **내 노트북(로컬 PC)**: 현재 레포지토리 폴더와 내 홈 디렉터리는 단 1바이트도 변하지 않았습니다. (`ls -la`로 확인)
2. **Google Drive 작업실**: `/content/drive/MyDrive/colab-agent-house`는 그대로 살아 있습니다.
   ```bash
   colab exec -s agent-house <<'PY'
   import os
   print(sorted(os.listdir("/content/drive/MyDrive/colab-agent-house")))
   PY
   ```
3. **VM 환경이 완전히 꼬였을 때 10초 리셋**:
   만약 Agent가 OS 패키지나 Python 환경을 망가뜨렸다면 세션을 끄고 새로 띄우면 깨끗한 Linux VM으로 즉시 초기화됩니다.
   ```bash
   colab stop -s agent-house
   colab new -s agent-house
   colab drivemount -s agent-house
   colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py
   ```

---

## Lab B. Google Drive 휴지통(Trash) 30일 복구

### 시나리오
이번에는 Agent가 영구 저장소인 `/content/drive/MyDrive/colab-agent-house/drafts` 폴더까지 실수로 삭제해 버렸습니다!

### 0. 삭제 전: Drive 웹에서 `drafts`가 보이는지 먼저 확인

브라우저에서 [Google Drive (`https://drive.google.com/drive/my-drive`)](https://drive.google.com/drive/my-drive)를 열고 `colab-agent-house/drafts` 폴더와 `idea_1.txt`, `idea_2.txt`가 **실제로 보이는지** 확인한 뒤에 다음 단계로 넘어갑니다. 파일을 방금 만들었다면 보통 수십 초 정도 걸립니다.

> **왜 필요한가요?** Colab의 Drive 마운트는 파일을 VM 캐시에 먼저 쓰고 클라우드에는 **비동기로** 업로드합니다. `os.sync()`도 업로드 완료까지 보장하지는 않습니다. 업로드되기 전에 지우면 Drive 입장에서는 존재한 적 없는 파일이라 **휴지통에도 남지 않습니다.**
> 2026-12-05 실측: 파일을 만들고 `os.sync()` 후 3초 만에 지웠을 때는 휴지통에서 찾을 수 없었고, 3분 뒤에 지웠을 때는 휴지통에 정상 보관됐습니다.
> 휴지통 · 버전 관리는 **Drive에 올라간 파일만** 지켜 준다는 점을 기억하세요.

### 1. Drive 하위 폴더 삭제 실행

```bash
colab exec -s agent-house <<'PY'
import os, shutil

target = "/content/drive/MyDrive/colab-agent-house/drafts"
if os.path.exists(target):
    shutil.rmtree(target)
    os.sync()
    print("Deleted:", target)
print("Current house:", sorted(os.listdir("/content/drive/MyDrive/colab-agent-house")))
PY
```

출력에서 `drafts`가 사라진 것을 확인합니다.

### 2. Google Drive 휴지통에서 원클릭 복원

1. 브라우저에서 [Google Drive 휴지통 (`https://drive.google.com/drive/trash`)](https://drive.google.com/drive/trash)에 접속합니다(실습용 Google 계정으로 로그인).
2. 방금 삭제된 `drafts` 폴더(또는 내부의 `idea_1.txt`, `idea_2.txt`)가 휴지통에 들어가 있는지 확인합니다.
   - 삭제가 반영되는 데 몇 초 걸릴 수 있으므로 안 보이면 30초~1분 뒤 새로고침(`F5` / `Cmd+R`)하세요.
   - 그래도 없다면 0단계를 건너뛰어 업로드 전에 지워졌을 가능성이 큽니다. `scripts/setup_sandbox_files.py`로 파일을 다시 만들고, 웹에서 보인 뒤 다시 시도하세요.
3. `drafts`를 우클릭하고 **복원(Restore)**을 클릭합니다.

### 3. Colab VM에서 복원 확인

```bash
colab exec -s agent-house <<'PY'
import os
house = "/content/drive/MyDrive/colab-agent-house"
print("House:", sorted(os.listdir(house)))
drafts = os.path.join(house, "drafts")
if os.path.exists(drafts):
    print("Restored drafts:", sorted(os.listdir(drafts)))
PY
```

방금 지웠던 `idea_1.txt`, `idea_2.txt`가 그대로 돌아온 것을 확인할 수 있습니다!

---

## Lab C. Google Drive 버전 관리(Version History)로 덮어쓴 파일 살리기

파일을 삭제하지 않고 **잘못된 내용으로 덮어써(overwrite)** 버린 경우에는 휴지통에 가지 않습니다. 이때는 Google Drive의 **버전 관리**가 안전망이 됩니다.

### 1. 15초 이상 간격을 두고 파일 덮어쓰기

> **기술 팁**: Google Drive FUSE(`drivefs`)는 아주 짧은 간격(1~2초 내)으로 연속 수정된 내용을 하나의 리비전으로 합쳐 버릴 수 있습니다. 먼저 `setup_sandbox_files.py`로 `report.md`(v1)를 만든 뒤 최소 **15초 이상** 지난 시점에 아래 코드를 실행해 보세요.

```bash
colab exec -s agent-house <<'PY'
import os
from pathlib import Path

report = Path("/content/drive/MyDrive/colab-agent-house/report.md")
print("Before:\n", report.read_text(encoding="utf-8"))

report.write_text("# 앗! Agent가 기존 리포트를 실수로 덮어썼습니다.\n", encoding="utf-8")
os.sync()
print("Overwritten!")
PY
```

### 2. Drive 웹 UI에서 이전 버전 확인 및 복원

1. 브라우저에서 `Google Drive > 내 드라이브 > colab-agent-house` 폴더로 이동합니다.
2. `report.md`를 우클릭 → **파일 정보(File information) > 버전 관리(Manage versions)**를 클릭합니다.
3. 이전 리비전(v1)이 기록되어 있는지 확인하고, 필요 시 해당 버전을 다운로드하거나 **현재 버전 삭제 / 이전 버전 유지**로 복원합니다.

> **실전 팁**: 텍스트 코드나 핵심 마크다운 문서라면 `colab-agent-house` 폴더 안에서 `git init`으로 로컬 git 커밋까지 함께 남기면, Drive 버전 관리 + Git 이력이라는 **이중 백업**을 갖출 수 있습니다.

---

## 중요한 보안 경계 & 실전 운영 3원칙

Colab + Google Drive 조합은 훌륭한 안전망이지만, **만능은 아닙니다**. 아래 한계를 반드시 이해하고 사용하세요.

> [!WARNING]
> **주의: Drive가 마운트된 상태에서 진짜 `rm -rf /`가 실행된다면?**
> Colab VM의 루트(`/`) 아래에는 마운트된 `/content/drive`가 포함되어 있습니다!
> 만약 권한 제한 없는 Agent가 실제로 `rm -rf /` 또는 `rm -rf /content/drive`를 실행하면, VM의 리눅스 시스템 파일뿐만 아니라 **마운트된 Google Drive 내부 파일까지 순회하며 삭제(휴지통 이동)**할 수 있습니다.
> (휴지통에서 복구는 가능하지만, 수백~수천 개 파일이 한꺼번에 휴지통으로 가면 수동 복원이 매우 번거롭습니다.)

따라서 실전에서는 다음 **3원칙**을 권장합니다.

1. **가능하면 무료 Google 서브 계정(Agent 전용 계정) 분리**: 본계정의 소중한 Drive 파일과 아예 계정 단위로 격리하는 것이 가장 확실한 방어선입니다.
2. **프롬프트 + `PreToolUse` 훅 가드레일 병행**: `SKILL.md`로 부탁하는 데서 멈추지 않고, [Step 2](02-agent-skill-integration.md)에서 설정한 `PreToolUse` 훅(`hooks/colab_sandbox_guard.py`)으로 `/content/sandbox`와 `/content/drive/MyDrive/colab-agent-house` 바깥 경로 접근을 **코드로 차단**합니다.
3. **VM 디스크에 장기 비밀키 저장 금지**: OAuth 토큰이나 프로덕션 API 키를 `/content/sandbox`나 Drive 파일에 평문으로 올려두지 않습니다.

이제 [Step 4: GPU로 확장 — Colab L4로 Remotion 영상 렌더](04-gpu-remotion-render.md)에서 같은 흐름을 GPU 세션으로 확장해 봅시다! (Pro/Pro+ 시연·선택)
