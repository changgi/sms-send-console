"""발송 전 민감정보(PII) 가드 — 본문·명단에 섞인 개인정보를 보내기 전에 찾는다.

`kofiu-harness`의 0바이트 PII 마스킹(v7)에서 규칙을 가져와, **문자 발송**에 필요한
만큼만 좁혀 옮긴 모듈이다(주민등록번호·카드번호·계좌번호·휴대전화·이메일).

설계 원칙
  1. 정밀도 우선 — 확실한 패턴만 잡는다. 주민등록번호는 생년월일(월·일)과 성별
     자리를 확인하고, 카드번호는 Luhn 검사를 통과해야 한다. 애매한 숫자는 계좌번호
     후보로만 남긴다.
  2. 두 단계 — **차단(hard)** 과 **경고(warn)** 를 나눈다.
       hard: 주민등록번호·카드번호 — 문자에 실려 나가면 되돌릴 수 없다. 서버가 422로 막는다.
       warn: 계좌번호·휴대전화·이메일 — 안내 문구에 정당하게 들어갈 수 있다. 알리기만 한다.
  3. 가린 값만 돌려준다 — API 응답·로그에는 원문을 싣지 않는다(마스킹된 미리보기만).
  4. 화면(assets/core.js)과 같은 규칙 — scripts/parity_check.py 가 양쪽 결과를 대조한다.

마스킹 모양(예)
  주민등록번호 900101-1234567 → 900101-1******
  카드번호     4242-4242-4242-4242 → 4242-****-****-4242
  계좌번호     110-552-778811 → 110-***-******
  휴대전화     010-1234-5678 → 010-****-5678
  이메일       honggildong@naver.com → ho***@naver.com
"""
from __future__ import annotations

import re
from collections import OrderedDict

TYPE_LABELS = OrderedDict([
    ("rrn", "주민등록번호"),
    ("card", "카드번호"),
    ("phone", "전화번호"),
    ("acct", "계좌번호"),
    ("email", "이메일"),
])
HARD_TYPES = ("rrn", "card")

# [0-9] 만 쓴다 — 파이썬 \d 는 유니코드 숫자까지 잡아 화면(JS)과 답이 갈린다.
RRN_HYPHEN = re.compile(r"[0-9]{6}-[0-9]{7}")
RRN_PLAIN = re.compile(r"[0-9]{13}")
CARD_SEP = re.compile(r"([0-9]{4})([- ]?)([0-9]{4})\2([0-9]{4})\2([0-9]{4})")
CARD_PLAIN = re.compile(r"[0-9]{16}")
PHONE_MOBILE = re.compile(r"01[016789][- ]?[0-9]{3,4}[- ]?[0-9]{4}")
PHONE_LAND = re.compile(r"0(?:2|[3-6][0-9])[- ]?[0-9]{3,4}[- ]?[0-9]{4}")
ACCT = re.compile(r"[0-9]{2,6}(?:-[0-9]{2,6}){1,3}")
EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")

# 잘못된 날짜(13월 32일)는 주민등록번호가 아니다 — 오탐을 줄인다.
_MONTH_DAY_OK = {(m, d) for m in range(1, 13) for d in range(1, 32)}


def _digits(text: str) -> str:
    return "".join(ch for ch in text if "0" <= ch <= "9")


def _is_boundary(text: str, start: int, end: int) -> bool:
    """앞뒤가 숫자면 더 큰 숫자의 일부다(예: 16자리 카드 안의 13자리)."""
    if start > 0 and "0" <= text[start - 1] <= "9":
        return False
    if end < len(text) and "0" <= text[end] <= "9":
        return False
    return True


def _valid_rrn(text: str, start: int, end: int) -> bool:
    digits = _digits(text[start:end])
    if len(digits) != 13:
        return False
    if not _is_boundary(text, start, end):
        return False
    month, day = int(digits[2:4]), int(digits[4:6])
    if (month, day) not in _MONTH_DAY_OK:
        return False
    return digits[6] in "12345678"


def _luhn(digits: str) -> bool:
    total = 0
    for i, ch in enumerate(reversed(digits)):
        n = ord(ch) - 48
        if i % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _valid_card(text: str, start: int, end: int) -> bool:
    digits = _digits(text[start:end])
    if len(digits) != 16 or not _is_boundary(text, start, end):
        return False
    return _luhn(digits)


def mask_rrn(raw: str) -> str:
    d = _digits(raw)
    if len(d) != 13:
        return "*" * len(raw)
    return f"{d[:6]}-{d[6]}" + "*" * 6


def mask_card(raw: str) -> str:
    d = _digits(raw)
    if len(d) != 16:
        return "*" * len(raw)
    return f"{d[:4]}-****-****-{d[-4:]}"


def _mask_keep_edges(raw: str) -> str:
    """전화·계좌 — 구분자는 살리고, 앞 3자리·뒤 4자리(전화) 밖의 숫자를 * 로."""
    digits = _digits(raw)
    if len(digits) < 8:
        return "*" * len(raw)
    out, seen = [], 0
    for ch in raw:
        if "0" <= ch <= "9":
            keep = seen < 3 or seen >= len(digits) - 4
            out.append(ch if keep else "*")
            seen += 1
        else:
            out.append(ch)
    return "".join(out)


def mask_acct(raw: str) -> str:
    """계좌번호는 앞 3자리만 남긴다(은행 식별 목적)."""
    out, seen = [], 0
    for ch in raw:
        if "0" <= ch <= "9":
            out.append(ch if seen < 3 else "*")
            seen += 1
        else:
            out.append(ch)
    return "".join(out)


def mask_email(raw: str) -> str:
    local, _, domain = raw.partition("@")
    if not domain:
        return "***"
    head = local[:2] if len(local) >= 2 else local[:1]
    return f"{head}***@{domain}"


MASKERS = {
    "rrn": mask_rrn,
    "card": mask_card,
    "phone": _mask_keep_edges,
    "acct": mask_acct,
    "email": mask_email,
}


def _candidates(text: str, rule: str):
    """규칙별 후보 (start, end) — 검증을 통과한 것만."""
    if rule == "rrn":
        for rx in (RRN_HYPHEN, RRN_PLAIN):
            for m in rx.finditer(text):
                if _valid_rrn(text, m.start(), m.end()):
                    yield m.start(), m.end()
    elif rule == "card":
        for rx in (CARD_SEP, CARD_PLAIN):
            for m in rx.finditer(text):
                if _valid_card(text, m.start(), m.end()):
                    yield m.start(), m.end()
    elif rule == "phone":
        for rx in (PHONE_MOBILE, PHONE_LAND):
            for m in rx.finditer(text):
                if _is_boundary(text, m.start(), m.end()):
                    yield m.start(), m.end()
    elif rule == "acct":
        for m in ACCT.finditer(text):
            digits = _digits(m.group(0))
            if 10 <= len(digits) <= 16 and _is_boundary(text, m.start(), m.end()):
                yield m.start(), m.end()
    elif rule == "email":
        for m in EMAIL.finditer(text):
            yield m.start(), m.end()


def scan_pii(text: str) -> list[dict]:
    """텍스트에서 민감정보를 찾는다. 겹치면 앞선 규칙(주민번호→카드→전화→계좌→이메일)이 이긴다.

    반환: [{"type","label","start","end","masked","hard"}]
    """
    if not text:
        return []
    claimed: list[tuple[int, int]] = []
    found: list[dict] = []
    for rule in TYPE_LABELS:
        spans = sorted(set(_candidates(text, rule)), key=lambda s: (s[0], -(s[1] - s[0])))
        for start, end in spans:
            if any(start < c_end and c_start < end for c_start, c_end in claimed):
                continue
            raw = text[start:end]
            claimed.append((start, end))
            found.append({
                "type": rule,
                "label": TYPE_LABELS[rule],
                "start": start,
                "end": end,
                "masked": MASKERS[rule](raw),
                "hard": rule in HARD_TYPES,
            })
    found.sort(key=lambda f: f["start"])
    return found


def mask_text(text: str, findings: list[dict] | None = None) -> str:
    """찾은 구간을 가린 사본. 나머지 글자는 그대로 둔다."""
    if not text:
        return text
    items = findings if findings is not None else scan_pii(text)
    if not items:
        return text
    out, cursor = [], 0
    for f in sorted(items, key=lambda x: x["start"]):
        out.append(text[cursor:f["start"]])
        out.append(f["masked"])
        cursor = f["end"]
    out.append(text[cursor:])
    return "".join(out)


def summarize(findings: list[dict]) -> dict:
    """API·화면용 요약 — 원문 없이 유형별 건수와 가린 미리보기만."""
    by_type: dict[str, dict] = {}
    for f in findings:
        row = by_type.setdefault(f["type"], {
            "type": f["type"], "label": f["label"], "count": 0, "hard": f["hard"], "samples": []})
        row["count"] += 1
        if len(row["samples"]) < 3 and f["masked"] not in row["samples"]:
            row["samples"].append(f["masked"])
    hard = [f for f in findings if f["hard"]]
    return {
        "total": len(findings),
        "hard_total": len(hard),
        "by_type": list(by_type.values()),
        "blockers": [f"{f['label']}가 본문에 있습니다 — 마스킹 후 발송하세요" for f in _unique_types(hard)],
    }


def _unique_types(findings: list[dict]) -> list[dict]:
    seen, out = set(), []
    for f in findings:
        if f["type"] not in seen:
            seen.add(f["type"])
            out.append(f)
    return out


def scan_fields(rows: list[list[str]]) -> dict:
    """CSV 행 전체(명단·메모)를 훑어 유형별 건수만 센다. 값은 돌려주지 않는다."""
    counts: dict[str, int] = {}
    samples: dict[str, list[str]] = {}
    for row in rows:
        for cell in row:
            for f in scan_pii(str(cell or "")):
                counts[f["type"]] = counts.get(f["type"], 0) + 1
                bucket = samples.setdefault(f["type"], [])
                if len(bucket) < 3 and f["masked"] not in bucket:
                    bucket.append(f["masked"])
    return {
        "total": sum(counts.values()),
        "by_type": [{"type": t, "label": TYPE_LABELS[t], "count": n,
                     "hard": t in HARD_TYPES, "samples": samples.get(t, [])}
                    for t, n in counts.items()],
    }
