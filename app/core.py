"""핵심 규칙 — 발신 전에 반드시 통과해야 하는 검사들.

이 파일은 FastAPI·CLI·웹 화면이 **같은 판정**을 쓰도록 만드는 단일 구현이다.
화면에서 "보낼 수 있다"고 했는데 서버가 거부하거나 그 반대가 되면, 사용자는
어느 쪽을 믿어야 할지 모른다. 그래서 판정 로직은 여기에만 있고 테스트가 붙는다.

규칙 요약
  1. 번호는 숫자만 남기고 정규화한다. 국내 0으로 시작하면 +82 로도 바꿀 수 있다.
  2. 본문은 바이트로 센다(한글 2바이트, ASCII 1바이트). 90바이트까지 SMS,
     2000바이트까지 LMS, 그 이상은 MMS 로 본다.
  3. 치환 변수는 `{이름}` 형식. 값이 없는 변수는 **보내지 않고** 실패시킨다.
     빈 이름으로 나간 문자는 되돌릴 수 없기 때문이다.
  4. 수신자는 정규화·중복 제거·형식 검증을 거친다. 잘못된 번호는 조용히 버리지 않고
     결과에 이유와 함께 남긴다.
  5. 발신번호는 등록 목록에 있어야 한다(전기통신사업법 제84조의2 사전등록제).
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field

from .pii import mask_text, scan_fields, scan_pii, summarize

SMS_BYTES = 90
LMS_BYTES = 2000
VARIABLE = re.compile(r"\{([^{}\s][^{}]*)\}")

# 국내 이동전화 식별번호(010·011·016·017·018·019). 그 외는 유선·대표번호로 본다.
MOBILE_PREFIX = re.compile(r"^01[016789]\d{7,8}$")
LANDLINE_PREFIX = re.compile(r"^(02|0[3-6][0-9])\d{7,8}$")


def normalize_kr(number: str) -> str:
    """'010-1234-5678', '010 1234 5678', '+82 10-1234-5678' → '01012345678'.

    국제형(+82)은 국내형으로 되돌린다. 숫자 외 문자는 모두 버린다.
    """
    if not number:
        return ""
    raw = str(number).strip()
    digits = re.sub(r"[^0-9+]", "", raw)
    if digits.startswith("+82"):
        digits = "0" + digits[3:]
    elif digits.startswith("0082"):
        digits = "0" + digits[4:]
    return digits.lstrip("+")


def to_e164_kr(number: str) -> str:
    """Twilio 등 국제 발송용 E.164(+821012345678)."""
    n = normalize_kr(number)
    if n.startswith("0"):
        return "+82" + n[1:]
    return "+" + n


def is_mobile(number: str) -> bool:
    return bool(MOBILE_PREFIX.match(normalize_kr(number)))


def is_valid_number(number: str) -> bool:
    n = normalize_kr(number)
    return bool(MOBILE_PREFIX.match(n) or LANDLINE_PREFIX.match(n))


def mask_number(number: str) -> str:
    """화면·로그용 가림: 010****5678."""
    n = normalize_kr(number)
    if len(n) < 7:
        return "*" * len(n)
    return f"{n[:3]}****{n[-4:]}"


def byte_length(text: str) -> int:
    """한글 2바이트 기준(EUC-KR 계열) 바이트 수. 이모지 등은 4바이트로 센다."""
    total = 0
    for ch in text:
        code = ord(ch)
        if code <= 0x7F:
            total += 1
        elif code <= 0xFFFF:
            total += 2
        else:
            total += 4
    return total


@dataclass
class MessageShape:
    kind: str            # SMS | LMS | MMS
    bytes: int
    chars: int
    limit: int
    over_by: int
    parts: int

    def as_dict(self) -> dict:
        return {
            "kind": self.kind, "bytes": self.bytes, "chars": self.chars,
            "limit": self.limit, "over_by": self.over_by, "parts": self.parts,
        }


def classify_message(text: str, has_image: bool = False) -> MessageShape:
    """본문 길이로 SMS/LMS/MMS 를 판정한다."""
    size = byte_length(text)
    chars = len(text)
    if has_image:
        return MessageShape("MMS", size, chars, LMS_BYTES, max(0, size - LMS_BYTES), 1)
    if size <= SMS_BYTES:
        return MessageShape("SMS", size, chars, SMS_BYTES, 0, 1)
    parts = 1 if size <= LMS_BYTES else -(-size // LMS_BYTES)
    return MessageShape("LMS", size, chars, LMS_BYTES, max(0, size - LMS_BYTES), parts)


# ------------------------------------------------------------------
#  치환 변수
# ------------------------------------------------------------------
def template_variables(text: str) -> list[str]:
    """본문에 등장하는 변수 이름(중복 제거, 등장 순서)."""
    seen, out = set(), []
    for name in VARIABLE.findall(text or ""):
        key = name.strip()
        if key and key not in seen:
            seen.add(key)
            out.append(key)
    return out


def render_template(text: str, values: dict[str, str]) -> str:
    """`{이름}` 을 값으로 바꾼다. 값이 없으면 KeyError — 빈칸으로 내보내지 않는다."""
    missing = [name for name in template_variables(text) if name not in values]
    if missing:
        raise KeyError(", ".join(missing))
    out = VARIABLE.sub(lambda m: str(values[m.group(1).strip()]), text)
    return out


# ------------------------------------------------------------------
#  수신자 파싱
# ------------------------------------------------------------------
@dataclass
class Recipient:
    number: str
    values: dict[str, str] = field(default_factory=dict)
    valid: bool = True
    reason: str = ""


@dataclass
class ParseResult:
    recipients: list[Recipient]
    duplicates: int
    invalid: int
    variables: list[str]

    @property
    def valid_recipients(self) -> list[Recipient]:
        return [r for r in self.recipients if r.valid]


def parse_recipients(payload: str, template: str) -> ParseResult:
    """줄바꿈 또는 CSV 붙여넣기를 수신자 목록으로 바꾼다.

    - 첫 줄이 머리글이면 '전화번호/번호/phone' 열을 찾고, 나머지 열은 변수로 쓴다.
    - 머리글이 없으면 첫 열이 번호, 나머지는 template 의 변수 순서대로 매핑한다.
    - 중복 번호는 첫 줄만 남기고 세어서 보고한다.
    """
    names = template_variables(template)
    text = (payload or "").strip()
    if not text:
        return ParseResult([], 0, 0, names)

    rows = list(csv.reader(io.StringIO(text)))
    rows = [r for r in rows if any(cell.strip() for cell in r)]
    if not rows:
        return ParseResult([], 0, 0, names)

    header = [c.strip() for c in rows[0]]
    number_col = None
    lowered = [c.lower() for c in header]
    for idx, cell in enumerate(lowered):
        if cell in ("전화번호", "번호", "phone", "number", "to", "수신번호"):
            number_col = idx
            break
    has_header = number_col is not None
    if has_header:
        var_cols = {header[i]: i for i in range(len(header)) if i != number_col}
        body = rows[1:]
    else:
        number_col = 0
        var_cols = {name: i + 1 for i, name in enumerate(names)}
        body = rows

    seen, out = set(), []
    duplicates = invalid = 0
    for row in body:
        if len(row) <= number_col:
            continue
        number = normalize_kr(row[number_col])
        values = {}
        for name, idx in var_cols.items():
            values[name] = row[idx].strip() if idx < len(row) else ""
        if not number:
            continue
        if number in seen:
            duplicates += 1
            continue
        seen.add(number)
        if not is_valid_number(number):
            invalid += 1
            out.append(Recipient(number, values, valid=False,
                                 reason="번호 형식이 올바르지 않습니다"))
            continue
        out.append(Recipient(number, values))
    return ParseResult(out, duplicates, invalid, names)


# ------------------------------------------------------------------
#  발신번호·한도
# ------------------------------------------------------------------
def check_sender(sender: str, allowed: list[str]) -> tuple[bool, str]:
    """발신번호가 등록 목록에 있는지. 목록이 비어 있으면 mock 모드로 본다."""
    if not allowed:
        return True, ""
    s = normalize_kr(sender)
    if not s:
        return False, "발신번호가 비어 있습니다"
    if s in {normalize_kr(a) for a in allowed}:
        return True, ""
    return False, "발신번호가 등록 목록에 없습니다(사전등록 필요)"


@dataclass
class BodyCheck:
    ok: bool
    problems: list[str]
    shape: MessageShape
    pii: dict = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {"ok": self.ok, "problems": self.problems, "pii": self.pii, **self.shape.as_dict()}


SPAM_HINTS = ("광고", "수신거부", "(광고)")


def check_body(text: str, has_image: bool = False) -> BodyCheck:
    """본문 자체의 문제(빈 본문·과길이·광고 표기 누락)와 민감정보를 본다."""
    problems = []
    shape = classify_message(text, has_image)
    if not text.strip():
        problems.append("본문이 비어 있습니다")
    if shape.over_by > 0:
        problems.append(f"LMS 한도를 {shape.over_by}바이트 초과합니다")
    if any(h in text for h in ("광고", "홍보", "이벤트")) and "수신거부" not in text:
        problems.append("광고성 문자에는 수신거부 안내가 필요합니다(정보통신망법 제50조)")
    # 민감정보: 주민등록번호·카드번호는 차단, 전화·계좌·이메일은 경고
    pii = summarize(scan_pii(text))
    problems.extend(pii["blockers"])
    return BodyCheck(not problems, problems, shape, pii)


def cost_estimate(count: int, kind: str, unit_sms: int = 20, unit_lms: int = 50) -> int:
    """발송사 기준 대략 요금(원). 실제 청구는 발송사 요율을 따른다."""
    unit = unit_lms if kind in ("LMS", "MMS") else unit_sms
    return count * unit
