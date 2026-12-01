import unittest

from run_live_research import plain_watch_summary


class PlainWatchSummaryTests(unittest.TestCase):
    def test_candidate_specific_reasons_and_hold(self):
        result = plain_watch_summary({
            "priority_reasons": [{"ko": "거래량 상위 3위"}],
            "research_priority_label": "HOLD_SEC_SUPPLY_RISK",
            "research_priority_ko": "SEC 희석 위험 보류",
            "risk_flags": ["WIDE_IEX_SPREAD"],
        })
        self.assertIn("거래량 상위 3위", result)
        self.assertIn("보류 이유: SEC 희석 위험 보류", result)
        self.assertIn("Spread(매수·매도 호가 차이)", result)
        self.assertIn("급등 전 신호로 검증된 것은 아닙니다", result)
        self.assertNotIn("거래량 상위 3위", plain_watch_summary({}))

    def test_supply_mechanisms_are_distinct_and_not_active_claims(self):
        for code, term in (("ATM", "시장가 신주 발행"), ("ELOC", "주식매입 약정"),
                           ("CB", "전환사채"), ("WARRANT", "신주인수권"),
                           ("SHELF", "일괄등록")):
            result = plain_watch_summary({"sec_supply_context": {
                "signals": [{"code": code}, {"code": code}]}})
            self.assertEqual(result.count(term), 1)
            self.assertIn("실제 발행의 증거가 아닙니다", result)
            self.assertIn("잔여 수량은 별도 검증 필요", result)

    def test_no_supply_terms_does_not_mean_safe(self):
        self.assertIn("희석 위험이 없다는 뜻은 아닙니다", plain_watch_summary({}))

    def test_missing_evidence_is_not_clearance(self):
        result = plain_watch_summary({})
        self.assertIn("Float(유통주식 수)", result)
        self.assertIn("Dilution(새 주식이 시장에 나올 위험)", result)
        self.assertIn("확인되지 않았습니다", result)
        self.assertIn("매수 추천이 아닙니다", result)
        self.assertIn("IEX", result)

    def test_truthy_non_boolean_does_not_clear_risk(self):
        result = plain_watch_summary({"float_verified": "true", "supply_clearance": 1})
        self.assertIn("아직 모릅니다", result)
        self.assertIn("확인되지 않았습니다", result)

    def test_verified_flags_do_not_create_buy_recommendation(self):
        result = plain_watch_summary({"float_verified": True, "supply_clearance": True})
        self.assertNotIn("아직 모릅니다", result)
        self.assertIn("매수 추천이 아닙니다", result)
        self.assertIn("전체 시장", result)


if __name__ == "__main__":
    unittest.main()
