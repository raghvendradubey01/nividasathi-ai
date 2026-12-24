import json
import os
from typing import Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles

from analyzer import analyze_pdf

app = FastAPI(
    title="NividaSathi AI",
    description="Evidence-backed tender review assistant for Indian MSMEs.",
    version="0.1.0",
)

app.mount("/static", StaticFiles(directory="static"), name="static")

@app.get("/", response_class=HTMLResponse)
async def home():
    with open("static/index.html", "r", encoding="utf-8") as page:
        return page.read()

@app.get("/api/health")
async def health():
    return {"status": "ok", "service": "NividaSathi AI", "version": "0.1.0"}

@app.post("/api/analyze")
async def analyze(file: UploadFile = File(...), profile: Optional[str] = Form(default=None)):
    if not file.filename or not file.filename.lower().endswith(".pdf"):
        raise HTTPException(status_code=400, detail="Please upload a PDF tender document.")
    raw = await file.read()
    if not raw:
        raise HTTPException(status_code=400, detail="The uploaded PDF is empty.")
    if len(raw) > 4 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="PDF exceeds the 4 MB limit (serverless request limit).")
    try:
        company = json.loads(profile) if profile else {}
        if not isinstance(company, dict):
            raise ValueError("Company profile must be a JSON object.")
    except (json.JSONDecodeError, ValueError) as exc:
        raise HTTPException(status_code=400, detail=f"Invalid company profile: {exc}")
    try:
        return analyze_pdf(raw, company)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    except Exception:
        raise HTTPException(status_code=500, detail="Could not analyze this PDF. Please check that it is a valid, text-searchable PDF.")
