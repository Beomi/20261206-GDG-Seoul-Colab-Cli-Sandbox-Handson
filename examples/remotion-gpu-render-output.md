# 출력 예시: `scripts/remotion_gpu_render.py`

`scripts/remotion_gpu_render.py`를 Colab L4 세션에서 실행했을 때 터미널에 찍히는 출력의 **형식**을 보여주는 예시입니다.

> **숫자는 일부러 비워 두었습니다.** 렌더 시간과 배율은 GPU 배정 상태, Remotion·Chrome 버전, 장면 구성에 따라 달라집니다. 지어낸 값을 넣지 않으려고 `<...>`로 표시했습니다. 직접 실행한 뒤 실제 값으로 바꿔 쓰세요.
>
> 아래에서 `$`로 시작하는 줄은 스크립트가 명령을 실행하기 직전에 출력하는 줄이고, 그 아래 줄은 그 명령의 출력입니다. 스크립트는 각 명령 출력의 마지막 4000자만 보여줍니다. 길이 때문에 이 예시에서 생략한 부분은 `(...)`로 표시했습니다.

## 1. 실행 명령

```bash
colab new -s render-l4 --gpu L4
colab drivemount -s render-l4          # 선택: MP4를 Drive에 남기려면
colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py
```

## 2. 정상 실행 (L4 + Drive 마운트)

```text
$ nvidia-smi --query-gpu=name,memory.total --format=csv,noheader
NVIDIA L4, <메모리> MiB

$ curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
(...)                                   # VM의 Node가 22 미만일 때만 실행
$ apt-get install -y nodejs
(...)
$ node -v
v22.<x>.<x>

$ apt-get install -y libnss3 libdbus-1-3 libatk1.0-0 libatk-bridge2.0-0 libgbm1 libasound2 libxrandr2 libxkbcommon0 libxfixes3 libxcomposite1 libxdamage1 libpango-1.0-0 libcairo2 libcups2
(...)

$ npx -y create-video@latest --yes --three remotion-demo
(...)                                   # 처음 한 번만 실행 (이미 있으면 건너뜀)

$ npx remotion render Scene /content/sandbox/remotion-cpu-swangle.mp4 --frames=0-299 --gl=swangle
(...)                                   # Remotion 렌더·인코딩 진행 로그
[cpu-swangle] <CPU 시간>s -> /content/sandbox/remotion-cpu-swangle.mp4

$ npx remotion render Scene /content/sandbox/remotion-gpu-angle-egl.mp4 --frames=0-299 --gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux
(...)
[gpu-angle-egl] <GPU 시간>s -> /content/sandbox/remotion-gpu-angle-egl.mp4

Copied renders to /content/drive/MyDrive/colab-agent-house/renders

=== Remotion render benchmark ===
composition=Scene frames=0-299
   cpu-swangle:   <CPU>s
 gpu-angle-egl:   <GPU>s
       speedup:   <CPU÷GPU>x
```

실행이 끝나면 Drive에 다음 파일이 생깁니다.

```text
MyDrive/colab-agent-house/renders/
├── remotion-cpu-swangle.mp4
└── remotion-gpu-angle-egl.mp4
```

## 3. 변형 실행

### GPU만 빠르게 확인 (`REMOTION_SKIP_CPU=1`, 90프레임)

CPU 렌더를 건너뛰므로 `speedup` 줄은 나오지 않습니다.

같은 세션의 Python 커널에 환경변수를 먼저 넣고 스크립트를 실행합니다.

```bash
colab exec -s render-l4 <<'PY'
import os
os.environ["REMOTION_SKIP_CPU"] = "1"
os.environ["REMOTION_FRAMES"] = "0-89"
PY
colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py
```

```text
=== Remotion render benchmark ===
composition=Scene frames=0-89
 gpu-angle-egl:   <GPU>s
```

## 4. 문제가 있을 때 보이는 출력

| 출력 | 뜻 | 해결 |
|-|-|-|
| `[WARN] No NVIDIA GPU found. Create the session with: colab new -s render-l4 --gpu L4` | GPU 없이 만든 세션입니다. 스크립트는 계속 돌지만 GPU 렌더가 실패하거나 CPU와 속도가 같습니다. | `colab stop -s render-l4` 후 `--gpu L4`로 다시 만듭니다. |
| `colab new ... --gpu L4`에서 HTTP 400 | 계정에 L4 권한이 없거나 compute unit이 없습니다. | Pro/Pro+/종량제 상태를 확인하거나, 무료 계정은 시연만 봅니다. |
| `Command failed (1): npx remotion render ... --gl=angle-egl ...` | Chrome for Testing이 GPU를 잡지 못했거나 Chrome 라이브러리가 부족합니다. | 위쪽 로그에서 빠진 `lib...so`를 찾아 `apt-get install`하고, `npx remotion gpu`로 WebGL 상태를 확인합니다. |
| `Copied renders to ...` 줄이 없음 | Drive가 마운트되지 않아 MP4가 VM의 `/content/sandbox`에만 있습니다. VM이 꺼지면 사라집니다. | `colab drivemount -s render-l4` 후 다시 실행합니다. |

## 5. 끝나면 꼭 정리

GPU 세션은 켜져 있는 동안 compute unit이 계속 차감됩니다.

```bash
colab stop -s render-l4
```
