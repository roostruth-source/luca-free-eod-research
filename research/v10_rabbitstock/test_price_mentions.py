import unittest
from sec_document_review import review_text
from run_live_research import render_price_mentions

URL = "https://www.sec.gov/Archives/edgar/data/123/000000012326000001/test.htm"

class PriceMentionTests(unittest.TestCase):
    def test_render_price_lead_is_unverified_and_escaped(self):
        html = render_price_mentions({"price_mentions": [{
            "kind": "EXERCISE_PRICE_MENTION", "mentioned_price_usd": "0.57",
            "source_url": URL, "accepted_at_utc": "2026-11-30T12:00:00Z",
            "context": "<script>bad</script> subject to adjustment",
        }]})
        self.assertIn("$0.57", html)
        self.assertIn("현재 효력 미확인", html)
        self.assertIn(URL, html)
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("희석 위험 없음으로 해석 금지", render_price_mentions({}))

    def test_explicit_prices_are_leads_only(self):
        result = review_text("<p>Warrants have an exercise price of $4.00 per share.</p>"
                             "<p>Conversion price equal to $3.00 per share, subject to adjustment.</p>", URL)
        leads = result["price_mentions"]
        self.assertEqual([x["mentioned_price_usd"] for x in leads], ["4.00", "3.00"])
        self.assertTrue(all(not x["price_verified"] and not x["active_verified"] for x in leads))
        self.assertFalse(result["supply_clearance"])

    def test_unrelated_amount_and_formula_not_fixed_price(self):
        result = review_text("<p>Principal $500000. Conversion price equal to 90% of VWAP. "
                             "Exercise price of $0 per share.</p>", URL)
        self.assertEqual(result["price_mentions"], [])

if __name__ == "__main__":
    unittest.main()
