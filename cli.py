#!/usr/bin/env python3
"""명령줄 발신 도구 — 서버 없이 같은 검사를 돌린다.

  python cli.py preview --text "{이름}님 안내" --csv 명단.csv
  python cli.py send --text "{이름}님 안내" --csv 명단.csv          # 모의 발송
  python cli.py send ... --provider solapi --live                  # 실발송(키 필요)

기본은 **모의 발송**이다. `--live` 와 발송사 키가 모두 있어야 실제로 나간다.
"""
from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))

from app.core import (check_body, check_sender, cost_estimate, mask_number,  # noqa: E402
                      parse_recipients, render_template)
from app.providers import Settings, get_provider  # noqa: E402


def _read_csv(path: str | None, inline: str | None) -> str:
    if path:
        return Path(path).read_text(encoding="utf-8")
    return inline or ""


def preview(args) -> int:
    text = args.text
    csv_text = _read_csv(args.csv, args.recipients)
    body = check_body(text)
    parsed = parse_recipients(csv_text, text)
    sender_ok, reason = check_sender(args.sender or os.environ.get("SMS_FROM", ""),
                                     [s for s in (args.allowed_senders or []) if s])
    print(f"본문  {body.shape.kind} {body.shape.bytes}바이트 · {body.shape.chars}자"
          f" · 예상 {cost_estimate(len(parsed.valid_recipients), body.shape.kind):,}원")
    print(f"수신  유효 {len(parsed.valid_recipients)}명 · 중복 {parsed.duplicates}"
          f" · 오류 {parsed.invalid}")
    print(f"발신  {mask_number(args.sender or os.environ.get('SMS_FROM', ''))}"
          f" {'OK' if sender_ok else '미등록: ' + reason}")
    if body.problems:
        print("문제  " + " / ".join(body.problems))
    if parsed.invalid:
        for r in [x for x in parsed.recipients if not x.valid][:5]:
            print(f"      {mask_number(r.number)} — {r.reason}")
    if args.show:
        for r in parsed.valid_recipients[:10]:
            print(f"  → {mask_number(r.number)}  {render_template(text, r.values)}")
    ok = body.ok and sender_ok and bool(parsed.valid_recipients)
    print("판정  " + ("발송 가능" if ok else "차단 — 위 사유를 해결하세요"))
    return 0 if ok else 1


async def send(args) -> int:
    text = args.text
    csv_text = _read_csv(args.csv, args.recipients)
    parsed = parse_recipients(csv_text, text)
    body = check_body(text)
    sender = args.sender or os.environ.get("SMS_FROM", "")
    sender_ok, reason = check_sender(sender, [s for s in (args.allowed_senders or []) if s])
    if body.problems or not sender_ok or not parsed.valid_recipients:
        print("차단: " + " / ".join(body.problems + ([reason] if not sender_ok else [])
                                     + ([] if parsed.valid_recipients else ["유효한 수신자 없음"])))
        return 1

    live = bool(args.live)
    if live:
        os.environ["SMS_PROVIDER"] = args.provider
        if args.provider == "mock":
            print("--live 를 줬지만 provider 가 mock 입니다. 실제로 보내지 않습니다.")
            live = False
    settings = Settings.from_env()
    settings.provider = args.provider
    settings.sender = sender
    provider = get_provider(settings)

    messages = []
    for r in parsed.valid_recipients[: args.limit]:
        messages.append({"to": r.number, "text": render_template(text, r.values)})

    if not live:
        for i, m in enumerate(messages, 1):
            print(f"  [모의] {mask_number(m['to'])}  dry-{i:04d}")
        print(f"모의 발송 {len(messages)}건 — 실제로 나가지 않았습니다.")
        return 0

    results = await provider.send_many(messages)
    sent = sum(1 for r in results if r["ok"])
    for m, r in zip(messages, results):
        state = "성공" if r["ok"] else "실패"
        print(f"  [{state}] {mask_number(m['to'])}  {r['message_id'] or ''} {r['error'] or ''}")
    print(f"발송 {sent}/{len(messages)}건")
    return 0 if sent == len(messages) else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description="문자 발신 콘솔 CLI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    for name, fn in (("preview", preview), ("send", send)):
        p = sub.add_parser(name)
        p.add_argument("--text", required=True, help="본문 {변수} 포함")
        p.add_argument("--csv", help="명단 CSV 파일")
        p.add_argument("--recipients", help="명단 문자열(줄바꿈)")
        p.add_argument("--sender", default="", help="발신번호")
        p.add_argument("--allowed-senders", nargs="*", default=[],
                       help="등록된 발신번호 목록(없으면 검사 생략)")
        p.add_argument("--limit", type=int, default=200)
        p.add_argument("--show", action="store_true", help="미리보기 본문 출력")
        p.add_argument("--live", action="store_true", help="실발송(키 필요)")
        p.add_argument("--provider", default=os.environ.get("SMS_PROVIDER", "mock"))
        p.set_defaults(func=fn)

    args = ap.parse_args(argv)
    if args.cmd == "preview":
        return preview(args)
    return asyncio.run(send(args))


if __name__ == "__main__":
    raise SystemExit(main())
