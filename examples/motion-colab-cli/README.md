# 모션 그래픽 예제: 「Colab CLI Agent House」

이 핸즈온의 흐름을 30초 모션 그래픽으로 만든 Remotion + three.js 프로젝트입니다. Colab **L4** GPU 세션에서 렌더했고, 코드와 결과 영상은 Google Drive(`MyDrive/colab-agent-house/motion-colab-cli/`)에서 관리했습니다. 이 폴더는 그 Drive 코드의 사본입니다.

| | |
|-|-|
| 장면 | `ColabCliSession` · 1920×1080 · 30fps · 900프레임 (30초) |
| L4 렌더 시간 | 103.4초 (`--gl=angle-egl`, NVIDIA EGL 등록 후) |
| 결과 | H.264 MP4, 약 86MB (`--crf=16`) |

![구조 장면](preview-arch.jpg)
![GPU 장면](preview-gpu.jpg)

## 장면 구성

| 시간 | 장면 | 파일 |
|-|-|-|
| 0–4초 | 터미널: `colab new --gpu L4` → `drivemount` 타이핑 | `scenes.tsx` `TerminalScene` |
| 4–9초 | Agent 앱 컴퓨터(2코어 · 1.45GB) vs Colab L4 VM | `ComputeScene` |
| 9–15초 | 유저 → Agent → Colab CLI → VM ↔ Drive 데이터 흐름 | `ArchScene` |
| 15–20초 | VM이 리셋돼도 Drive 휴지통에서 `draft3.txt` 복원 | `DriveScene` |
| 20–26초 | 3D 구슬 폭발 + 실측 렌더 시간 (CPU 762.1s / GPU 24.4s) | `GpuScene` |
| 26–30초 | "Human Bootstraps, Agent Operates." | `OutroScene` |

- 배경은 `Background3D.tsx`입니다. 그림자 없이 조명을 받는 구슬 9,000개가 모든 장면 뒤에서 움직이고, GPU 장면에서 터집니다.
- 장면 시간은 `theme.ts`의 `T`, GPU 장면의 숫자는 `ColabCliSession.tsx`의 `BENCH`에서 바꿉니다.

## Colab L4에서 렌더하기 (전부 원격)

```bash
colab new -s render-l4 --gpu L4
colab drivemount -s render-l4
colab exec -s render-l4 --timeout 0 <<'PY'
import json, os, shutil, subprocess
def sh(c, cwd=None): subprocess.run(c, shell=True, check=True, cwd=cwd)

DRIVE = "/content/drive/MyDrive/colab-agent-house/motion-colab-cli"
WORK = "/content/sandbox/motion-colab-cli"

# 1) 처음 한 번: 레포의 예제 코드를 Drive로 복사 (이후에는 Drive 코드를 고쳐 가며 사용)
if not os.path.exists(f"{DRIVE}/package.json"):
    sh("git clone --depth 1 https://github.com/Beomi/20261206-GDG-Seoul-Colab-Cli-Sandbox-Handson /content/sandbox/repo")
    shutil.copytree("/content/sandbox/repo/examples/motion-colab-cli", DRIVE)

# 2) Node 22, 한글 폰트, Chrome 라이브러리 (Ubuntu 24.04는 t64 이름), NVIDIA EGL 등록
sh("node -v | grep -q '^v2[2-9]' || (curl -fsSL https://deb.nodesource.com/setup_22.x | bash - && apt-get install -y -qq nodejs)")
sh("apt-get update -qq && apt-get install -y -qq fonts-noto-cjk libnss3 libdbus-1-3 libatk1.0-0t64 "
   "libatk-bridge2.0-0t64 libgbm1 libasound2t64 libxrandr2 libxkbcommon0 libxfixes3 libxcomposite1 "
   "libxdamage1 libpango-1.0-0 libcairo2 libcups2t64")
json.dump({"file_format_version": "1.0.0", "ICD": {"library_path": "/usr/lib64-nvidia/libEGL_nvidia.so.0"}},
          open("/usr/share/glvnd/egl_vendor.d/10_nvidia.json", "w"))

# 3) Drive 코드 → VM 작업장 (node_modules는 VM에만), 렌더, 결과는 Drive로
shutil.rmtree(WORK, ignore_errors=True)
shutil.copytree(DRIVE, WORK, ignore=shutil.ignore_patterns("renders", "previews", "node_modules"))
sh("npm install --no-audit --no-fund", cwd=WORK)
os.makedirs(f"{DRIVE}/renders", exist_ok=True)
sh("npx remotion render ColabCliSession /content/sandbox/colab-cli-session.mp4 --crf=16 "
   "--gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux", cwd=WORK)
shutil.copy2("/content/sandbox/colab-cli-session.mp4", f"{DRIVE}/renders/")
print("saved:", f"{DRIVE}/renders/colab-cli-session.mp4")
PY
colab stop -s render-l4
```

이 명령은 실제 렌더 때 쓴 단계를 하나로 모은 것입니다. 실제로는 `npm install` 대신 `remotion-demo`의 `node_modules`를 공유했고, 같은 세션에서 단계별로 나눠 실행했습니다. 이 한 덩어리 그대로는 실행해 보지 않았습니다.

렌더 중 GPU를 실제로 쓰는지는 다른 터미널에서 확인합니다. GPU 메모리가 0 MiB에서 움직이지 않으면 CPU로 그리고 있는 것입니다.

```bash
colab exec -s render-l4 <<'PY'
import subprocess; print(subprocess.run("nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv", shell=True, capture_output=True, text=True).stdout)
PY
```

## Agent에게 시키기

```text
Drive의 colab-agent-house/motion-colab-cli 에서 OutroScene 문구를 "다음은 여러분 차례"로 바꾸고,
render-l4 세션에서 다시 렌더해서 renders 폴더에 새 파일로 저장해줘.
```

코드가 Drive에 있으니 Agent가 장면을 망쳐도 Drive 버전 기록으로 되돌릴 수 있고, 이전 영상은 `renders/`에 그대로 남습니다.

## 로컬에서 미리보기

```bash
cd examples/motion-colab-cli
npm install
npm run dev        # Remotion Studio
```
