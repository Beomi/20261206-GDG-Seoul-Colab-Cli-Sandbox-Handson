"""Colab VM 내부에서 Google Drive 마운트 상태를 확인하고 필요 시 재시도합니다.

사용 예:
    colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py
"""

import os
import sys

MOUNT_POINT = "/content/drive"
AGENT_HOUSE_DIR = "/content/drive/MyDrive/colab-agent-house"


def main() -> int:
    already_mounted = os.path.ismount(MOUNT_POINT)
    print(f"Initial mount status ({MOUNT_POINT}): {already_mounted}")

    if not already_mounted:
        try:
            from google.colab import drive
        except ImportError as exc:
            print(f"[ERROR] google.colab 모듈을 불러올 수 없습니다: {exc}", file=sys.stderr)
            print("이 스크립트는 로컬 PC가 아니라 'colab exec'로 Colab VM에서 실행해야 합니다.", file=sys.stderr)
            return 1

        print("Attempting drive.mount('/content/drive', timeout_ms=30000)...")
        drive.mount(MOUNT_POINT, timeout_ms=30000)

    mounted = os.path.ismount(MOUNT_POINT)
    print(f"Drive mounted: {mounted}")
    if not mounted:
        print(
            "[ERROR] 마운트에 실패했습니다. 먼저 로컬 터미널에서 "
            "'colab drivemount -s agent-house'로 Drive 승인을 완료해 주세요.",
            file=sys.stderr,
        )
        return 1

    os.makedirs(AGENT_HOUSE_DIR, exist_ok=True)
    entries = sorted(os.listdir(AGENT_HOUSE_DIR))
    print(f"Agent house directory ready: {AGENT_HOUSE_DIR}")
    print(f"Entries inside colab-agent-house ({len(entries)}): {entries}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
