#!/usr/bin/env python3
"""화면 규칙(assets/core.js)과 서버 규칙(app/core.py)이 같은 답을 내는지 검사한다.

왜 필요한가
  화면은 API 없이도 미리보기를 보여 줘야 해서 규칙을 한 번 더 구현한다(거울).
  거울이 흐려지면 "화면은 통과, 서버는 거부"가 생긴다. 그래서 같은 입력을
  양쪽에 넣고 결과를 비교한다.

사용
  python scripts/parity_check.py            # 20개 표본 비교
  python scripts/parity_check.py --json reports/parity.json

Node 가 필요하다(assets/core.js 를 실행).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.core import (byte_length, classify_message, is_valid_number,  # noqa: E402
                      mask_number, normalize_kr, parse_recipients,
                      template_variables)
from app.pii import mask_text, scan_pii, summarize  # noqa: E402

CASES = {
    "numbers": ["010-1234-5678", "+82 10 1234 5678", "02-123-4567",
                "12345", "", "01012345678"],
    "texts": ["", "짧은 안내", "가" * 45, "가" * 46, "가" * 1200,
              "이벤트 안내입니다"],
    "templates": ["{이름}님 안녕하세요", "변수 없음", "{이름}{소속}{이름}"],
    "csv": [
        "전화번호,이름\n010-1234-5678,김철수\n01012345678,중복\n12345,오류",
        "01012345678,김철수\n01022223333,이영희",
        "",
    ],
    "pii": [
        "안녕하세요 {이름}님, 12월 15일 교육 안내입니다.",
        "주민번호 900101-1234567 확인 부탁드립니다",
        "9001011234567",
        "카드 4242-4242-4242-4242 로 결제했습니다",
        "계좌 110-552-778811 로 입금해 주세요",
        "문의 010-1234-5678",
        "메일 honggildong@naver.com 으로 회신",
        "1234-5678-9012-3456",
        "가짜 2026-13-45-1234567",
    ],
}

NODE_SNIPPET = NODE_SNIPPET = r"""
const C = require(process.argv[1]);
const input = JSON.parse(process.argv[2]);
const out = {numbers: {}, texts: {}, templates: {}, csv: {}, pii: {}};
for (const n of input.numbers) {
  out.numbers[n] = {norm: C.normalize(n), valid: C.isValid(n), mask: C.mask(n)};
}
for (const t of input.texts) {
  const s = C.classify(t, false);
  out.texts[Buffer.byteLength(t) ? t : ""] = {kind: s.kind, bytes: s.bytes, chars: s.chars, parts: s.parts};
}
for (const t of input.templates) out.templates[t] = C.variables(t);
for (const c of input.csv) {
  const r = C.parseRecipients(c, input.template);
  out.csv[c] = {valid: r.list.filter(x => x.valid).length, invalid: r.invalid,
                duplicates: r.duplicates, variables: r.variables};
}
for (const t of input.pii) {
  const f = C.scanPii(t);
  const s = C.piiSummary(f);
  out.pii[t] = {
    findings: f.map(x => [x.type, x.start, x.end, x.masked, x.hard]),
    masked: C.maskPii(t),
    summary: {total: s.total, hard_total: s.hardTotal,
              by_type: s.byType.map(x => [x.type, x.count, x.hard, x.samples]),
              blockers: s.blockers}
  };
}
process.stdout.write(JSON.stringify(out));
"""


def node_results() -> dict:
    payload = dict(CASES, template="{이름}님({소속}) 안내")
    proc = subprocess.run(
        ["node", "-e", NODE_SNIPPET,
         str(ROOT / "assets/core.js"), json.dumps(payload)],
        capture_output=True, text=True)
    if proc.returncode != 0:
        raise SystemExit(f"node 실행 실패: {proc.stderr[:400]}")
    return json.loads(proc.stdout)


def python_results() -> dict:
    out = {"numbers": {}, "texts": {}, "templates": {}, "csv": {}, "pii": {}}
    for n in CASES["numbers"]:
        out["numbers"][n] = {"norm": normalize_kr(n), "valid": is_valid_number(n),
                             "mask": mask_number(n)}
    for t in CASES["texts"]:
        s = classify_message(t)
        out["texts"][t if byte_length(t) else ""] = {
            "kind": s.kind, "bytes": s.bytes, "chars": s.chars, "parts": s.parts}
    for t in CASES["templates"]:
        out["templates"][t] = template_variables(t)
    for c in CASES["csv"]:
        r = parse_recipients(c, "{이름}님({소속}) 안내")
        out["csv"][c] = {"valid": len(r.valid_recipients), "invalid": r.invalid,
                         "duplicates": r.duplicates, "variables": r.variables}
    for t in CASES["pii"]:
        findings = scan_pii(t)
        s = summarize(findings)
        out["pii"][t] = {
            "findings": [[f["type"], f["start"], f["end"], f["masked"], f["hard"]] for f in findings],
            "masked": mask_text(t, findings),
            "summary": {"total": s["total"], "hard_total": s["hard_total"],
                        "by_type": [[b["type"], b["count"], b["hard"], b["samples"]] for b in s["by_type"]],
                        "blockers": s["blockers"]},
        }
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="서버·화면 규칙 대조")
    ap.add_argument("--json", default="")
    args = ap.parse_args(argv)

    py, js = python_results(), node_results()
    diffs = []
    for group in ("numbers", "texts", "templates", "csv", "pii"):
        for key, value in py[group].items():
            other = js[group].get(key)
            if other != value:
                diffs.append({"group": group, "input": key,
                              "python": value, "javascript": other})
    print(f"[parity] 표본 {sum(len(v) for v in py.values())}건 · 불일치 {len(diffs)}건")
    for d in diffs[:8]:
        print(f"  - {d['group']} {d['input'][:40]!r}: py={d['python']} js={d['javascript']}")
    report = {"ok": not diffs, "compared": sum(len(v) for v in py.values()),
              "diffs": diffs}
    if args.json:
        out = ROOT / args.json
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"  report: {out.relative_to(ROOT)}")
    return 0 if not diffs else 1


if __name__ == "__main__":
    raise SystemExit(main())
