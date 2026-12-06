# 출력 예시: `scripts/remotion_gpu_render.py`

Colab **L4** 세션에서 `scripts/remotion_gpu_render.py`를 실제로 실행한 출력입니다 (2026-12, Ubuntu 24.04 VM, Node 22.23, Remotion 4.0.548).

- **작업 폴더와 결과는 Google Drive 안**에 있습니다. Remotion은 Drive의 `colab-agent-house/remotion-demo/`를 작업 폴더(cwd)로 삼아 렌더하고, MP4를 Drive `renders/<실행 시각>/`에 바로 씁니다.
- **프로그램은 Drive 밖**에 있습니다. npm 패키지와 Chrome은 `/content/node_modules`에 들어갑니다.
- 빠른 확인을 위해 `REMOTION_FRAMES=0-29`(30프레임)로 돌렸습니다. 같은 세션에서 두 번째로 실행한 출력이라, 처음 실행할 때만 나오는 줄(아래 2-1)은 빠져 있습니다.
- Remotion 진행률 줄은 길어서 `(...)`로 줄였습니다.

## 1. 실행 명령

```bash
colab new -s render-l4 --gpu L4
colab drivemount -s render-l4          # 필수: 작업 폴더와 결과가 Drive에 있습니다
colab exec -s render-l4 <<'PY'
import os; os.environ["REMOTION_FRAMES"] = "0-29"
PY
colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py
```

`colab exec`는 같은 세션의 Python 커널에서 실행되므로, 앞에서 넣은 환경변수가 다음 실행에도 남아 있습니다.

## 2. 실제 출력

```text
$ nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
NVIDIA L4, 23034 MiB

$ node -v
v22.23.4

$ apt-get install -y -qq libnss3 libdbus-1-3 libatk1.0-0t64 libatk-bridge2.0-0t64 libgbm1 libasound2t64 libxrandr2 libxkbcommon0 libxfixes3 libxcomposite1 libxdamage1 libpango-1.0-0 libcairo2 libcups2t64
[drive] Work folder: /content/drive/MyDrive/colab-agent-house/remotion-demo
$ npm install --no-audit --no-fund
added 25 packages in 6s
[deps] /content/node_modules ready (outside Drive)
$ (cd /content/drive/MyDrive/colab-agent-house/remotion-demo) /content/node_modules/.bin/remotion render HeavyScene /content/drive/MyDrive/colab-agent-house/renders/20261205-170501/cpu-swangle.mp4 --frames=0-29 --bundle-cache=false --browser-executable=/content/node_modules/.remotion/chrome-headless-shell/(...) --gl=swangle
(...)
+                    /content/drive/MyDrive/colab-agent-house/renders/20261205-170501/cpu-swangle.mp4 5.9 MB

[cpu-swangle] 185.0s, peak GPU memory 0 MiB -> /content/drive/MyDrive/colab-agent-house/renders/20261205-170501/cpu-swangle.mp4
$ (cd /content/drive/MyDrive/colab-agent-house/remotion-demo) /content/node_modules/.bin/remotion render HeavyScene /content/drive/MyDrive/colab-agent-house/renders/20261205-170501/gpu-angle-egl.mp4 --frames=0-29 --bundle-cache=false --browser-executable=/content/node_modules/.remotion/chrome-for-testing/(...) --gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux
(...)
Composition          HeavyScene
Codec                h264
Output               /content/drive/MyDrive/colab-agent-house/renders/20261205-170501/gpu-angle-egl.mp4
Concurrency          6x
+                    /content/drive/MyDrive/colab-agent-house/renders/20261205-170501/gpu-angle-egl.mp4 6.8 MB

[gpu-angle-egl] 10.1s, peak GPU memory 923 MiB -> /content/drive/MyDrive/colab-agent-house/renders/20261205-170501/gpu-angle-egl.mp4
[drive] Renders written to /content/drive/MyDrive/colab-agent-house/renders/20261205-170501
[drive] Drive uploads in the background: wait a few minutes before deleting anything.

=== Remotion render benchmark ===
composition=HeavyScene frames=0-29
   cpu-swangle:   185.0s
 gpu-angle-egl:    10.1s
       speedup:   18.32x
```

### 2-1. 처음 실행할 때만 추가로 나오는 줄

```text
[gpu] Registered NVIDIA EGL driver: /usr/share/glvnd/egl_vendor.d/10_nvidia.json
$ npx -y create-video@latest --yes --three remotion-demo
(...)
Error creating git repository: Error: Command failed with exit code 128: git commit -m Create new Remotion video
Project has been created nonetheless.
[drive] Saved render code to /content/drive/MyDrive/colab-agent-house/remotion-demo
$ node -e "require('@remotion/renderer').ensureBrowser({chromeMode: process.argv[1]})" headless-shell
$ node -e "require('@remotion/renderer').ensureBrowser({chromeMode: process.argv[1]})" chrome-for-testing
```

읽는 법:

- `Registered NVIDIA EGL driver`: Colab VM에는 NVIDIA EGL 드라이버가 있지만 Mesa만 등록되어 있습니다. 스크립트가 NVIDIA를 등록하지 않으면 Chrome이 "Hardware accelerated"라고 표시하면서도 실제로는 CPU(llvmpipe)로 그립니다.
- `(cd .../remotion-demo)`: Remotion이 Drive 폴더를 작업 폴더로 삼아 실행된다는 뜻입니다. `remotion` 실행 파일과 패키지는 Drive 밖 `/content/node_modules`에서 옵니다.
- `--browser-executable`: Remotion은 기본적으로 Chrome을 `<작업 폴더>/node_modules/.remotion`에 내려받습니다. 그러면 200MB짜리 브라우저가 Drive 안에 생기고, Drive에서는 실행하자마자 죽습니다. 그래서 스크립트가 `/content`에 받은 브라우저를 지정합니다. CLI의 `remotion browser ensure`는 `--chrome-mode`를 무시하므로 Node API를 씁니다.
- `--bundle-cache=false`: webpack 캐시도 Drive에 쓰지 않습니다.
- `peak GPU memory`: 렌더하는 동안 `nvidia-smi`로 잰 GPU 메모리 최댓값입니다. GPU 렌더인데 `0 MiB`라면 GPU를 쓰지 않은 것입니다.
- `Error creating git repository`: 템플릿 생성기가 git 커밋에 실패했다는 메시지입니다. VM에 git 사용자 설정이 없어서 나오며, 렌더에는 영향이 없습니다.

실행 후 Drive 작업 폴더에는 소스와 결과만 있습니다 (`node_modules` 없음, 실제 확인).

```text
MyDrive/colab-agent-house/
├── remotion-demo/                 # 작업 폴더: src/ public/ package.json ... (src/HeavyScene.tsx 포함)
└── renders/20261205-170501/
    ├── cpu-swangle.mp4
    ├── gpu-angle-egl.mp4
    └── benchmark.json
```

`benchmark.json`:

```json
{
  "run_id": "20261205-170501",
  "project": "/content/drive/MyDrive/colab-agent-house/remotion-demo",
  "composition": "HeavyScene",
  "frames": "0-29",
  "gpu": "NVIDIA L4, 23034 MiB",
  "results": [
    {"label": "cpu-swangle", "seconds": 185.0, "gpu_mem_mib": 0},
    {"label": "gpu-angle-egl", "seconds": 10.1, "gpu_mem_mib": 923}
  ],
  "speedup": 18.32
}
```

## 3. 같은 L4 세션에서 잰 다른 측정값

| 장면 | 프레임 | CPU (`swangle`) | GPU (L4) | 배율 |
|-|-|-|-|-|
| HeavyScene (구슬 2만 개 + 그림자, 1080p) | 150 | 762.1s | 24.4s | 31.2× |
| HeavyScene (Drive 작업 폴더에서 렌더) | 30 | 185.0s | 10.1s | 18.3× |
| HeavyScene (VM 로컬 디스크에서 렌더, 이전 방식) | 30 | 183.0s | 12.1s | 15.1× |
| 템플릿 Scene (휴대폰 1대, 720p) | 300 | 30.1s | 37.6s | 0.8× |
| HeavyScene, NVIDIA EGL **등록 전** | 30 | – | 156.0s (GPU 메모리 0 MiB) | – |

- 가벼운 장면은 GPU로 렌더해도 빨라지지 않습니다. 12 vCPU면 충분하고, GPU는 매 프레임 결과를 읽어오는 비용만 더해집니다.
- 프레임이 많을수록 배율이 커집니다. 브라우저 실행이나 번들링 같은 고정 비용이 차지하는 비중이 줄기 때문입니다.

## 4. 문제가 있을 때 보이는 출력

| 출력 | 뜻 | 해결 |
|-|-|-|
| `Drive is not mounted. Run first: colab drivemount -s render-l4` | Drive가 마운트되지 않았습니다. 코드와 결과를 Drive에 두므로 스크립트가 멈춥니다. | `colab drivemount -s render-l4` 후 다시 실행합니다. |
| `[WARN] No NVIDIA GPU found` | GPU 없이 만든 세션입니다. | `colab stop -s render-l4` 후 `--gpu L4`로 다시 만듭니다. |
| `[WARN] GPU memory stayed at 0 MiB: Chrome rendered on the CPU` | GPU 렌더가 실제로는 CPU에서 돌았습니다. | `/usr/share/glvnd/egl_vendor.d/10_nvidia.json`이 있는지 확인합니다. |
| `colab new ... --gpu L4`에서 HTTP 400 | 계정에 L4 권한이 없거나 compute unit이 부족합니다. | Pro/Pro+/종량제 상태를 확인하거나, 무료 계정은 시연만 봅니다. |
| `Failed to launch the browser process` + 경로에 `/content/drive/.../node_modules/.remotion` | Chrome이 Drive 안에 받아졌습니다. | 최신 스크립트를 쓰세요. 최신 버전은 Chrome을 `/content`에 받고 `--browser-executable`로 지정합니다. |
| `Package 'libasound2' has no installation candidate` | 예전 버전 스크립트입니다. Ubuntu 24.04에서는 패키지 이름이 `libasound2t64`처럼 바뀌었습니다. | 최신 스크립트를 쓰세요. 최신 버전은 `t64` 이름을 자동으로 찾습니다. |
| `drivemount`에서 `Drive credentials could not be propagated (HTTP 400)` | 브라우저 승인을 마치기 전에 Enter가 들어갔거나 다른 계정으로 승인했습니다. | `colab whoami`와 같은 계정으로 승인한 뒤 Enter를 누릅니다. |
| `Credentials propagated. Resuming mount...` 다음에 `ValueError: mount failed` | 승인이 VM에 전달되긴 했지만, 승인하는 데 2분 넘게 걸려 마운트 시간 제한이 지났습니다. | 다시 승인할 필요 없이 `colab exec -s render-l4 --timeout 45 -f scripts/mount_drive_retry.py`로 다시 마운트합니다. |

## 5. 끝나면 꼭 정리

GPU 세션은 켜져 있는 동안 compute unit이 계속 차감됩니다.

```bash
colab stop -s render-l4
```
