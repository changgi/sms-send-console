#!/usr/bin/env python3
"""OG 공유 카드(1200×630) — 문자 발신 콘솔."""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
W, H = 1200, 630
PAPER = (245, 243, 238)
INK = (20, 24, 29)
SOFT = (75, 85, 96)
NAVY = (27, 58, 87)
SIGNAL = (179, 74, 30)
OK = (29, 107, 67)
RULE = (216, 210, 198)

FONTS = [Path("/workspace/.fonts/NotoSansKR-700.ttf"),
         ROOT / ".fonts/NotoSansKR-700.ttf",
         Path("/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf")]


def font(size: int) -> ImageFont.FreeTypeFont:
    for p in FONTS:
        if p.exists():
            return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "og.png"))
    args = ap.parse_args(argv)

    img = Image.new("RGB", (W, H), PAPER)
    d = ImageDraw.Draw(img)
    for x in range(0, W, 36):
        d.line([(x, 0), (x, H)], fill=(238, 236, 230))
    for y in range(0, H, 36):
        d.line([(0, y), (W, y)], fill=(238, 236, 230))
    d.rectangle([0, 0, 14, H], fill=NAVY)

    d.text((64, 66), "SEND CONSOLE · CHECK BEFORE SEND", font=font(22), fill=SIGNAL)
    d.text((64, 104), "보내기 전에 확인하는", font=font(54), fill=INK)
    d.text((64, 168), "문자 콘솔", font=font(54), fill=INK)
    d.text((66, 244), "명단·본문·변수·발신번호를 먼저 검사하고, 기본은 모의 발송", font=font(24), fill=SOFT)

    # 미니 채팅 미리보기
    x0, y0 = 660, 120
    d.rounded_rectangle([x0, y0, x0 + 470, y0 + 330], radius=18, fill=(237, 234, 226), outline=RULE, width=2)
    d.rounded_rectangle([x0 + 24, y0 + 30, x0 + 446, y0 + 150], radius=14, fill=(255, 255, 255), outline=RULE, width=2)
    d.text((x0 + 44, y0 + 50), "김철수님, 기록관리과 교육 안내입니다.", font=font(20), fill=INK)
    d.text((x0 + 44, y0 + 84), "· 12월 15일 14:00 · 3층", font=font(20), fill=SOFT)
    d.text((x0 + 44, y0 + 118), "SMS · 31바이트", font=font(15), fill=(107, 118, 131))
    d.rounded_rectangle([x0 + 24, y0 + 172, x0 + 446, y0 + 252], radius=12, fill=(232, 245, 234), outline=(180, 214, 186), width=2)
    d.text((x0 + 44, y0 + 190), "발송 전 검사 통과 — 2명에게 SMS 1건씩", font=font(18), fill=OK)
    d.text((x0 + 44, y0 + 220), "중복 1 · 오류 1 은 발송에서 제외", font=font(16), fill=SOFT)
    d.rounded_rectangle([x0 + 24, y0 + 272, x0 + 240, y0 + 318], radius=8, fill=NAVY)
    d.text((x0 + 44, y0 + 284), "검사하고 발송", font=font(18), fill=(255, 255, 255))

    d.line([(64, 520), (W - 64, 520)], fill=RULE, width=2)
    d.text((64, 540), "GitHub · sms-send-console", font=font(20), fill=SOFT)
    d.text((W - 340, 540), "송창기 · 기록관리 × AI", font=font(20), fill=SOFT)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    print(f"[og] {out} ({out.stat().st_size:,} bytes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
