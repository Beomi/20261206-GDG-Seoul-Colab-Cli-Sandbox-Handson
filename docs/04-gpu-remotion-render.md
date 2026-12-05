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

레포의 `scripts/remotion_gpu_render.py`가 설치부터 렌더, 시간 측정까지 한 번에 처리합니다.

```bash
colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py
```

스크립트가 하는 일:

1. 필요하면 Node 22를 설치합니다 (Remotion 템플릿은 Node ^20.19 / ^22.13 / >=24 필요).
2. Chrome 실행에 필요한 apt 라이브러리를 설치합니다.
3. `/content/sandbox`에서 공식 Remotion three.js 템플릿을 생성합니다. (`npx -y create-video@latest --yes --three remotion-demo`)
   - Composition `Scene`, 300프레임, 1280x720, 30fps, WebGL
4. 같은 장면을 두 번 렌더하며 시간을 잽니다.
   - CPU: `--gl=swangle` (소프트웨어 WebGL)
   - GPU: `--gl=angle-egl --chrome-mode=chrome-for-testing --enable-multiprocess-on-linux`
5. Drive가 마운트되어 있으면 MP4를 `/content/drive/MyDrive/colab-agent-house/renders`에 복사합니다.

마지막에는 아래 형식으로 결과가 출력됩니다. **실제 시간과 배율은 세션과 GPU 배정 상태에 따라 달라지므로, 스크립트가 출력하는 값을 확인하세요.**

```text
=== Remotion render benchmark ===
composition=Scene frames=0-299
   cpu-swangle:   ...s
 gpu-angle-egl:   ...s
       speedup:   ...x
```

전체 로그 형식, 변형 실행, 실패할 때 보이는 출력은 [출력 예시](../examples/remotion-gpu-render-output.md)에 정리했습니다.

환경변수로 동작을 조절할 수 있습니다.

| 변수 | 설명 |
|-|-|
| `REMOTION_FRAMES` | 렌더할 프레임 범위. 빠른 확인용 예: `0-89` |
| `REMOTION_SKIP_CPU=1` | CPU 렌더를 건너뛰고 GPU만 실행 |

---

## 4. Cloud Agent(피클 · OpenAI Dots · Meta Muse)로 시키기

터미널 대신 채팅으로 Agent를 쓰는 경우 아래처럼 한 번에 요청하면 됩니다.

```text
colab new -s render-l4 --gpu L4 로 GPU 세션을 만들고 drivemount도 해줘(승인 URL은 나한테 보내줘). 그다음 colab exec -s render-l4 --timeout 0 -f scripts/remotion_gpu_render.py 를 실행해서 CPU/GPU 렌더 시간을 비교해줘. 결과 mp4는 Drive renders 폴더에 넣어줘.
```

---

## 5. 주의: GPU가 항상 빠른 것은 아닙니다

Remotion 문서에 따르면 GPU는 **WebGL / three.js / 3D, 그리고 blur·shadow·gradient 같은 무거운 CSS 효과**에서 효과가 큽니다. 단순한 2D 텍스트 애니메이션은 GPU를 써도 이득이 거의 없을 수 있습니다.

GPU가 실제로 쓰이는지는 Remotion이 제공하는 명령으로 확인합니다.

```bash
npx remotion gpu   # chrome://gpu 정보를 출력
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

수고하셨습니다! 이제 [README의 마무리 섹션](../README.md)으로 돌아가 보안 경계와 실전 운영 3원칙을 정리하고 Q&A를 진행합니다. 앞 단계의 [안전성 & 복구 실습(Step 3)](03-safety-and-recovery-lab.md)과 `PreToolUse` 훅은 GPU 세션에서도 똑같이 적용된다는 점을 기억하세요.
