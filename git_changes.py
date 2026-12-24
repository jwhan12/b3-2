"""Git 작업 트리의 변경 사항을 수집한다."""

import subprocess  # Python 프로그램 안에서 다른 프로그램을 실행
from pathlib import Path

from common import DraftError


def git(*args):  # 사용자가 수정한 코드를 Git 명령으로 실행하고 결과를 문자열로 반환
    result = subprocess.run(
        ["git", "-c", "core.quotePath=false", *args],
        capture_output=True, encoding="utf-8", errors="replace",
    )
    if result.returncode:
        raise DraftError(f"Git 명령 실패: {result.stderr.strip()}")
    return result.stdout


def collect_changes():
    if not Path(".git").exists():
        raise DraftError("Git 저장소 루트 디렉토리에서 실행하세요.")
    status = git("status", "--porcelain=v1", "--untracked-files=all")
    if not status:
        return {}
    diff_args = ("--no-color", "--no-ext-diff", "--no-textconv", "--")
    return {
        "status": status,
        "staged_diff": git("diff", "--cached", *diff_args),
        "unstaged_diff": git("diff", *diff_args),
    }
