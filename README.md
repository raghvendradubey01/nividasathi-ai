# NividaSathi AI

**Tender clarity and bid-preparation assistant for India's MSMEs.**

NividaSathi turns a text-searchable tender PDF into a page-linked review: key clauses, deadlines, document checklist, and a preliminary comparison against a company profile.

> This is a decision-support tool, not legal advice and not an eligibility certificate. Always verify the original tender and consult the issuing authority/procurement professional. The first release uses transparent rule-based extraction; it can miss clauses and scanned PDFs require OCR (not included yet).

## MVP features

- Upload a PDF tender (text-searchable PDFs; 4 MB limit on Vercel (serverless request-size limit)).
- Extract page-by-page text and attach page numbers to every finding.
- Detect likely eligibility, experience, turnover, EMD/security, fee, deadline, document, technical and penalty clauses.
- Detect date mentions with page context.
- Compare a small set of self-declared company profile facts against explicit numeric requirements.
- Search/filter findings and download a JSON analysis report.
- No external AI API key and no document upload persistence.

## Run locally

Requires Python 3.10+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app:app --reload
```

Open http://127.0.0.1:8000

## Deployment

Deploy on Vercel using the included `vercel.json`, or as a Python web service (Render/Railway) using `render.yaml`.
- Build: `pip install -r requirements.txt`
- Start: `uvicorn app:app --host 0.0.0.0 --port $PORT`

On Vercel, keep uploads at or below 4 MB because serverless request bodies have a platform limit. On Render/Railway, the API's configured upload cap can be raised. The app is stateless. Uploaded PDF bytes are processed in memory and discarded after the request. Use HTTPS in production. Do not upload confidential documents until you have reviewed the hosting provider's data-handling terms.

## API

- `GET /api/health`
- `POST /api/analyze` — multipart form with `file` (PDF) and optional `profile` (JSON string).

Example profile:
```json
{
  "business_name": "Example MSME",
  "udyam_registered": true,
  "gst_registered": true,
  "annual_turnover_inr": 4500000,
  "years_experience": 4,
  "has_similar_work": true,
  "has_iso_certificate": false
}
```

## Current limitations

- Rule-based keyword and pattern matching is explainable but not exhaustive; tender wording varies.
- Numeric requirement matching is preliminary and conservative. It does not establish legal eligibility.
- Only text-extractable PDFs are supported; scanned/image-only PDFs return a clear error.
- Date extraction finds date-shaped text; it does not infer which date is the final submission deadline.
- No authentication, database, OCR, external AI model, bid submission, payment or e-signature.

## Responsible use

Treat each result as a review prompt. Confirm every requirement against the original PDF page and any corrigenda/addenda. Never rely on this tool alone to decide whether to bid.
