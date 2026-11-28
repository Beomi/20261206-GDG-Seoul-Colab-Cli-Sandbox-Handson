# Step 1: 무료 Colab 집 짓기 & Google Drive 마운트 (10–25분)

이 단계에서는 **무료 Google 계정**만으로 `google-colab-cli`를 설치하고, Agent가 일할 무료 Colab CPU 세션(`agent-house`)과 영구 작업실(`/content/drive/MyDrive/colab-agent-house`)을 연결합니다.

> **안내**: 2026년 11월 기준 `google-colab-cli`는 **macOS 및 Linux**를 지원합니다. Windows 참가자분들은 **WSL2(Ubuntu)** 터미널에서 아래 명령을 그대로 따라 해 주세요.

---

## 1. 환경 확인 및 `google-colab-cli` 설치

먼저 레포지토리 루트에서 로컬 환경을 점검합니다.

```bash
bash scripts/check_env.sh
```

`colab` 명령어가 없다면 `uv`(권장) 또는 `pip`로 설치합니다.

```bash
# uv 사용 (권장)
uv tool install google-colab-cli

# 또는 pip 사용
pip install google-colab-cli
```

설치 확인:

```bash
colab version
```

---

## 2. 무료 CPU 세션 생성하기 (`colab new`)

가속기 옵션(`--gpu`, `--tpu`)과 `--high-mem` 옵션을 생략하면 **무료 계정에서도 사용 가능한 표준 CPU 런타임**이 생성됩니다.

```bash
colab new -s agent-house
```

> **참고 (`--high-mem` 옵션에 대하여)**:
> `--high-mem` 플래그를 붙이면 고용량 RAM(예: 약 51 GiB) 런타임을 요청할 수 있지만, **Colab Pro 또는 Pro+ 권한**이 필요합니다. 이번 핸즈온에서는 누구나 무료 계정으로 완주할 수 있도록 옵션 없이 기본 CPU 런타임을 사용합니다.

### 처음 실행할 때 OAuth 로그인 과정

로컬에 저장된 Colab CLI 인증 정보가 없다면, `colab new`가 아래와 같이 **Google OAuth 인증 URL**을 터미널에 출력합니다.

1. 터미널에 출력된 `https://accounts.google.com/...` URL을 브라우저에서 엽니다.
2. 실습용 Google 계정으로 로그인하고 권한을 승인합니다.
3. 브라우저 화면(`sdk.cloud.google.com`)에 표시된 **일회용 인증 코드**를 복사합니다.
4. 대기 중인 터미널 프롬프트에 코드를 붙여넣고 `Enter`를 누릅니다.
5. 잠시 후 `Session READY` 메시지가 나오면 무료 Colab VM 집이 준비된 것입니다!

세션 상태를 확인해 봅시다.

```bash
colab sessions
colab status -s agent-house
```

---

## 3. Google Drive 마운트하기 (`colab drivemount`)

이제 Agent가 작업 결과를 안전하게 보관할 수 있도록 Google Drive를 VM의 `/content/drive`에 마운트합니다.

```bash
colab drivemount -s agent-house
```

실행하면 Drive 접근을 위한 **별도의 Google OAuth 승인 URL**이 출력(또는 브라우저 자동 열림)됩니다.

1. 방금 세션 생성에 쓴 **동일한 Google 계정**으로 Drive 접근 권한을 승인합니다.
2. 터미널로 돌아와 `Enter`를 누르면 VM까지 인증 정보가 전달됩니다.

---

## 4. 마운트 검증 및 전용 폴더(`colab-agent-house`) 만들기

마운트가 정상 완료되었는지 확인하고, Agent 전용 하위 폴더 `/content/drive/MyDrive/colab-agent-house`를 생성합니다.

```bash
colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py
```

정상 출력 예시:

```text
Initial mount status (/content/drive): True
Drive mounted: True
Agent house directory ready: /content/drive/MyDrive/colab-agent-house
Entries inside colab-agent-house (0): []
```

이어서 다음 단계 실습에 사용할 샘플 파일들도 미리 만들어 둡니다.

```bash
colab exec -s agent-house -f scripts/setup_sandbox_files.py
```

---

## 5. 실전 트러블슈팅 (2026-11-24 검증 기록 기반)

현장 실습에서 자주 만나는 3가지 이슈와 검증된 해결 방법입니다.

### Case A. `colab drivemount`가 성공한 것처럼 끝났는데 실제로는 마운트가 안 된 경우

`colab drivemount` 실행 시 런타임에서 `ValueError: mount failed`가 발생했는데 CLI 종료 코드는 `0`으로 끝나는 경우가 있습니다. 이때 `os.path.ismount('/content/drive')`는 `False`를 반환합니다.

**해결책**: 인증 정보는 이미 VM에 전달된 상태인 경우가 많으므로, **같은 런타임에서 Python으로 마운트를 다시 시도**하면 성공합니다. 이미 준비된 재시도 스크립트를 실행하세요.

```bash
colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py
```

> 이 스크립트는 내부적으로 `from google.colab import drive; drive.mount('/content/drive', timeout_ms=30000)`를 실행하고 `os.path.ismount('/content/drive')`가 `True`인지 검증합니다.

### Case B. OS 키링(Keyring)이 없거나 잠겨 있어 매번 OAuth 재인증이 뜨는 경우

Linux 헤드리스 환경이나 키링 데몬이 없는 컨테이너, 혹은 macOS 키체인 접근이 거부된 환경에서는 CLI가 OAuth 토큰을 저장하지 못해 명령마다 다시 인증을 요구할 수 있습니다.

**해결책**:
- **macOS**: 키체인 접근 팝업이 뜨면 "항상 허용"을 선택합니다.
- **Linux**: `SecretService`(gnome-keyring/KWallet)가 잠금 해제되어 있는지 확인합니다.
- **대안 (`--auth=adc`)**: `gcloud` CLI가 설치되어 있다면 Application Default Credentials(ADC) 방식을 쓸 수 있습니다. 이때 Colab 세션 백엔드가 요구하는 4개 스코프를 모두 지정해야 합니다.

```bash
gcloud auth application-default login \
  --scopes=openid,https://www.googleapis.com/auth/cloud-platform,https://www.googleapis.com/auth/userinfo.email,https://www.googleapis.com/auth/colaboratory

# 실행 시 --auth=adc를 서브커맨드 앞에 붙입니다
colab --auth=adc sessions
```

### Case C. `401 Unauthorized` / `403 Forbidden` 오류가 나는 경우

다른 Google 계정으로 로그인했거나 스코프가 빠진 토큰이 캐시되어 있을 수 있습니다.

```bash
# 현재 CLI가 사용 중인 이메일과 스코프 확인
colab whoami

# 캐시된 토큰 초기화 후 재로그인
colab logout
colab new -s agent-house
```

> **주의**: `colab auth`는 CLI 자체가 아니라 **VM 내부 코드가 BigQuery/GCS를 호출할 때** 쓰는 GCP 인증 명령입니다. CLI 401/403 오류를 고치려고 `colab auth`를 실행하지 마세요.

---

## 보너스: 브라우저에서 내 Agent의 Colab 집 구경하기

```bash
# 브라우저로 현재 CLI 세션에 연결된 Colab 노트북 UI 열기
colab url -s agent-house --open
```

`--open`을 빼면 터미널에 URL만 출력되므로 원하는 브라우저 프로필(실습용 서브 계정 브라우저 등)에 붙여넣어 열 수도 있습니다.

이제 [Step 2: 범용 터미널 Agent에 `SKILL.md` 입히기](02-agent-skill-integration.md)로 이동합니다!
