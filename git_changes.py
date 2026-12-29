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


def collect_changes():  # 변경사항 수집 후 딕셔너리로 반환
    if not Path(".git").exists():  # 현재 실행 위치가 Git 저장소 루트인지 확인
        raise DraftError("Git 저장소 루트 디렉토리에서 실행하세요.")
    status = git("status", "--porcelain=v1", "--untracked-files=all")  # 명령어 결과값을 status 저장(변경 파일 확인)
    if not status:
        return {}  # 변경 사항이 없으면 빈 딕셔너리 반환
    diff_args = ("--no-color", "--no-ext-diff", "--no-textconv", "--")
    return {
        "status": status,  # 어떤 파일이 변경되고 어떤 상태인지
        "staged_diff": git("diff", "--cached", *diff_args),  # 마지막 커밋과 스테이징 영역(git add)의 차이를 확인
        "unstaged_diff": git("diff", *diff_args),  # 아직 git add에 반영되지 않은 추적 중인 파일의 변경 내용
    }
