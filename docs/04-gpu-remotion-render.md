# Step 4: GPU로 확장 — Colab L4로 Remotion 영상 렌더 (55–70분, 시연·선택)

지금까지는 무료 CPU 런타임에서 Agent가 안전하게 일하는 집을 만들었습니다. 이번 단계에서는 **같은 `colab` CLI 흐름에 GPU 세션만 바꿔 끼워**, WebGL/three.js 장면을 [Remotion](https://www.remotion.dev/)으로 렌더하면서 CPU와 GPU의 렌더 시간을 직접 비교해 봅니다.

> [!NOTE]
> 이 단계는 **시연·선택**입니다. L4 GPU는 유료 플랜(Colab Pro / Pro+ / Pay As You Go)에서만 사용할 수 있으므로, 무료 계정이라면 시연을 지켜보거나 Step 3까지만 진행해도 핵심 학습 목표는 모두 달성됩니다.

---

## 1. GPU 사용 전 알아둘 점

- **유료 플랜**(Pro, Pro+, Pay As You Go)에서는 L4(및 A100)를 선택할 수 있습니다. 무료 플랜은 가용할 때에 한해 T4만 배정됩니다.
- GPU 사용은 **컴퓨트 유닛을 소모**하며, 원하는 GPU가 **항상 배정된다는 보장은 없습니다**.
- Pro+는 백그라운드 실행(최대 24시간)을 추가로 지원합니다.
- `--gpu` 값은 `L4`처럼 정확히 입력하세요. **HTTP 400** 오류는 대개 현재 플랜에 해당 GPU 사용 권한이 없다는 뜻입니다.

---

## 2. GPU 세션 만들기

```bash
# L4 GPU 세션 생성
colab new -s render-l4 --gpu L4

# 선택: 렌더 결과가 Drive에 남도록 마운트 (브라우저 승인 URL 필요)
colab drivemount -s render-l4
```

GPU가 실제로 붙었는지 확인합니다.

```bash
colab exec -s render-l4 <<'PY'
!nvidia-smi
PY
```

---

## 3. 벤치마크 스크립트 실행

레포의 `scripts/remotion_gpu_render.py`가 설치부터 렌더, 시간 측정까지 한 번에 처리합니다. **Drive 마운트가 필수**입니다. 마운트가 안 되어 있으면 스크립트가 바로 멈추고 `colab drivemount -s render-l4`를 안내합니다.

```bash
colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py
```

### 작업 폴더와 결과는 Drive 안, 프로그램은 Drive 밖

Remotion은 **Drive 폴더를 작업 폴더(cwd)로 삼아** 렌더하고, 결과 MP4도 Drive에 바로 씁니다. 설치하는 프로그램(npm 패키지, Chrome)만 Drive 밖 VM 디스크에 둡니다.

```text
/content/drive/MyDrive/colab-agent-house/       ← Google Drive
├── remotion-demo/              # 작업 폴더 (src/, public/, package.json ...)
│   └── src/                    #   ← 장면을 고칠 때는 여기를 수정
└── renders/
    └── 20261206-051200/        # 실행마다 새 폴더 (UTC 실행 시각)
        ├── cpu-swangle.mp4
        ├── gpu-angle-egl.mp4
        └── benchmark.json      # 렌더 시간 · 배율 · GPU 이름

/content/                       ← VM 디스크 (세션이 끝나면 사라짐)
├── package.json                # 여러 Drive 프로젝트의 의존성을 합친 목록
└── node_modules/               # npm 패키지
    └── .remotion/              # Remotion이 쓰는 Chrome (headless-shell, Chrome for Testing)
```

Node는 패키지를 찾을 때 상위 폴더로 올라가며 `node_modules`를 찾습니다. `/content`는 `/content/drive/MyDrive/...`의 상위 폴더라서, Drive 작업 폴더의 코드가 `/content/node_modules`의 패키지를 그대로 씁니다.

| 위치 | 담는 것 | 이유 |
|-|-|-|
| Drive `remotion-demo/` | 렌더 코드 | VM이 리셋돼도 남고, 휴지통·버전 기록으로 Agent의 잘못된 수정을 되돌릴 수 있습니다. 노트북·휴대폰에서도 바로 열립니다. |
| Drive `renders/<실행 시각>/` | MP4 · `benchmark.json` | 실행마다 폴더가 따로 생겨 이전 결과를 덮어쓰지 않습니다. 휴대폰 Drive 앱에서 바로 재생됩니다. |
| VM `/content/node_modules` | npm 패키지, Chrome | 작은 파일 수만 개라 Drive FUSE 마운트에 두면 매우 느리고, Chrome은 Drive 안에서 실행하면 바로 죽습니다. 다시 설치하면 되는 것이라 Drive에 남길 이유도 없습니다. |

Drive 밖에 두기 위해 스크립트가 챙기는 것 세 가지:

- `remotion` 실행 파일을 `/content/node_modules/.bin/remotion`으로 직접 부릅니다. `npx`는 Drive 프로젝트 안에서 패키지를 찾다가 새로 내려받으려 합니다.
- Chrome을 `/content`에 받아 `--browser-executable`로 지정합니다. 지정하지 않으면 Remotion이 `<작업 폴더>/node_modules/.remotion`, 즉 Drive 안에 200MB짜리 Chrome을 받습니다. (CLI의 `remotion browser ensure`는 `--chrome-mode`를 무시해서 Node API `ensureBrowser({chromeMode})`를 씁니다.)
- `--bundle-cache=false`로 webpack 캐시를 Drive에 쓰지 않습니다.

스크립트가 하는 일:

1. Drive 마운트와 GPU를 확인하고, **NVIDIA EGL 드라이버를 등록**합니다. (아래 "함정" 참고)
2. 필요하면 Node 22를 설치합니다 (Remotion 템플릿은 Node ^20.19 / ^22.13 / >=24 필요).
3. Chrome 실행에 필요한 apt 라이브러리를 설치합니다.
4. **처음 한 번만:** 공식 Remotion three.js 템플릿을 만들고(`npx -y create-video@latest --yes --three remotion-demo`), 벤치마크용 `HeavyScene`을 추가한 뒤 `node_modules`와 `.git`을 뺀 코드만 Drive `remotion-demo/`에 저장합니다.
   - `HeavyScene` (기본): 그림자를 드리우는 구슬 2만 개, 1920x1080, 150프레임, 30fps
   - `Scene`: 템플릿 원래 장면 (휴대폰 1대), 1280x720, 300프레임
5. Drive 프로젝트의 의존성을 `/content/package.json`에 합치고 `/content`에서 `npm install`을 실행합니다. 같은 세션에서 다시 돌리면 설치를 건너뜁니다.
6. 같은 장면을 두 번 렌더하며 시간을 잽니다.
   - CPU: `--gl=swangle` (소프트웨어 WebGL)
   - GPU: `--gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux`
   GPU 렌더 중에는 `nvidia-smi`로 GPU 메모리를 재서, GPU를 실제로 썼는지 함께 출력합니다.
7. MP4 두 개와 `benchmark.json`을 Drive `renders/<실행 시각>/`에 저장합니다.

Colab L4에서 실제로 잰 결과입니다 (2026-12).

```text
=== Remotion render benchmark ===
composition=HeavyScene frames=0-149
   cpu-swangle:   762.1s
 gpu-angle-egl:    24.4s
       speedup:   31.23x
```

| 장면 | 프레임 | CPU | GPU (L4) | 배율 |
|-|-|-|-|-|
| HeavyScene (기본) | 150 | 762.1s | 24.4s | **31.2×** |
| HeavyScene | 30 | 183.0s | 12.1s | 15.1× |
| 템플릿 Scene (가벼움) | 300 | 30.1s | 37.6s | 0.8× (GPU 이득 없음) |

CPU로 HeavyScene 150프레임을 렌더하면 13분 가까이 걸립니다. 빠르게 확인하려면 `REMOTION_FRAMES=0-29`를 쓰세요. 실제 전체 로그와 실패할 때 보이는 출력은 [출력 예시](../examples/remotion-gpu-render-output.md)에 있습니다.

### 함정: "Hardware accelerated"인데 GPU를 안 쓴다

Colab VM에는 NVIDIA EGL 드라이버(`/usr/lib64-nvidia/libEGL_nvidia.so.0`)가 있지만, EGL 설정(`/usr/share/glvnd/egl_vendor.d/`)에는 Mesa만 등록되어 있습니다. 그대로 두면 Chrome은 `npx remotion gpu`에서 "Hardware accelerated"라고 표시하면서도 실제로는 CPU 소프트웨어 렌더러(llvmpipe)로 그립니다.

- 등록 전: HeavyScene 30프레임 GPU 렌더 156.0초, 렌더 내내 `nvidia-smi` GPU 메모리 0 MiB
- 등록 후: 같은 렌더 12.1초, GPU 메모리 896 MiB

스크립트는 아래 파일을 만들어 이 문제를 해결합니다.

```json
// /usr/share/glvnd/egl_vendor.d/10_nvidia.json
{"file_format_version": "1.0.0", "ICD": {"library_path": "/usr/lib64-nvidia/libEGL_nvidia.so.0"}}
```

**교훈:** GPU를 쓴다고 표시되는 것만 믿지 말고, 렌더하는 동안 `nvidia-smi`로 GPU 메모리가 실제로 올라가는지 확인하세요.

환경변수로 동작을 조절할 수 있습니다.

| 변수 | 설명 |
|-|-|
| `REMOTION_COMPOSITION` | 렌더할 장면. 기본 `HeavyScene`, 가벼운 템플릿은 `Scene` |
| `REMOTION_FRAMES` | 렌더할 프레임 범위. 기본 `0-149`, 빠른 확인용 예: `0-29` |
| `REMOTION_SKIP_CPU=1` | CPU 렌더를 건너뛰고 GPU만 실행 |

---

### 응용: GDG Seoul 로고 리빌을 L4로 렌더하기

같은 방식(작업 폴더와 결과는 Drive, 프로그램은 VM, 렌더는 L4)으로 만든 8초 로고 리빌 예제가 [`examples/logo-reveal`](../examples/logo-reveal/)에 있습니다. 사운드까지 Python으로 합성하고, 1080p 240프레임을 L4에서 28.8초에 렌더했습니다.

---

## 4. Cloud Agent(피클 · OpenAI Dots · Meta Muse)로 시키기

터미널 대신 채팅으로 Agent를 쓰는 경우 아래처럼 한 번에 요청하면 됩니다.

```text
colab new -s render-l4 --gpu L4 로 GPU 세션을 만들고 drivemount도 해줘(승인 URL은 나한테 보내줘). 그다음 colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py 를 실행해서 CPU/GPU 렌더 시간을 비교해줘. 결과는 Drive colab-agent-house/renders 아래 새 폴더에 저장되니, 끝나면 그 폴더 경로와 benchmark.json 내용을 알려줘.
```

장면을 바꿔 다시 렌더하고 싶다면 코드도 Drive에서 고치게 하면 됩니다.

```text
Drive의 colab-agent-house/remotion-demo/src 에서 three.js 장면의 배경색을 남색으로 바꾸고, scripts/remotion_gpu_render.py 를 다시 실행해줘. REMOTION_SKIP_CPU=1 로 GPU 렌더만 해도 돼.
```

수정이 마음에 들지 않으면 Drive 웹에서 해당 파일의 **버전 관리**로 이전 버전을 되살리면 됩니다. 이전 렌더 결과는 `renders/`의 이전 실행 폴더에 그대로 남아 있습니다.

---

## 5. 주의: GPU가 항상 빠른 것은 아닙니다

Remotion 문서에 따르면 GPU는 **WebGL / three.js / 3D, 그리고 blur·shadow·gradient 같은 무거운 CSS 효과**에서 효과가 큽니다. 단순한 2D 텍스트 애니메이션은 GPU를 써도 이득이 거의 없을 수 있습니다.

실제로 이 레포에서 잰 결과도 같습니다. 무거운 `HeavyScene`은 31.2배 빨라졌지만, 휴대폰 1대만 있는 템플릿 `Scene`은 GPU가 오히려 느렸습니다(CPU 30.1초, GPU 37.6초). L4 VM에는 12 vCPU가 있어 가벼운 장면은 CPU로 충분하고, GPU는 매 프레임 결과를 읽어오는 비용만 더해집니다.

GPU가 실제로 쓰이는지는 Remotion이 제공하는 명령으로 확인합니다.

```bash
npx remotion gpu   # chrome://gpu 정보를 출력 (표시만 믿지 말 것)
nvidia-smi --query-gpu=utilization.gpu,memory.used --format=csv   # 렌더 중 실제 사용량
```

참고 문서:
- [Remotion: Cloud GPU](https://www.remotion.dev/docs/miscellaneous/cloud-gpu)
- [Remotion: Using the GPU](https://www.remotion.dev/docs/gpu)

---

## 6. 반드시 정리하기

GPU 세션은 켜져 있는 동안 컴퓨트 유닛을 계속 소모합니다. 실습이 끝나면 꼭 종료하세요.

```bash
colab stop -s render-l4
```

---

## 다음 단계

> [!WARNING]
> Drive는 백그라운드로 업로드합니다. 렌더 직후 `renders/`의 파일을 지우면 휴지통에 남지 않을 수 있으니, 몇 분 기다린 뒤 정리하세요. (Step 3 Lab B와 같은 원리)

수고하셨습니다! 이제 [README의 마무리 섹션](../README.md)으로 돌아가 보안 경계와 실전 운영 3원칙을 정리하고 Q&A를 진행합니다. 앞 단계의 [안전성 & 복구 실습(Step 3)](03-safety-and-recovery-lab.md)과 `PreToolUse` 훅은 GPU 세션에서도 똑같이 적용된다는 점을 기억하세요.
