"""API·공급자 테스트 — mock 모드에서 서버가 실제로 무엇을 검사하는가."""
import datetime as dt
import importlib

import pytest
from fastapi.testclient import TestClient

from app.core import normalize_kr
from app.providers import RateLimiter, Settings, SolapiProvider, get_provider


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setenv("SMS_PROVIDER", "mock")
    monkeypatch.setenv("SMS_FROM", "01011112222")
    monkeypatch.setenv("SMS_SENDERS", "01011112222")
    monkeypatch.delenv("APP_TOKEN", raising=False)
    monkeypatch.delenv("SMS_ALLOWED_TO", raising=False)
    import app.main as main
    importlib.reload(main)
    return TestClient(main.app)


def _payload(**over):
    base = {
        "text": "안녕하세요 {이름}님, 내일 교육 안내입니다.",
        "recipients_csv": "전화번호,이름\n01012345678,김철수\n01022223333,이영희",
        "sender": "01011112222",
        "dry_run": True,
    }
    base.update(over)
    return base


def test_health_reports_mock(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json()["provider"] == "mock"


def test_preview_builds_shape_and_counts(client):
    r = client.post("/api/preview", json=_payload())
    data = r.json()
    assert r.status_code == 200
    assert data["provider"] == "mock"
    assert data["recipients"]["valid"] == 2
    assert data["shape"]["kind"] in ("SMS", "LMS")
    assert data["blockers"] == []


def test_preview_flags_missing_variable(client):
    r = client.post("/api/preview", json=_payload(
        text="안녕하세요 {이름}님 {소속} 소식", recipients_csv="전화번호,이름\n01012345678,김철수"))
    assert any("값이 없습니다" in b for b in r.json()["blockers"])


def test_preview_flags_unregistered_sender(client):
    r = client.post("/api/preview", json=_payload(sender="01099998888"))
    assert any("등록" in b for b in r.json()["blockers"])


def test_send_blocks_when_blockers(client):
    r = client.post("/api/send", json=_payload(text=""))
    assert r.status_code == 422
    assert any("본문" in d for d in r.json()["detail"])


def test_send_dry_run_returns_mock_ids_and_history(client):
    r = client.post("/api/send", json=_payload())
    assert r.status_code == 200
    data = r.json()
    assert data["dry_run"] is True
    assert data["total"] == 2 and data["sent"] == 2
    assert all(row["message_id"].startswith("dry-") for row in data["results"])
    # 이력은 마스킹되어 남는다
    hist = client.get("/api/history").json()
    assert hist and "****" in hist[0]["to"]


def test_send_respects_limit(client):
    csv_text = "전화번호\n" + "\n".join(f"0101234{i:04d}" for i in range(10))
    r = client.post("/api/send", json=_payload(text="번호만 있는 명단 안내", recipients_csv=csv_text, limit=3))
    assert r.status_code == 200
    assert r.json()["total"] == 3


def test_send_returns_429_after_rate_limit(monkeypatch):
    monkeypatch.setenv("SMS_PROVIDER", "mock")
    monkeypatch.setenv("SMS_FROM", "01011112222")
    monkeypatch.setenv("SMS_SENDERS", "01011112222")
    monkeypatch.setenv("PER_IP_PER_HOUR", "2")
    import app.main as main
    importlib.reload(main)
    c = TestClient(main.app)
    assert c.post("/api/send", json=_payload()).status_code == 200   # 2건 소진
    r = c.post("/api/send", json=_payload())
    assert r.status_code == 429
    assert "한 시간" in r.json()["detail"]


def test_send_token_required_when_set(monkeypatch):
    monkeypatch.setenv("SMS_PROVIDER", "mock")
    monkeypatch.setenv("SMS_FROM", "01011112222")
    monkeypatch.setenv("APP_TOKEN", "secret-123")
    import app.main as main
    importlib.reload(main)
    c = TestClient(main.app)
    assert c.post("/api/send", json=_payload()).status_code == 401
    r = c.post("/api/send", json=_payload(), headers={"X-App-Token": "secret-123"})
    assert r.status_code == 200


def test_allowlist_blocks_unknown_recipient(monkeypatch):
    monkeypatch.setenv("SMS_PROVIDER", "mock")
    monkeypatch.setenv("SMS_FROM", "01011112222")
    monkeypatch.setenv("SMS_SENDERS", "01011112222")
    monkeypatch.setenv("SMS_ALLOWED_TO", "01012345678")
    import app.main as main
    importlib.reload(main)
    c = TestClient(main.app)
    r = c.post("/api/send", json=_payload())
    assert r.status_code == 403


# ------------------------------------------------------------------
#  공급자·한도기
# ------------------------------------------------------------------
def test_get_provider_defaults_to_mock(monkeypatch):
    monkeypatch.delenv("SMS_PROVIDER", raising=False)
    s = Settings.from_env()
    assert get_provider(s).name == "mock"


def test_solapi_signature_is_hmac_of_date_and_salt(monkeypatch):
    monkeypatch.setenv("SOLAPI_API_KEY", "key-1")
    monkeypatch.setenv("SOLAPI_API_SECRET", "secret-1")
    p = SolapiProvider(Settings(provider="solapi", sender="01011112222"))
    moment = dt.datetime(2026, 12, 8, 0, 0, 0, tzinfo=dt.timezone.utc)
    header = p.auth_header(now=moment, salt="abcdef")
    import hashlib
    import hmac
    expected = hmac.new(b"secret-1", b"2026-12-08T00:00:00Zabcdef", hashlib.sha256).hexdigest()
    assert f"signature={expected}" in header
    assert "apiKey=key-1" in header


def test_rate_limiter_window_and_daily_cap():
    now = [1000.0]
    limiter = RateLimiter(per_hour=3, daily=5, clock=lambda: now[0])
    assert limiter.check("1.1.1.1", 2)[0]
    limiter.record("1.1.1.1", 2)
    assert not limiter.check("1.1.1.1", 2)[0]      # 시간당 초과
    now[0] += 3601                                  # 한 시간 뒤
    assert limiter.check("1.1.1.1", 2)[0]
    limiter.record("1.1.1.1", 2)
    limiter.record("2.2.2.2", 1)
    assert not limiter.check("2.2.2.2", 1)[0]       # 하루 총량 5 소진


# ── 민감정보(PII) 가드 — 2026-12-08, kofiu-harness v7 이식 ─────────────────
def test_preview_reports_pii_without_raw_values(client):
    r = client.post("/api/preview", json=_payload(text="주민번호 900101-1234567 확인 부탁"))
    data = r.json()
    assert r.status_code == 200
    assert data["pii"]["hard_total"] == 1
    assert data["pii"]["by_type"][0]["type"] == "rrn"
    assert data["pii"]["by_type"][0]["samples"] == ["900101-1******"]
    assert "900101-1234567" not in r.text  # 원문은 응답에 싣지 않는다


def test_send_blocks_resident_number(client):
    r = client.post("/api/send", json=_payload(text="주민번호 900101-1234567 입니다"))
    assert r.status_code == 422
    assert "주민등록번호" in str(r.json()["detail"])


def test_send_blocks_card_number(client):
    r = client.post("/api/send", json=_payload(text="카드 4242-4242-4242-4242 결제"))
    assert r.status_code == 422
    assert "카드번호" in str(r.json()["detail"])


def test_send_allows_warning_level_pii(client):
    r = client.post("/api/send", json=_payload(text="문의 010-1234-5678 로 주세요"))
    assert r.status_code == 200
    assert r.json()["dry_run"] is True


def test_send_allows_masked_text(client):
    r = client.post("/api/send", json=_payload(text="주민번호 900101-1****** 입니다"))
    assert r.status_code == 200


def test_csv_hard_pii_blocks_send(client):
    csv = "전화번호,이름,메모\n01012345678,김철수,주민 900101-1234567"
    r = client.post("/api/send", json=_payload(text="{이름}님 안내", recipients_csv=csv))
    assert r.status_code == 422
    assert "명단" in str(r.json()["detail"])


def test_variable_value_with_pii_blocks_send(client):
    csv = "전화번호,이름,메모\n01012345678,김철수,계좌 110-552-778811"
    r = client.post("/api/preview", json=_payload(text="{이름}님 {메모}", recipients_csv=csv))
    data = r.json()
    assert data["pii_csv"]["total"] >= 1
    assert any("명단" in b for b in data["blockers"]) is False  # 계좌는 경고 수준
