# 출력 예시: `scripts/remotion_gpu_render.py`

Colab **L4** 세션에서 `scripts/remotion_gpu_render.py`를 실제로 실행한 출력입니다 (2026-12, Ubuntu 24.04 VM, Node 22.23, Remotion 4.0.548).

- 처음 실행이라 Drive에 렌더 코드가 없는 상태에서 시작했고, 빠른 확인을 위해 `REMOTION_FRAMES=0-29`(30프레임)로 돌렸습니다.
- apt 설치 로그와 Remotion 진행률 줄은 길어서 `(...)`로 줄였습니다. 나머지는 그대로입니다.

## 1. 실행 명령

```bash
colab new -s render-l4 --gpu L4
colab drivemount -s render-l4          # 필수: 코드와 결과를 Drive에 둡니다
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

[gpu] Registered NVIDIA EGL driver: /usr/share/glvnd/egl_vendor.d/10_nvidia.json
$ node -v
v22.23.4

$ apt-get install -y -qq libnss3 libdbus-1-3 libatk1.0-0t64 libatk-bridge2.0-0t64 libgbm1 libasound2t64 (...)
(...)
$ npx -y create-video@latest --yes --three remotion-demo
Welcome to Remotion!
Installing dependencies...
added 359 packages, and audited 360 packages in 26s
(...)
Error creating git repository: Error: Command failed with exit code 128: git commit -m Create new Remotion video
Project has been created nonetheless.
(...)
[drive] Saved render code to /content/drive/MyDrive/colab-agent-house/remotion-demo
[sync] /content/drive/MyDrive/colab-agent-house/remotion-demo -> /content/sandbox/remotion-demo
$ npm install --no-audit --no-fund
up to date in 751ms

$ npx remotion render HeavyScene /content/sandbox/out/cpu-swangle.mp4 --frames=0-29 --gl=swangle
(...)
○                    /content/sandbox/out/cpu-swangle.mp4 5.9 MB

[cpu-swangle] 183.0s, peak GPU memory 0 MiB -> /content/sandbox/out/cpu-swangle.mp4
$ npx remotion render HeavyScene /content/sandbox/out/gpu-angle-egl.mp4 --frames=0-29 --gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux
(...)
Composition          HeavyScene
Codec                h264
Output               /content/sandbox/out/gpu-angle-egl.mp4
Concurrency          6x
○                    /content/sandbox/out/gpu-angle-egl.mp4 6.8 MB

[gpu-angle-egl] 12.1s, peak GPU memory 896 MiB -> /content/sandbox/out/gpu-angle-egl.mp4
[drive] Saved renders to /content/drive/MyDrive/colab-agent-house/renders/20261205-162120
[drive] Drive uploads in the background: wait a few minutes before deleting anything.

=== Remotion render benchmark ===
composition=HeavyScene frames=0-29
   cpu-swangle:   183.0s
 gpu-angle-egl:    12.1s
       speedup:   15.12x
```

읽는 법:

- `Registered NVIDIA EGL driver`: Colab VM에는 NVIDIA EGL 드라이버가 있지만 Mesa만 등록되어 있습니다. 스크립트가 NVIDIA를 등록하지 않으면 Chrome이 "Hardware accelerated"라고 표시하면서도 실제로는 CPU(llvmpipe)로 그립니다.
- `peak GPU memory`: 렌더하는 동안 `nvidia-smi`로 잰 GPU 메모리 최댓값입니다. GPU 렌더인데 `0 MiB`라면 GPU를 쓰지 않은 것입니다.
- `Error creating git repository`: 템플릿 생성기가 git 커밋에 실패했다는 메시지입니다. VM에 git 사용자 설정이 없어서 나오며, 렌더에는 영향이 없습니다.

Drive에는 다음이 생깁니다.

```text
MyDrive/colab-agent-house/
├── remotion-demo/                 # 렌더 코드 (src/HeavyScene.tsx 포함)
└── renders/20261205-162120/
    ├── cpu-swangle.mp4
    ├── gpu-angle-egl.mp4
    └── benchmark.json
```

`benchmark.json`:

```json
{
  "run_id": "20261205-162120",
  "composition": "HeavyScene",
  "frames": "0-29",
  "gpu": "NVIDIA L4, 23034 MiB",
  "results": [
    {"label": "cpu-swangle", "seconds": 183.0, "gpu_mem_mib": 0},
    {"label": "gpu-angle-egl", "seconds": 12.1, "gpu_mem_mib": 896}
  ],
  "speedup": 15.12
}
```

## 3. 같은 L4 세션에서 잰 다른 측정값

| 장면 | 프레임 | CPU (`swangle`) | GPU (L4) | 배율 |
|-|-|-|-|-|
| HeavyScene (구슬 2만 개 + 그림자, 1080p) | 150 | 762.1s | 24.4s | 31.2× |
| HeavyScene | 30 | 183.0s | 12.1s | 15.1× |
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
| `Package 'libasound2' has no installation candidate` | 예전 버전 스크립트입니다. Ubuntu 24.04에서는 패키지 이름이 `libasound2t64`처럼 바뀌었습니다. | 최신 스크립트를 쓰세요. 최신 버전은 `t64` 이름을 자동으로 찾습니다. |
| `drivemount`에서 `Drive credentials could not be propagated (HTTP 400)` | 브라우저 승인을 마치기 전에 Enter가 들어갔거나 다른 계정으로 승인했습니다. | `colab whoami`와 같은 계정으로 승인한 뒤 Enter를 누릅니다. |

## 5. 끝나면 꼭 정리

GPU 세션은 켜져 있는 동안 compute unit이 계속 차감됩니다.

```bash
colab stop -s render-l4
```
