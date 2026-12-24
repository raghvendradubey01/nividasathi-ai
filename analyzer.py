import re
from collections import Counter
from datetime import datetime
from io import BytesIO

import fitz

CATEGORIES = {
    "Eligibility": ["eligible", "eligibility", "bidder shall", "bidder must", "not eligible", "disqualified", "registration"],
    "Experience": ["experience", "similar work", "completed work", "work order", "completion certificate", "years of experience"],
    "Financial": ["turnover", "annual average", "net worth", "audited balance sheet", "financial year"],
    "EMD / Security": ["earnest money", "emd", "bid security", "performance security", "security deposit"],
    "Fees": [" tender fee", "document fee", "processing fee", "cost of tender"],
    "Documents": ["documents required", "upload", "certificate", "gst", "pan", "udyam", "undertaking", "declaration"],
    "Technical": ["technical specification", "technical requirement", "compliance", "specification", "scope of work"],
    "Penalties": ["liquidated damages", "penalty", "termination", "forfeiture", "late delivery"],
    "Deadlines": ["last date", "due date", "deadline", "bid submission", "submission date", "opening date", "pre-bid"],
}
DATE_RE = re.compile(r"\b(?:\d{1,2}[./-]\d{1,2}[./-]\d{2,4}|\d{1,2}\s+(?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?)\s+\d{4})\b", re.I)
MONEY_RE = re.compile(r"(?:INR|Rs\.?|₹)\s*([\d,]+(?:\.\d{1,2})?)", re.I)
TURNOVER_RE = re.compile(r"(?:average\s+)?annual\s+(?:average\s+)?turnover[^.\n]{0,100}?(?:INR|Rs\.?|₹)\s*([\d,]+(?:\.\d{1,2})?)", re.I)
EXPERIENCE_RE = re.compile(r"(\d{1,2})\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|similar)", re.I)

def _money(value):
    try:
        return float(value.replace(",", ""))
    except (ValueError, AttributeError):
        return None

def analyze_pdf(data: bytes, profile: dict):
    try:
        doc = fitz.open(stream=BytesIO(data), filetype="pdf")
    except Exception as exc:
        raise ValueError("The file could not be opened as a PDF.") from exc
    pages = []
    for index, page in enumerate(doc):
        text = page.get_text("text").strip()
        if text:
            pages.append({"page": index + 1, "text": text})
    total_pages = len(doc)
    doc.close()
    if not pages or sum(len(p["text"]) for p in pages) < 40:
        raise ValueError("No usable text was found. This may be a scanned PDF; OCR support is not available in this MVP.")

    findings = []
    seen = set()
    for item in pages:
        lines = [line.strip() for line in item["text"].splitlines() if line.strip()]
        for i, line in enumerate(lines):
            lower = line.lower()
            matched = [name for name, words in CATEGORIES.items() if any(w.strip() in lower for w in words)]
            if not matched:
                continue
            category = matched[0]
            excerpt = line[:700]
            key = (category, item["page"], excerpt.lower())
            if key in seen:
                continue
            seen.add(key)
            findings.append({
                "id": f"F{len(findings)+1:03d}",
                "category": category,
                "page": item["page"],
                "excerpt": excerpt,
                "confidence": "keyword match",
                "note": "Review the surrounding clause and tender addenda in the original PDF."
            })

    dates = []
    for item in pages:
        for match in DATE_RE.finditer(item["text"]):
            start = max(0, match.start() - 100)
            end = min(len(item["text"]), match.end() + 100)
            dates.append({"date_text": match.group(0), "page": item["page"], "context": " ".join(item["text"][start:end].split())})

    checks = []
    for item in pages:
        text = item["text"]
        for match in TURNOVER_RE.finditer(text):
            required = _money(match.group(1))
            supplied = profile.get("annual_turnover_inr")
            if required is not None:
                status = "not provided" if supplied in (None, "") else ("meets stated figure" if float(supplied) >= required else "below stated figure")
                checks.append({"requirement": "Annual turnover", "required_inr": required, "profile_value": supplied, "status": status, "page": item["page"], "excerpt": match.group(0)[:500]})
        for match in EXPERIENCE_RE.finditer(text):
            required = int(match.group(1))
            supplied = profile.get("years_experience")
            status = "not provided" if supplied in (None, "") else ("meets stated figure" if float(supplied) >= required else "below stated figure")
            checks.append({"requirement": "Experience (years)", "required_years": required, "profile_value": supplied, "status": status, "page": item["page"], "excerpt": match.group(0)[:500]})

    category_counts = dict(Counter(f["category"] for f in findings))
    return {
        "file_name_note": "PDF processed in memory; not stored by this application.",
        "pages": total_pages,
        "text_pages": len(pages),
        "findings": findings,
        "dates": dates,
        "profile_checks": checks,
        "category_counts": category_counts,
        "summary": {
            "findings_count": len(findings),
            "date_mentions": len(dates),
            "profile_checks": len(checks),
            "review_note": "Automated keyword screening only. Verify every item against the complete tender and corrigenda."
        }
    }
