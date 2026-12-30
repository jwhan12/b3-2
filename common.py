"""CLI 공통 오류와 민감정보 마스킹."""

import re  # 정규표현식 다루는 표준 내장 라이브러리


class DraftError(Exception):  # 개발자가 직접 정의한 사용자 정의 예외
    """프로그램 실행 및 초안 생성 과정에서 발생하는 오류를 공통된 방식으로 전달하여 사용자가 터미널에서 확인할 수 있는 오류."""


def mask(text):  # sk-로 시작하고 뒤에 영어 대소문자, 숫자, 언더바, 하이픈으로 이루어진 문자열이 12자 이상 이어지는 부분을 찾음. 이를 [API_KEY]로 변경
    text = re.sub(r"sk-[A-Za-z0-9_-]{12,}", "[API_KEY]", text)
    text = re.sub(
        r"""(?i)(\b(?:[\w-]*api[_-]?key|access[_-]?token)\b["']?\s*[:=]\s*["']?)[^\s"',;#}]+""",
        r"\1[API_KEY]", text,
    )
    return re.sub(r"[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL]", text)  # 이메일 주소 패턴과 일치하는 문자열을 [EMAIL]로 교체
