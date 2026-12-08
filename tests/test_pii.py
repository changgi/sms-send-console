#!/usr/bin/env python3
"""민감정보(PII) 가드 회귀 테스트 — 발송 전에 막아야 하는 것만 막는지."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app.core import check_body  # noqa: E402
from app.pii import (mask_text, scan_fields, scan_pii,  # noqa: E402
                     summarize)


class ScanTest(unittest.TestCase):
    def types(self, text):
        return [f["type"] for f in scan_pii(text)]

    def test_rrn_with_and_without_hyphen(self):
        for text in ("주민번호 900101-1234567", "9001011234567"):
            found = scan_pii(text)
            self.assertEqual([f["type"] for f in found], ["rrn"], text)
            self.assertEqual(found[0]["masked"], "900101-1******")
            self.assertTrue(found[0]["hard"])

    def test_invalid_rrn_is_ignored(self):
        self.assertEqual(scan_pii("2026-13-45-1234567"), [])
        self.assertEqual(scan_pii("900101-9234567"), [])  # 성별 자리 9

    def test_card_requires_luhn(self):
        good = scan_pii("카드 4242-4242-4242-4242")
        self.assertEqual([f["type"] for f in good], ["card"])
        self.assertEqual(good[0]["masked"], "4242-****-****-4242")
        self.assertTrue(good[0]["hard"])
        # Luhn 불통과 16자리는 카드가 아니라 계좌 후보(경고)로만 남는다
        weak = scan_pii("1234-5678-9012-3456")
        self.assertEqual([f["type"] for f in weak], ["acct"])
        self.assertFalse(weak[0]["hard"])

    def test_account_keeps_first_three(self):
        found = scan_pii("계좌 110-552-778811 로 입금")
        self.assertEqual(found[0]["type"], "acct")
        self.assertEqual(found[0]["masked"], "110-***-******")

    def test_phone_and_email_are_warnings(self):
        found = scan_pii("문의 010-1234-5678 · honggildong@naver.com")
        self.assertEqual([f["type"] for f in found], ["phone", "email"])
        self.assertFalse(any(f["hard"] for f in found))
        self.assertEqual(found[0]["masked"], "010-****-5678")
        self.assertEqual(found[1]["masked"], "ho***@naver.com")

    def test_plain_message_has_no_findings(self):
        self.assertEqual(scan_pii("{이름}님, 12월 15일 14:00 교육 안내입니다."), [])

    def test_mask_text_keeps_everything_else(self):
        text = "주민번호 900101-1234567 확인"
        self.assertEqual(mask_text(text), "주민번호 900101-1****** 확인")

    def test_summary_blockers_only_for_hard(self):
        summary = summarize(scan_pii("문의 010-1234-5678 메일 a@b.co"))
        self.assertEqual(summary["hard_total"], 0)
        self.assertEqual(summary["blockers"], [])
        self.assertEqual(summary["total"], 2)
        hard = summarize(scan_pii("카드 4242-4242-4242-4242 / 계좌 110-552-778811"))
        self.assertEqual(hard["hard_total"], 1)
        self.assertEqual(len(hard["blockers"]), 1)
        self.assertIn("카드번호", hard["blockers"][0])

    def test_scan_fields_counts_without_values(self):
        summary = scan_fields([
            ["전화번호", "이름", "메모"],
            ["010-1234-5678", "김철수", "주민 900101-1234567"],
            ["010-2222-3333", "이영희", "계좌 110-552-778811"],
        ])
        counts = {row["type"]: row["count"] for row in summary["by_type"]}
        self.assertEqual(counts["rrn"], 1)
        self.assertEqual(counts["acct"], 1)
        self.assertEqual(counts["phone"], 2)  # 수신번호 2건도 값이므로 센다
        # 값 원문은 응답에 싣지 않는다
        self.assertNotIn("900101-1234567", str(summary))


class BodyCheckTest(unittest.TestCase):
    def test_hard_pii_blocks_body(self):
        check = check_body("주민번호 900101-1234567 입니다")
        self.assertFalse(check.ok)
        self.assertTrue(any("주민등록번호" in p for p in check.problems))
        self.assertEqual(check.pii["hard_total"], 1)

    def test_warning_only_does_not_block(self):
        check = check_body("문의 010-1234-5678")
        self.assertTrue(check.ok)
        self.assertEqual(check.pii["total"], 1)
        self.assertEqual(check.pii["hard_total"], 0)

    def test_masked_text_passes(self):
        check = check_body("주민번호 900101-1****** 입니다")
        self.assertTrue(check.ok)


if __name__ == "__main__":
    unittest.main()
