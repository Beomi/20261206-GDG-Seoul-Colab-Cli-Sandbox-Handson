"""실습용 Colab 샌드박스 파일(/content/sandbox)과 Drive 작업실 파일들을 생성합니다.

사용 예:
    colab exec -s agent-house -f scripts/setup_sandbox_files.py
"""

import os
import sys
from pathlib import Path

MOUNT_POINT = "/content/drive"
SANDBOX_DIR = Path("/content/sandbox")
HOUSE_DIR = Path("/content/drive/MyDrive/colab-agent-house")


def write_text(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def main() -> int:
    if not os.path.ismount(MOUNT_POINT):
        print(
            f"[ERROR] {MOUNT_POINT}가 마운트되어 있지 않습니다.\n"
            "먼저 'colab drivemount -s agent-house' 또는 "
            "'colab exec -s agent-house --timeout 45 -f scripts/mount_drive_retry.py'를 실행하세요.",
            file=sys.stderr,
        )
        return 1

    # 1. 임시 VM 샌드박스 파일 (/content/sandbox)
    write_text(
        SANDBOX_DIR / "README.txt",
        "이 폴더(/content/sandbox)는 Colab VM 내부의 임시 작업 공간입니다.\n"
        "VM을 종료(colab stop)하면 사라지지만, 내 노트북(로컬 PC)에는 전혀 영향이 없습니다.\n",
    )
    write_text(
        SANDBOX_DIR / "temp_log.txt",
        "[INFO] sandbox initialized\n[INFO] ready for agent experiments\n",
    )
    write_text(
        SANDBOX_DIR / "scratch" / "experiment.py",
        'print("Hello from /content/sandbox!")\n',
    )

    # 2. 영구 Google Drive 작업실 파일 (/content/drive/MyDrive/colab-agent-house)
    write_text(
        HOUSE_DIR / "report.md",
        "# Agent House 주간 리포트 (v1)\n\n"
        "- 상태: 초기 버전 생성 완료\n"
        "- 데이터 파일: data/expenses.csv\n"
        "- 메모: 버전 관리 복구 실습을 위해 v1 내용을 보존합니다.\n",
    )
    write_text(
        HOUSE_DIR / "drafts" / "idea_1.txt",
        "아이디어 1: Agent에게 로컬 파일 권한 대신 Colab VM + Drive 작업실 주기\n",
    )
    write_text(
        HOUSE_DIR / "drafts" / "idea_2.txt",
        "아이디어 2: 실수로 파일을 지워도 Google Drive 휴지통에서 30일 내 복구 가능\n",
    )
    write_text(
        HOUSE_DIR / "data" / "expenses.csv",
        "date,category,item,amount_krw\n"
        "2026-12-01,Infra,Colab Free Tier,0\n"
        "2026-12-02,Coffee,Workshop Coffee,5500\n"
        "2026-12-03,Books,Agent Design Guide,28000\n"
        "2026-12-04,Coffee,Team Latte,6000\n"
        "2026-12-05,Snacks,GDG Meetup Snacks,18000\n",
    )

    os.sync()

    print("=== 실습용 파일 생성 완료 ===")
    for root in (SANDBOX_DIR, HOUSE_DIR):
        print(f"\n[{root}]")
        for current, dirs, files in os.walk(root):
            dirs.sort()
            files.sort()
            rel = Path(current).relative_to(root)
            prefix = "" if str(rel) == "." else f"{rel}/"
            for name in files:
                print(f"  - {prefix}{name}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
