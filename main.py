"""Git 변경 사항으로 커밋 메시지와 PR 초안을 생성한다."""

import argparse
import os
import re
import sys
from pathlib import Path

from api_client import request_draft
from common import DraftError, mask
from draft import render
from git_changes import collect_changes


DEFAULT_MODEL = "gpt-5.4-mini"


def load_env():
    """스크립트 옆 설정을 읽되 기존 환경변수는 유지한다."""
    path = Path(__file__).resolve().with_name(".env")
    try:
        lines = path.read_text(encoding="utf-8-sig").splitlines()
    except FileNotFoundError:
        return
    except (OSError, UnicodeError) as exc:
        raise DraftError("main.py 옆 .env 파일을 읽을 수 없습니다.") from exc
    for number, raw in enumerate(lines, 1):
        entry = re.match(r"^\s*(?:export\s+)?(OPENAI_API_KEY|OPENAI_MODEL)\s*=(.*)$", raw)
        if not entry:
            continue
        name, value = entry.groups()
        parsed = re.fullmatch(r"\s*(?:'([^']*)'|\"([^\"]*)\"|([^#\s'\"]*))\s*(?:#.*)?", value)
        if not parsed:
            raise DraftError(f".env {number}번째 줄의 설정 형식을 확인하세요.")
        os.environ.setdefault(name, next(part for part in parsed.groups() if part is not None))


def main(argv=None):  # CLI 인자 분석
    parser = argparse.ArgumentParser(description="Git 변경 사항으로 한국어 커밋·PR 초안을 생성합니다.")
    parser.add_argument("command", choices=["commit", "pr"], help="생성할 초안 종류")
    parser.add_argument("--model", help=f"호출할 모델 (OPENAI_MODEL 설정, 없으면 {DEFAULT_MODEL})")
    parser.add_argument("--temperature", type=float, default=0.2, help="표현 다양성 (0~2, 기본 0.2)")
    parser.add_argument("--max-tokens", type=int, default=1200, help="응답 토큰 상한 (기본 1200)")
    parser.add_argument("--safe-mode", action="store_true", help="전송할 API 키 패턴과 이메일 마스킹")
    args = parser.parse_args(argv)
    if not 0 <= args.temperature <= 2 or args.max_tokens < 1:
        parser.error("--temperature는 0~2, --max-tokens는 양의 정수여야 합니다.")
    try:
        changes = collect_changes()
        if not changes:  # 변경 사항 없을 경우
            print("변경 사항이 없습니다.")
            return 0
        load_env()  # .env 파일 읽기
        args.model = args.model or os.environ.get("OPENAI_MODEL", "").strip() or DEFAULT_MODEL  # 사용할 AI 모델 결정
        key = os.environ.get("OPENAI_API_KEY", "").strip()  # 환경변수에 저장된 API 키
        if not key:
            raise DraftError("main.py 옆 .env 또는 환경변수에 OPENAI_API_KEY를 설정하세요.")
        if args.safe_mode:  # safe-mode 옵션이 켜져 있으면 API 키와 이메일 주소를 마스킹
            changes = {name: mask(value) for name, value in changes.items()}
        print("[INFO] 변경 파일 목록\n" + changes["status"].rstrip("\n"), file=sys.stderr)
        print(render(args.command, request_draft(args, changes, key)))
    except FileNotFoundError:
        print("[ERROR] Git 실행 파일을 찾을 수 없습니다.", file=sys.stderr)
        return 1
    except DraftError as exc:
        print(f"[ERROR] {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
