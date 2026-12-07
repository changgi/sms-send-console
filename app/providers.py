"""발송사 어댑터.

세 공급자를 같은 모양(`send_many(list[{to,text}]) -> list[{ok,message_id,error}]`)으로
통일한다. 키가 없으면 mock 으로만 동작하며, mock 은 **실제로 보내지 않는다**.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import os
import secrets
import time
import uuid
from dataclasses import dataclass

import httpx

from .core import normalize_kr, to_e164_kr


@dataclass
class Settings:
    provider: str = "mock"
    sender: str = ""
    app_token: str = ""
    per_ip_per_hour: int = 200
    max_recipients: int = 200
    daily_cap: int = 2000
    allowed_senders: list[str] | None = None
    allowed_to: list[str] | None = None      # 테스트 화이트리스트(비우면 전체 허용)

    @classmethod
    def from_env(cls) -> "Settings":
        def env(key, default=""):
            return os.environ.get(key, default)

        def num(key, default):
            try:
                return int(os.environ.get(key, default))
            except ValueError:
                return int(default)

        return cls(
            provider=env("SMS_PROVIDER", "mock").lower(),
            sender=env("SMS_FROM", ""),
            app_token=env("APP_TOKEN", ""),
            per_ip_per_hour=num("PER_IP_PER_HOUR", 200),
            max_recipients=num("MAX_RECIPIENTS", 200),
            daily_cap=num("DAILY_CAP", 2000),
            allowed_senders=[s for s in env("SMS_SENDERS", "").split(",") if s.strip()],
            allowed_to=[s for s in env("SMS_ALLOWED_TO", "").split(",") if s.strip()],
        )


def _result(ok, message_id=None, error=None):
    return {"ok": bool(ok), "message_id": message_id, "error": error}


class MockProvider:
    """실제로 보내지 않는다. 화면·로그·CSV 흐름을 키 없이 검증할 때 쓴다."""

    name = "mock"

    async def send_many(self, messages: list[dict]) -> list[dict]:
        return [_result(True, f"mock-{uuid.uuid4().hex[:12]}") for _ in messages]


class TwilioProvider:
    name = "twilio"

    def __init__(self, settings: Settings):
        self.sid = os.environ["TWILIO_ACCOUNT_SID"]
        self.token = os.environ["TWILIO_AUTH_TOKEN"]
        self.sender = to_e164_kr(settings.sender)

    async def send_many(self, messages: list[dict]) -> list[dict]:
        url = f"https://api.twilio.com/2010-04-01/Accounts/{self.sid}/Messages.json"
        out = []
        async with httpx.AsyncClient(timeout=20) as client:
            for m in messages:
                r = await client.post(url, auth=(self.sid, self.token), data={
                    "To": to_e164_kr(m["to"]), "From": self.sender, "Body": m["text"]})
                body = r.json() if r.content else {}
                if r.status_code in (200, 201):
                    out.append(_result(True, body.get("sid")))
                else:
                    out.append(_result(False, None, body.get("message", r.text)[:200]))
        return out


class SolapiProvider:
    """솔라피(CoolSMS) — 국내 발송. HMAC-SHA256 서명 인증."""
    name = "solapi"

    def __init__(self, settings: Settings):
        self.key = os.environ["SOLAPI_API_KEY"]
        self.secret = os.environ["SOLAPI_API_SECRET"]
        self.sender = normalize_kr(settings.sender)

    def auth_header(self, now: dt.datetime | None = None, salt: str | None = None) -> str:
        """서명 헤더. now/salt 를 주입할 수 있게 해 테스트가 값을 고정한다."""
        moment = now or dt.datetime.now(dt.timezone.utc)
        date = moment.isoformat(timespec="seconds").replace("+00:00", "Z")
        nonce = salt or secrets.token_hex(16)
        signature = hmac.new(self.secret.encode(), (date + nonce).encode(),
                             hashlib.sha256).hexdigest()
        return f"HMAC-SHA256 apiKey={self.key}, date={date}, salt={nonce}, signature={signature}"

    async def send_many(self, messages: list[dict]) -> list[dict]:
        url = "https://api.solapi.com/messages/v4/send-many/detail"
        payload = {"messages": [
            {"to": normalize_kr(m["to"]), "from": self.sender, "text": m["text"]}
            for m in messages]}
        async with httpx.AsyncClient(timeout=20) as client:
            r = await client.post(url, headers={"Authorization": self.auth_header()},
                                  json=payload)
        if r.status_code not in (200, 201):
            return [_result(False, None, f"HTTP {r.status_code}: {r.text[:160]}") for _ in messages]
        body = r.json() or {}
        group = body.get("groupInfo") or {}
        gid = group.get("groupId") or body.get("groupId")
        return [_result(True, f"{gid}-{i}") for i in range(len(messages))]


def get_provider(settings: Settings):
    if settings.provider == "twilio":
        return TwilioProvider(settings)
    if settings.provider == "solapi":
        return SolapiProvider(settings)
    return MockProvider()


class RateLimiter:
    """IP별 시간당 건수 + 하루 총량. 서버 한 대 기준 근사치(멀티 인스턴스에서는 별도 저장소 필요)."""

    def __init__(self, per_hour: int, daily: int, clock=time.time):
        self.per_hour = per_hour
        self.daily = daily
        self.clock = clock
        self.hits: dict[str, list[float]] = {}
        self.day = ""
        self.count = 0

    def check(self, ip: str, n: int) -> tuple[bool, str]:
        now = self.clock()
        today = dt.date.fromtimestamp(now).isoformat()
        if self.day != today:
            self.day, self.count = today, 0
        window = [t for t in self.hits.get(ip, []) if now - t < 3600]
        self.hits[ip] = window
        if len(window) + n > self.per_hour:
            return False, f"한 시간에 {self.per_hour}건까지만 보낼 수 있습니다"
        if self.count + n > self.daily:
            return False, "오늘 발송 한도에 도달했습니다"
        return True, ""

    def record(self, ip: str, n: int):
        now = self.clock()
        self.hits.setdefault(ip, []).extend([now] * n)
        self.count += n
