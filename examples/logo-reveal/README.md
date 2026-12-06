# GDG Seoul 로고 리빌 (8초)

빨간 공이 애니메이터의 바운스 연습처럼 튀면서 자기 궤적과 커브 에디터 핸들을 그리고, 마지막에 **"GDG Seoul."의 마침표**로 떨어지며 로고가 완성됩니다. Remotion으로 만들었고, 사운드도 Python으로 직접 합성합니다.

Colab **L4** 세션에서 렌더했습니다. 작업 폴더와 결과물은 Google Drive(`MyDrive/colab-agent-house/logo-reveal/`) 안에 있고, 설치하는 프로그램만 Drive 밖 VM 디스크에 있습니다. 이 폴더는 그 Drive 작업 폴더의 사본입니다.

| | |
|-|-|
| 장면 | `LogoReveal` · 1920×1080 · 30fps · 240프레임 (8초) |
| L4 렌더 시간 | 28.8초 (`--gl=angle-egl`) |
| 결과 | H.264 + AAC 48kHz 스테레오, 약 2.0MB (`--crf=14`) |

![바운스와 궤적](preview-bounce.jpg)
![착지와 링](preview-land.jpg)
![마지막 화면](preview-end.jpg)

## 타임라인

| 시간 | 화면 | 소리 |
|-|-|-|
| 0–0.6초 | 거친 그레인이 깔린 검은 화면에 눈금자가 가운데서 양쪽으로 펼쳐짐 | 저음 앰비언트 드론 |
| 0.6–1.6초 | 빨간 공이 왼쪽 위에서 가속하며 떨어지고, 궤적이 뒤따라 그려짐. 눈금자에 닿으면 찌그러지고 키프레임 마름모가 튀어나옴 | 떨어지는 휙 소리, 바운스 클릭 |
| 1.6–2.7초 | 감속하며 꼭대기까지 튀어 오름. 꼭대기에서 베지어 탄젠트 핸들이 툭 펼쳐짐 (`ease-out · f081`) | UI 핑, 짧은 상승음 |
| 2.7–3.5초 | 공이 떨어져 마침표 자리에 착지. 동시에(3.1초) "GDG Seoul"이 쾅 떨어짐. 회색 입체 그림자, 색수차, 화면 흔들림, 빨간 링과 불꽃 | 저음 붐 + 금속 슬램 + 잔향 있는 화음 |
| 3.5–5초 | 링이 사라지고 로고가 멈춤. 마침표는 은은하게 빛남 | 화음이 잦아듦 |
| 5–5.5초 | `gdg seoul.ai`가 한 글자씩 타이핑됨 | 키보드 클릭 |
| 5.5–8초 | 정지 | 패드가 끝까지 감쇠 |

## 파일

| 파일 | 내용 |
|-|-|
| `src/timing.ts` | 모든 비트(프레임)와 공의 경로 키포인트. 소리도 같은 숫자를 씁니다 |
| `src/physics.ts` | 공의 위치: 낙하는 가속(중력), 튀어 오를 때는 감속, 꼭대기에서 다시 가속 |
| `src/LogoReveal.tsx` | 화면 전체. 마침표 위치를 실제 레이아웃에서 재서 공이 정확히 그 자리에 떨어지게 합니다 |
| `tools/make_sound.py` | numpy/scipy로 사운드를 합성해 `public/sound.wav`를 만듭니다 (샘플·다운로드 없음) |
| `tools/render_on_colab.py` | Colab에서 의존성 설치, 사운드 생성, 렌더까지 한 번에 실행합니다 |

폰트는 `@remotion/google-fonts`로 불러옵니다 (Montserrat Black, JetBrains Mono).

## Colab L4에서 렌더하기 (작업 폴더는 Drive 안)

```bash
colab new -s render-l4 --gpu L4
colab drivemount -s render-l4
# 처음 한 번: 이 폴더를 Drive 작업 폴더로 복사 (이후에는 Drive에서 바로 고칩니다)
colab exec -s render-l4 <<'PY'
import os, shutil, subprocess
dest = "/content/drive/MyDrive/colab-agent-house/logo-reveal"
if not os.path.exists(dest):
    subprocess.run("git clone --depth 1 https://github.com/Beomi/20261206-GDG-Seoul-Colab-Cli-Sandbox-Handson /content/repo", shell=True, check=True)
    shutil.copytree("/content/repo/examples/logo-reveal", dest)
print(sorted(os.listdir(dest)))
PY
colab exec -s render-l4 --timeout 0 -f examples/logo-reveal/tools/render_on_colab.py
colab stop -s render-l4
```

`render_on_colab.py`가 하는 일:

1. NVIDIA EGL 드라이버를 등록합니다. 등록하지 않으면 Chrome이 GPU 대신 CPU로 그립니다.
2. Node 22와 Chrome 라이브러리를 설치합니다.
3. 이 프로젝트의 의존성을 `/content/package.json`에 합쳐 `/content/node_modules`에 설치합니다 (Drive 밖).
4. Chrome for Testing을 `/content/node_modules/.remotion`에 받습니다 (Drive 밖).
5. `python3 tools/make_sound.py`로 Drive의 `public/sound.wav`를 만듭니다.
6. Drive 작업 폴더를 cwd로 삼아 `/content/node_modules/.bin/remotion render`를 실행하고, 결과를 Drive `renders/logo-reveal-<UTC 시각>.mp4`에 바로 씁니다.
7. 끝나면 Drive 작업 폴더 안에 `node_modules`나 `.cache`가 생기지 않았는지 확인해 출력합니다.

실제 실행 결과:

```text
[deps] /content/node_modules ready (outside Drive)
wrote /content/drive/MyDrive/colab-agent-house/logo-reveal/public/sound.wav 8.0s
[drive] /content/drive/MyDrive/colab-agent-house/logo-reveal/renders/logo-reveal-20261205-170318.mp4 (2.0 MB, 28.8s)
[check] program files inside Drive work folder: none
```

렌더 후 Drive 작업 폴더:

```text
logo-reveal/
├── package.json  remotion.config.ts  tsconfig.json
├── public/sound.wav
├── renders/logo-reveal-20261205-170318.mp4
├── src/
└── tools/
```

미리보기 정지 화면만 뽑고 싶으면 환경변수를 먼저 넣습니다. 결과는 Drive `previews/`에 저장됩니다.

```bash
colab exec -s render-l4 <<'PY'
import os; os.environ["LOGO_STILLS"] = "49,84,96,200"
PY
colab exec -s render-l4 --timeout 0 -f examples/logo-reveal/tools/render_on_colab.py
```

## Agent에게 시키기

```text
Drive의 colab-agent-house/logo-reveal 에서 src/timing.ts의 착지 시점(land)을 3.4초로 늦추고,
tools/make_sound.py의 F["land"]도 같이 맞춘 다음 render-l4 세션에서 다시 렌더해줘.
```

코드가 Drive에 있으니 Agent가 장면을 망쳐도 Drive 버전 기록으로 되돌릴 수 있고, 이전 영상은 `renders/`에 그대로 남습니다.

## 로컬에서 미리보기

```bash
cd examples/logo-reveal
npm install
python3 tools/make_sound.py   # numpy, scipy 필요
npx remotion studio
```
