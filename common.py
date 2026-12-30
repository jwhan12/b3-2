"""CLI 공통 오류와 민감정보 마스킹."""

import re


class DraftError(Exception):  # 개발자가 직접 정의한 사용자 정의 예외
    """프로그램 실행 및 초안 생성 과정에서 발생하는 오류를 공통된 방식으로 전달하여 사용자가 터미널에서 확인할 수 있는 오류."""


def mask(text):
    text = re.sub(r"sk-[A-Za-z0-9_-]{12,}", "[API_KEY]", text)  # 12개 이상의 영숫자와 특수문자로 구성된 키를 [API_KEY]로 마스킹
    text = re.sub(
        r"""(?i)(\b(?:[\w-]*api[_-]?key|access[_-]?token)\b["']?\s*[:=]\s*["']?)[^\s"',;#}]+""",
        r"\1[API_KEY]", text,
    )
    return re.sub(r"[\w.+%-]+@[\w.-]+\.[A-Za-z]{2,}", "[EMAIL]", text)  # 이메일 주소 패턴과 일치하는 문자열을 [EMAIL]로 교체
