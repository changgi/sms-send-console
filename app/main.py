"""FastAPI 서버 — 미리보기·검사·발송·이력.

설계 원칙
  1. 화면이 보낸 요청을 **서버가 다시 검사**한다(화면 검사를 신뢰하지 않는다).
  2. 기본값은 mock. 실제 발송은 SMS_PROVIDER 를 지정해야만 일어난다.
  3. 발송 결과는 건별로 남기고, 실패 이유를 숨기지 않는다.
  4. 이력은 기본 인메모리(재시작 시 사라짐). 영구 보관은 Storage 구현을 바꾼다.
"""
from __future__ import annotations

import csv
import datetime as dt
import io
from collections import deque
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .core import (check_body, check_sender, cost_estimate, mask_number,
                   normalize_kr, parse_recipients, render_template,
                   template_variables)
from .pii import scan_fields, scan_pii
from .providers import RateLimiter, Settings, get_provider

BASE = Path(__file__).resolve().parent.parent
settings = Settings.from_env()
provider = get_provider(settings)
limiter = RateLimiter(settings.per_ip_per_hour, settings.daily_cap)
history: deque = deque(maxlen=1000)

app = FastAPI(title="문자 발신 콘솔", version="1.0.0",
              description="발신 전 검사·미리보기·mock 발송을 제공하는 로컬 도구")


class PreviewRequest(BaseModel):
    text: str = ""
    recipients_csv: str = ""
    sender: str = ""
    has_image: bool = False


class SendRequest(PreviewRequest):
    dry_run: bool = True
    limit: int = Field(default=200, ge=1, le=5000)


def _auth(token: str | None):
    if settings.app_token and token != settings.app_token:
        raise HTTPException(401, "앱 토큰이 맞지 않습니다(X-App-Token).")


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    return (fwd.split(",")[0].strip() if fwd else
            (request.client.host if request.client else "unknown"))


def _build(req: PreviewRequest) -> dict:
    """공통 검사 — 미리보기와 발송이 같은 판정을 쓰도록 한 곳에 둔다."""
    body = check_body(req.text, req.has_image)
    parsed = parse_recipients(req.recipients_csv, req.text)
    sender_ok, sender_reason = check_sender(req.sender or settings.sender,
                                            settings.allowed_senders or [])
    blockers = list(body.problems)
    csv_pii = scan_fields(list(csv.reader(io.StringIO(req.recipients_csv or ""))))
    hard_csv = [t["label"] for t in csv_pii["by_type"] if t["hard"]]
    if hard_csv:
        blockers.append(f"명단에 {'·'.join(hard_csv)}가 있습니다 — 변수로 본문에 들어가면 발송이 막힙니다")
    if not sender_ok:
        blockers.append(sender_reason)
    if not parsed.valid_recipients:
        blockers.append("유효한 수신자가 없습니다")
    if len(parsed.valid_recipients) > settings.max_recipients:
        blockers.append(f"1회 최대 {settings.max_recipients}명을 넘습니다")
    if req.text.strip() and template_variables(req.text):
        for r in parsed.valid_recipients:
            try:
                render_template(req.text, r.values)
            except KeyError as exc:
                blockers.append(f"{mask_number(r.number)} 의 값이 없습니다: {exc}")
                break
    return {
        "sender": mask_number(req.sender or settings.sender),
        "sender_ok": sender_ok,
        "shape": body.shape.as_dict(),
        "body_ok": body.ok,
        "problems": body.problems,
        "pii": body.pii,
        "pii_csv": csv_pii,
        "blockers": blockers,
        "recipients": {
            "valid": len(parsed.valid_recipients),
            "invalid": parsed.invalid,
            "duplicates": parsed.duplicates,
            "variables": parsed.variables,
            "sample": [{"to": mask_number(r.number), "values": r.values}
                       for r in parsed.recipients[:5]],
            "invalid_sample": [{"to": mask_number(r.number), "reason": r.reason}
                               for r in parsed.recipients if not r.valid][:5],
        },
        "cost": cost_estimate(len(parsed.valid_recipients), body.shape.kind),
        "provider": provider.name,
        "dry_run_default": provider.name == "mock",
    }


@app.get("/api/health")
def health():
    return {"ok": True, "provider": provider.name,
            "senders_configured": len(settings.allowed_senders or []),
            "time": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")}


@app.get("/api/status.json")
def status_json():
    """정적 배포판(api/status.json)과 같은 주소. 화면이 404 없이 모드를 판별한다."""
    return {
        "provider": provider.name,
        "mode": "server",
        "allowed_senders": [mask_number(s) for s in (settings.allowed_senders or [])],
        "max_recipients": settings.max_recipients,
    }


@app.get("/api/config")
def config():
    return {
        "provider": provider.name,
        "sender": mask_number(settings.sender),
        "allowed_senders": [mask_number(s) for s in (settings.allowed_senders or [])],
        "max_recipients": settings.max_recipients,
        "per_ip_per_hour": settings.per_ip_per_hour,
        "daily_cap": settings.daily_cap,
        "requires_token": bool(settings.app_token),
        "dry_run_default": provider.name == "mock",
    }


@app.post("/api/preview")
def preview(req: PreviewRequest):
    return _build(req)


@app.post("/api/send")
async def send(req: SendRequest, request: Request,
               x_app_token: str | None = Header(default=None)):
    _auth(x_app_token)
    report = _build(req)
    if report["blockers"]:
        raise HTTPException(status_code=422, detail=report["blockers"])

    parsed = parse_recipients(req.recipients_csv, req.text)
    targets = parsed.valid_recipients[: req.limit]
    if len(targets) > settings.max_recipients:
        raise HTTPException(400, f"한 번에 {settings.max_recipients}명까지만 보낼 수 있습니다")

    ip = _client_ip(request)
    ok, reason = limiter.check(ip, len(targets))
    if not ok:
        raise HTTPException(429, reason)

    if settings.allowed_to:
        allowed = {normalize_kr(a) for a in settings.allowed_to}
        blocked = [r for r in targets if normalize_kr(r.number) not in allowed]
        if blocked:
            raise HTTPException(403, f"테스트 화이트리스트에 없는 번호 {len(blocked)}건")

    messages, prepared = [], []
    for r in targets:
        try:
            text = render_template(req.text, r.values)
        except KeyError as exc:
            raise HTTPException(422, f"{mask_number(r.number)} 의 변수 값이 없습니다: {exc}")
        hard = [f for f in scan_pii(text) if f["hard"]]
        if hard:
            raise HTTPException(422, f"{mask_number(r.number)} 에게 보낼 본문에 {hard[0]['label']}가 있습니다")
        messages.append({"to": normalize_kr(r.number), "text": text})
        prepared.append(r)

    dry_run = bool(req.dry_run) or provider.name == "mock"
    if dry_run:
        results = [{"ok": True, "message_id": f"dry-{i:04d}", "error": None}
                   for i in range(len(messages))]
    else:
        results = await provider.send_many(messages)

    now = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).isoformat(timespec="seconds")
    out = []
    for r, res in zip(prepared, results):
        row = {"sent_at": now, "to": mask_number(r.number), "ok": res["ok"],
               "message_id": res["message_id"], "error": res["error"],
               "dry_run": dry_run, "provider": provider.name}
        history.appendleft(row)
        out.append(row)
    limiter.record(ip, len(messages))
    return {"dry_run": dry_run, "total": len(out),
            "sent": sum(1 for r in out if r["ok"]), "results": out}


@app.get("/api/history")
def get_history(limit: int = 50, x_app_token: str | None = Header(default=None)):
    _auth(x_app_token)
    return list(history)[: max(1, min(limit, 500))]


# 화면: 저장소 루트의 index.html (정적 데모로도 같은 파일을 쓴다)
@app.get("/")
def index():
    return FileResponse(BASE / "index.html")


if (BASE / "assets").is_dir():
    app.mount("/assets", StaticFiles(directory=BASE / "assets"), name="assets")
