#!/usr/bin/env bash
set -euo pipefail

CHECK_AUTH=false
if [[ "${1:-}" == "--check-auth" ]]; then
  CHECK_AUTH=true
fi

echo "=== Google Colab Agent House 환경 점검 ==="

OS_NAME="$(uname -s)"
case "${OS_NAME}" in
  Darwin)
    echo "[OK] OS: macOS (${OS_NAME})"
    ;;
  Linux)
    if grep -qi microsoft /proc/version 2>/dev/null; then
      echo "[OK] OS: Linux (WSL2)"
    else
      echo "[OK] OS: Linux"
    fi
    ;;
  *)
    echo "[WARN] OS: ${OS_NAME} - google-colab-cli는 macOS/Linux(또는 Windows WSL2)만 지원합니다."
    ;;
esac

if command -v python3 >/dev/null 2>&1; then
  echo "[OK] python3: $(python3 --version)"
else
  echo "[FAIL] python3를 찾을 수 없습니다. Python 3.11+를 설치하세요."
fi

if command -v uv >/dev/null 2>&1; then
  echo "[OK] uv: $(uv --version)"
else
  echo "[INFO] uv가 없습니다. pip 대신 uv 사용을 권장합니다: https://docs.astral.sh/uv/"
fi

if command -v colab >/dev/null 2>&1; then
  COLAB_VER="$(colab version 2>/dev/null || colab --version 2>/dev/null || echo 'installed')"
  echo "[OK] colab CLI: ${COLAB_VER}"
  if [[ "${CHECK_AUTH}" == "true" ]]; then
    echo "--- colab sessions 확인 ---"
    if colab sessions; then
      echo "[OK] Colab CLI 인증 확인 완료"
    else
      echo "[WARN] Colab CLI 인증이 아직 완료되지 않았거나 세션 조회에 실패했습니다."
    fi
  else
    echo "[INFO] 인증 상태까지 확인하려면: bash scripts/check_env.sh --check-auth"
  fi
else
  echo "[MISSING] colab CLI가 설치되어 있지 않습니다."
  echo "          설치 명령: uv tool install google-colab-cli"
fi
