import unittest
from datetime import datetime, timezone
from sec_supply_context import build


class SupplyPriceMapTests(unittest.TestCase):
    def test_keyword_and_numeric_context_do_not_verify_price(self):
        url = "https://www.sec.gov/Archives/edgar/data/123/456/test.htm"
        report = build([{
            "accepted_at_utc": "2026-11-30T12:00:00+00:00",
            "source_url": url, "form": "8-K",
            "matched_terms": [
                {"term": "WARRANT", "context": "warrants $2.50"},
                {"term": "WARRANT", "context": "warrants $3.00"},
                {"term": "ATM", "context": "ATM $1000000"},
            ],
        }], 0, datetime(2026, 12, 1, tzinfo=timezone.utc))
        self.assertEqual(len(report["price_map"]), 2)
        for item in report["price_map"]:
            self.assertIsNone(item["price_usd"])
            self.assertIsNone(item["remaining_shares"])
            self.assertFalse(item["active_verified"])
            self.assertFalse(item["price_verified"])
            self.assertEqual(item["source_urls"], [url])
        self.assertFalse(report["sec_clearance"])

    def test_no_documents_does_not_verify_price_map(self):
        report = build([], 0, datetime(2026, 12, 1, tzinfo=timezone.utc))
        self.assertEqual(report["price_map"], [])
        self.assertEqual(report["price_map_status"], "CONTRACT_TERMS_UNVERIFIED")


if __name__ == "__main__":
    unittest.main()
