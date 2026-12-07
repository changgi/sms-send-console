"""핵심 규칙 테스트 — 번호·바이트·변수·수신자·발신번호."""
import pytest

from app.core import (byte_length, check_body, check_sender, classify_message,
                      cost_estimate, is_mobile, is_valid_number, mask_number,
                      normalize_kr, parse_recipients, render_template,
                      template_variables, to_e164_kr)


# ------------------------------------------------------------------
#  번호
# ------------------------------------------------------------------
@pytest.mark.parametrize("raw,expected", [
    ("010-1234-5678", "01012345678"),
    ("010 1234 5678", "01012345678"),
    ("+82 10-1234-5678", "01012345678"),
    ("+821012345678", "01012345678"),
    ("0082 10 1234 5678", "01012345678"),
    ("", ""),
])
def test_normalize_kr(raw, expected):
    assert normalize_kr(raw) == expected


def test_to_e164():
    assert to_e164_kr("010-1234-5678") == "+821012345678"
    assert to_e164_kr("+821012345678") == "+821012345678"


@pytest.mark.parametrize("raw,valid,mobile", [
    ("01012345678", True, True),
    ("0111234567", True, True),
    ("0212345678", True, False),
    ("0311234567", True, False),
    ("12345", False, False),
    ("0101234567890123", False, False),
])
def test_number_validation(raw, valid, mobile):
    assert is_valid_number(raw) is valid
    assert is_mobile(raw) is mobile


def test_mask_number():
    assert mask_number("01012345678") == "010****5678"
    assert mask_number("123") == "***"


# ------------------------------------------------------------------
#  바이트·형식
# ------------------------------------------------------------------
def test_byte_length_counts_hangul_two_bytes():
    assert byte_length("abc") == 3
    assert byte_length("가나다") == 6
    assert byte_length("가a") == 3


def test_classify_sms_boundary():
    # 한글 45자 = 90바이트 → SMS 마지막 한 칸
    assert classify_message("가" * 45).kind == "SMS"
    shape = classify_message("가" * 46)
    assert shape.kind == "LMS"
    assert shape.bytes == 92


def test_classify_lms_and_long():
    shape = classify_message("가" * 1500)     # 3000바이트
    assert shape.kind == "LMS"
    assert shape.parts == 2                   # 2000바이트씩 나눠 두 건


def test_classify_mms_with_image():
    assert classify_message("짧은 글", has_image=True).kind == "MMS"


def test_cost_estimate():
    assert cost_estimate(10, "SMS") == 200
    assert cost_estimate(10, "LMS") == 500
    assert cost_estimate(0, "LMS") == 0


# ------------------------------------------------------------------
#  치환 변수
# ------------------------------------------------------------------
def test_template_variables_order_and_unique():
    assert template_variables("{이름}님 {날짜}에 뵙겠습니다 {이름}") == ["이름", "날짜"]
    assert template_variables("변수 없음") == []


def test_render_template_replaces():
    assert render_template("안녕하세요 {이름}님", {"이름": "김철수"}) == "안녕하세요 김철수님"


def test_render_template_missing_key_raises():
    """값이 없으면 빈칸으로 내보내지 않고 실패한다."""
    with pytest.raises(KeyError) as exc:
        render_template("안녕하세요 {이름}님", {})
    assert "이름" in str(exc.value)


# ------------------------------------------------------------------
#  수신자 파싱
# ------------------------------------------------------------------
def test_parse_with_header_and_variables():
    csv_text = "전화번호,이름,소속\n010-1234-5678,김철수,기록관리과\n010-2222-3333,이영희,교육센터"
    res = parse_recipients(csv_text, "{이름}님({소속}) 안내드립니다")
    assert res.variables == ["이름", "소속"]
    assert len(res.valid_recipients) == 2
    assert res.recipients[0].values == {"이름": "김철수", "소속": "기록관리과"}


def test_parse_without_header_uses_variable_order():
    res = parse_recipients("01012345678,김철수\n01022223333,이영희", "{이름}님 안녕하세요")
    assert len(res.valid_recipients) == 2
    assert res.recipients[1].values["이름"] == "이영희"


def test_parse_dedupes_and_reports():
    res = parse_recipients("전화번호\n010-1234-5678\n01012345678\n010-9999-8888", "안내")
    assert len(res.valid_recipients) == 2
    assert res.duplicates == 1


def test_parse_reports_invalid_numbers():
    res = parse_recipients("전화번호\n010-1234-5678\n12345", "안내")
    assert res.invalid == 1
    assert len(res.valid_recipients) == 1
    assert "형식" in res.recipients[1].reason


def test_parse_empty_input():
    res = parse_recipients("", "안내")
    assert res.recipients == []
    assert res.variables == []


# ------------------------------------------------------------------
#  발신번호·본문
# ------------------------------------------------------------------
def test_check_sender():
    assert check_sender("01011112222", [])[0] is True        # 목록 없음 = mock
    assert check_sender("01011112222", ["010-1111-2222"])[0] is True
    ok, reason = check_sender("01099990000", ["01011112222"])
    assert ok is False and "등록" in reason
    assert check_sender("", ["01011112222"])[0] is False


def test_check_body_flags_empty_and_length():
    assert check_body("").ok is False
    assert "한도" in " ".join(check_body("가" * 1200).problems)


def test_check_body_requires_optout_for_ads():
    body = check_body("가을 이벤트 안내입니다")
    assert not body.ok
    assert any("수신거부" in p for p in body.problems)
    assert check_body("가을 이벤트 안내입니다 (무료수신거부 080-000-0000)").ok
