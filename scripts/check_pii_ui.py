#!/usr/bin/env python3
"""민감정보 가드 UI 실동작 확인 — 정적 데모 페이지를 브라우저로 열어 직접 눌러 본다.

    python3 scripts/check_pii_ui.py

검사
  1) 본문에 주민등록번호를 넣으면 차단 사유가 뜨고 발송 버튼이 막힌다
  2) '민감정보 가리기'를 누르면 본문이 가려지고 차단이 풀린다
  3) 명단 메모의 민감정보도 경고로 보인다
  4) 콘솔 오류 0 · 390px 가로 넘침 0
"""
from __future__ import annotations

import http.server
import socketserver
import sys
import threading
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PORT = 8341


def serve():
    handler = partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def main() -> int:
    from playwright.sync_api import sync_playwright

    httpd = serve()
    errors: list[str] = []
    ok = True
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 1000})
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(f"http://127.0.0.1:{PORT}/index.html", wait_until="networkidle")

            page.fill("#body", "안녕하세요 주민번호 900101-1234567 확인 부탁드립니다. 카드 4242-4242-4242-4242")
            page.wait_for_timeout(300)
            state = page.inner_text("#piiState")
            rows = page.eval_on_selector_all("#piiList li", "els => els.map(e => e.textContent.trim())")
            blockers = page.eval_on_selector_all("#blockers li", "els => els.map(e => e.textContent.trim())")
            mask_disabled = page.get_attribute("#maskBtn", "disabled") is not None

            page.click("#maskBtn")
            page.wait_for_timeout(300)
            body_after = page.input_value("#body")
            state_after = page.inner_text("#piiState")
            blockers_after = page.eval_on_selector_all("#blockers li", "els => els.map(e => e.textContent.trim())")
            # 발송까지: 기본 명단에는 일부러 잘못된 번호가 들어 있어 먼저 정상 명단으로 바꾼다
            page.fill("#recipients", "전화번호,이름\n01012345678,김철수\n01022223333,이영희")
            page.wait_for_timeout(300)
            page.click("#sendBtn")
            page.wait_for_timeout(400)
            send_note = page.inner_text("#sendNote")
            rows_sent = page.eval_on_selector_all("#resultBody tr", "els => els.length")

            # 명단 메모 민감정보
            page.fill("#recipients", "전화번호,이름,메모\n01012345678,김철수,주민 900101-1234567\n01022223333,이영희,계좌 110-552-778811")
            page.wait_for_timeout(300)
            csv_rows = page.eval_on_selector_all("#piiList li", "els => els.map(e => e.textContent.trim())")

            page.set_viewport_size({"width": 390, "height": 844})
            page.wait_for_timeout(400)
            overflow = page.evaluate("() => document.documentElement.scrollWidth - window.innerWidth")
            browser.close()
    finally:
        httpd.shutdown()

    def check(name, cond, detail=""):
        nonlocal ok
        print(f"[{'PASS' if cond else 'FAIL'}] {name}{(' — ' + detail) if detail else ''}")
        if not cond:
            ok = False

    check("차단 상태 표시", "차단" in state, state)
    check("민감정보 행 표시", any("주민등록번호" in r for r in rows) and any("카드번호" in r for r in rows), str(rows[:3]))
    check("차단 사유가 목록에 뜸", any("마스킹" in b for b in blockers), str(blockers[:2]))
    check("가리기 버튼 활성", not mask_disabled)
    check("가리기 후 본문", "900101-1******" in body_after and "4242-****-****-4242" in body_after, body_after[:60])
    check("가리기 후 차단 해제", "이상 없음" in state_after or "경고" in state_after, state_after)
    check("가린 뒤 발송 성공", "모의" in send_note or rows_sent > 1, f"{send_note} / rows={rows_sent}")
    check("명단 메모 경고", any("명단" in r for r in csv_rows), str(csv_rows[:3]))
    check("콘솔 오류 0", not errors, "; ".join(errors[:2]))
    check("390px 넘침 0", abs(overflow) < 1, f"{overflow}px")
    print("RESULT", "OK" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
