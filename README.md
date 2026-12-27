# VAPT Report Generator

[![Live on Vercel](https://img.shields.io/badge/Vercel-Live%20Demo-black?style=flat&logo=vercel&logoColor=white)](https://vapt-reporter-web.vercel.app)

> **Live Demo:** [https://vapt-reporter-web.vercel.app](https://vapt-reporter-web.vercel.app) (React 18 frontend + Flask/ReportLab backend deployed via Vercel Services; stateless, zero setup required)

A full stack web application that parses scan output from **Nmap**, **Nessus**, and **Burp Suite Pro** and generates a professional PDF penetration test report — in 4 steps.

---

## What it does

```
Step 1: Engagement Details  →  client name, tester, scope, dates, classification
Step 2: Import Scans        →  upload/paste Nmap XML, Nessus .nessus, Burp Suite XML
Step 3: Review Findings     →  edit severity, remove false positives, add manual findings
Step 4: Generate            →  download professional PDF report
```

---

## Tech Stack

| Layer    | Technology                          |
|----------|-------------------------------------|
| Frontend | React 18, Tailwind CSS, Axios       |
| Backend  | Flask, ReportLab (PDF generation)   |
| Parsers  | Custom XML parsers (stdlib only)    |

No database — fully stateless. Everything runs in-memory per session.

---

## Architecture

```
vapt_reporter/
├── backend/
│   ├── run.py                         ← Flask entry point
│   ├── config.py                      ← Dev/Prod config
│   ├── requirements.txt
│   └── app/
│       ├── __init__.py                ← App factory
│       ├── parsers/
│       │   ├── nmap_parser.py         ← Nmap XML → findings
│       │   ├── nessus_parser.py       ← .nessus XML → findings (with CVSS/CVE)
│       │   └── burp_parser.py         ← Burp Suite XML → findings
│       ├── generator/
│       │   └── pdf_generator.py       ← ReportLab PDF generator (8 sections)
│       └── routes/
│           ├── parser.py              ← POST /api/parse/{nmap,nessus,burp}
│           └── report.py              ← POST /api/report/generate
└── frontend/
    └── src/
        ├── App.jsx                    ← 4-step wizard root
        ├── context/ReportContext.jsx  ← Global state (useReducer)
        ├── services/api.js            ← Axios API calls
        ├── components/
        │   └── StepIndicator.jsx      ← Step progress, severity badge, layout
        └── pages/
            ├── EngagementDetails.jsx  ← Step 1: client/tester/scope form
            ├── ImportScans.jsx        ← Step 2: file upload + paste XML
            ├── Findings.jsx           ← Step 3: review, edit, add manual
            └── GenerateReport.jsx     ← Step 4: preview stats + download PDF
```

---

## PDF Report Sections

1. **Cover Page** — title, client, tester, dates, classification, severity summary
2. **Executive Summary** — risk distribution table, narrative overview
3. **Scope & Methodology** — targets in scope, tools used
4. **Findings Summary** — all findings in a sortable table
5. **Detailed Findings** — one section per finding with description, evidence, remediation
6. **Remediation Plan** — prioritised fix list with timelines (24h / 7d / 30d / 90d)

---

## Setup

### Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate    # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
python run.py
# API at http://localhost:5000
```

### Frontend

```bash
cd frontend
npm install
cp .env.example .env
npm start
# App at http://localhost:3000
```

---

## API Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/parse/nmap`       | Parse Nmap XML — file upload or JSON body |
| POST | `/api/parse/nessus`     | Parse Nessus .nessus XML |
| POST | `/api/parse/burp`       | Parse Burp Suite XML export |
| POST | `/api/report/generate`  | Generate PDF — returns application/pdf |
| POST | `/api/report/preview`   | Preview stats without generating PDF |

---

## Testing with Sample Data

```bash
# Generate test Nmap XML
nmap -sV -sC -oX test_scan.xml scanme.nmap.org

# Upload at Step 2, or paste into the text area
```
