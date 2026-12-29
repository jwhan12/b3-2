"""코디세이 API 요청과 응답 처리를 담당한다."""

import http.client
import json
import sys
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from common import DraftError, mask
from draft import build_prompt


API_BASE_URL = "https://copa.codyssey.kr/v1"


def http_error_detail(error):  # request_draft 내부에서 API 요청 중 HTTP 오류 발생 시 호출
    """서버 응답에서 표시할 오류 필드만 추출한다."""
    try:
        body = json.loads(error.read(8192))  # 서버의 오류 응답 본문을 최대 8192바이트까지 읽어 JSON을 파이썬 객체로 변환
    except (ValueError, OSError, http.client.HTTPException):
        return ""  # 변환 과정에서 오류 발생시 빈 문자열 반환
    if not isinstance(body, dict) or not isinstance(body.get("error"), dict):  # 딕셔너리인지 확인하고, error 키가 딕셔너리인지 확인
        return ""
    details = []
    for field in ("message", "code"):
        value = body["error"].get(field)
        if isinstance(value, str) and value.strip():
            details.append(f"{field}={value}")
    return " (" + "; ".join(details) + ")" if details else ""  # 오류 정보를 문자열로 반환


def log_usage(result):  # API 응답에서 토큰 사용량을 추출하여 터미널에 출력
    usage = result.get("usage") if isinstance(result, dict) else None  # result가 딕셔너리이면 usage 키에 해당하는 값 추출
    if isinstance(usage, dict):
        counts = []  # 반복문 통해 토큰 사용량 담을 빈 리스트
        for label, field in (("입력", "prompt_tokens"), ("출력", "completion_tokens"),
                             ("전체", "total_tokens")):
            count = usage.get(field)
            counts.append(f"{label} {count if type(count) is int and count >= 0 else '미제공'}")  # 토큰 사용량 점검
        print("[INFO] 토큰 사용량: " + ", ".join(counts), file=sys.stderr)


def request_draft(args, changes, key):  # (사용자 실행 옵션, Git 변경 사항, 환경변수 API 키)
    payload = {  # API 서버에 전달할 요청 데이터 담은 딕셔너리
        "model": args.model,
        "max_completion_tokens": args.max_tokens,
        "messages": [
            {"role": "system", "content": build_prompt(args.command)},  # 프롬프트 작성 지시
            {"role": "user", "content": json.dumps(changes, ensure_ascii=False)},  # 실제 변경 사항을 JSON 문자열로 전달
        ],
    }
    if args.model not in {"gpt-5-mini", "gpt-5.4-mini"}:
        payload["temperature"] = args.temperature
    try:
        request = Request(
            f"{API_BASE_URL}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"},
        )
    except ValueError as exc:
        raise DraftError("코디세이 API 요청을 생성할 수 없습니다.") from exc
    print("[INFO] 코디세이 API 요청 1회", file=sys.stderr)
    try:
        with urlopen(request, timeout=60) as response:  # 서버에 API 요청 전송 후 응답 수신
            result = json.load(response)  # 응답 JSON을 파이썬 객체로 변환
        log_usage(result)  # API 응답에서 토큰 사용량을 추출하여 터미널에 출력
        choice = result["choices"][0]
        if choice["finish_reason"] == "length":
            raise DraftError("응답이 출력 한도에 도달했습니다. --max-tokens 값을 높이세요.")
        draft = json.loads(choice["message"]["content"]) # 응답 메시지에서 초안 JSON 객체 추출
    except HTTPError as exc:  # API 요청 중 HTTP 오류 발생 시
        reasons = {400: "모델·옵션 또는 입력 크기 확인", 401: "API 키 인증 실패",
                   403: "접근 권한 확인", 404: "모델 이름 또는 접근 권한 확인",
                   429: "요청 한도 또는 API 잔액 확인"}
        reason = reasons.get(exc.code, exc.reason)
        message = f"코디세이 HTTP {exc.code} (model={args.model}): {reason}{http_error_detail(exc)}"
        if key:
            message = message.replace(key, "[API_KEY]")
        raise DraftError(" ".join(mask(message).split())) from exc
    except (URLError, OSError, http.client.HTTPException) as exc:
        raise DraftError(f"코디세이 네트워크 오류: {exc}") from exc
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise DraftError("코디세이 응답의 JSON 또는 메시지 형식을 확인할 수 없습니다.") from exc
    if not isinstance(draft, dict):
        raise DraftError("코디세이 응답에 초안 객체가 없습니다.")
    return draft
