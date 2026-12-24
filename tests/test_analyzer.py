import unittest
import fitz

from analyzer import analyze_pdf


def make_pdf(*pages):
    doc = fitz.open()
    for text in pages:
        page = doc.new_page()
        page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


class AnalyzerTests(unittest.TestCase):
    def test_extracts_page_linked_findings_and_dates(self):
        pdf = make_pdf(
            "Tender fee: Rs. 500. Last date for bid submission 15/01/2027.",
            "Bidder must have 3 years of experience. Average annual turnover INR 25,00,000."
        )
        result = analyze_pdf(pdf, {"years_experience": 4, "annual_turnover_inr": 3000000})
        self.assertEqual(result["pages"], 2)
        self.assertTrue(any(f["category"] == "Fees" and f["page"] == 1 for f in result["findings"]))
        self.assertTrue(any(f["category"] == "Experience" and f["page"] == 2 for f in result["findings"]))
        self.assertEqual(len(result["dates"]), 1)
        self.assertEqual(result["profile_checks"][0]["status"], "meets stated figure")

    def test_scanned_or_empty_text_pdf_returns_clear_error(self):
        pdf = make_pdf("   ")
        with self.assertRaisesRegex(ValueError, "No usable text"):
            analyze_pdf(pdf, {})

    def test_profile_missing_is_not_assumed_to_fail(self):
        pdf = make_pdf("Bidder must have 5 years of experience.")
        result = analyze_pdf(pdf, {})
        self.assertEqual(result["profile_checks"][0]["status"], "not provided")


if __name__ == "__main__":
    unittest.main()
