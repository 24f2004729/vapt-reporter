# VAPT Report Generator - 15-20 Minute Live Demo Guide

Live URL: https://vapt-reporter-web.vercel.app

All built-in sample scans are synthetic and safe to demonstrate publicly (RFC 5737 documentation IPs `203.0.113.0/24` and `*.example.com` hostnames). Every demo click still sends raw XML through the real Flask parsers (`/api/parse/{nmap,nessus,burp}`) and generates a real ReportLab PDF (`/api/report/generate`).

---

## Pre-Demo Prep (10 seconds)
1. Open https://vapt-reporter-web.vercel.app in your browser.
2. Keep DevTools Network tab optional if the audience is technical (great for showing real `POST /api/parse/*` JSON normalization and `application/pdf` responses).
3. Click **Reset** in Step 1 whenever you want a clean slate between walkthroughs.

---

## Timed Walkthrough Script (15-20 Minutes)

### Minute 0-2: The Problem & Design
- Penetration testers run multiple scanners (Nmap for ports/services/NSE, Nessus for CVSS/CVE host findings, Burp Suite for web/API vulnerabilities).
- Each tool outputs a completely different XML schema. Teams spend hours copying findings into Word documents and aligning severities manually.
- This app normalizes all three schemas into one common finding format in a stateless 4-step workflow (zero DB storage of sensitive client scan data) and compiles a formatted PDF report in seconds.

### Minute 2-5: Step 1 - Engagement Metadata
- Click **Fill Details Only** in the Demo Environment banner.
- Walk through the fictional engagement:
  - Client: `Meridian FinTech Pvt. Ltd.`
  - Scope: `203.0.113.0/24` + `https://portal.meridian.example.com`
  - Classification: `CONFIDENTIAL`, Type: `Grey-box Penetration Test`
- Note: if short on time, click **Run Full Demo (16 Findings)** to parse all 3 scans and jump straight to Step 3. Otherwise click **Next: Import Scans**.

### Minute 5-10: Step 2 - Real XML Parsing (Nmap, Nessus, Burp)
- Show **one** tool manually first (best visual moment):
  1. Click **Load Sample XML** on **Nmap** to show raw `-oX` output (Apache 2.4.49 `CVE-2021-41773`, Redis `6379`, Telnet `23`, SMB `445`, SSLv3 POODLE).
  2. Click **Parse Nmap** -> live `POST /api/parse/nmap` returns **8 normalized findings**.
  3. Optionally click **Download** on **Burp** or **Nessus** and upload the downloaded file back via the file picker to prove real `multipart/form-data` upload handling.
- Then click **Load & Parse All 3 Demo Scans** to parse the rest cleanly:
  - **Nmap:** 8 findings (`2 Critical, 2 High, 1 Medium, 1 Low, 2 Info`)
  - **Nessus:** 4 findings (`Log4Shell CVSS 9.8`, `curl CVE-2023-38545`, weak SSH CBC, TLS 1.0/1.1)
  - **Burp Suite:** 4 findings (SQL injection, BOLA/IDOR, reflected XSS, missing headers / permissive CORS)
  - **Total:** **16 findings** across all 5 severity levels.

### Minute 10-13: Step 3 - Analyst Review & Triage
- Point out that automated scanners produce false positives and miss business-logic flaws.
- Live actions to show:
  1. Filter/inspect a **Critical** finding (e.g., SQL Injection or Log4Shell with CVE & CVSS score).
  2. Edit a finding's description or downgrade/upgrade severity to demonstrate analyst judgment.
  3. Delete one informational noise finding (e.g., open port `80` or `443`) to mimic false-positive cleanup.
  4. Add one **Manual** finding (e.g., "Missing Rate Limiting on `/api/v1/login`") to show hybrid automated + manual reporting.

### Minute 13-16: Step 4 - PDF Report Generation
- Preview the live severity distribution counts.
- Click **Generate PDF Report** -> downloads `VAPT_Report_Meridian_FinTech_Pvt._Ltd._20261214.pdf`.
- Open the downloaded PDF and scroll through:
  1. Cover page & classification banner
  2. Executive summary & severity distribution table
  3. Scope & methodology
  4. Summary findings table
  5. Detailed findings with evidence, CVEs, and CVSS scores
  6. Prioritized remediation plan (`24h / 7d / 30d / 90d` windows)

### Minute 16-20: Architecture & Expected Q&A
- **Why stateless (no database)?** Client scan XMLs contain highly sensitive infrastructure maps and vulnerability proofs. Processing in-memory avoids persisting sensitive client data at rest.
- **How are different XML schemas unified?** Each parser (`nmap_parser.py`, `nessus_parser.py`, `burp_parser.py`) emits the same standardized dictionary: `{tool, severity, title, description, host, hostname, port, protocol, service, evidence, cvss, cve}`.
- **Security hardening trade-off (great proactive point!):** The current parser uses Python's stdlib `xml.etree.ElementTree`. For untrusted external XML uploads in production, swapping to **`defusedxml`** prevents XXE / Billion Laughs XML entity expansion attacks, alongside strict upload size caps and authentication.
- **How does deployment work?** React 18 frontend + Flask/ReportLab backend deployed as a unified **Vercel Services** project (`vercel.json`), with `PDF_OUTPUT_DIR` falling back to `/tmp/generated` on serverless filesystems.
- **How would you scale it for an enterprise team?** Add RBAC/SSO authentication, encrypted object storage with retention policies, deduplication across repeated scans (fingerprinting by host + plugin/CWE), and async worker queues for multi-thousand-host `.nessus` files.

---

## Sample Data Files (`backend/samples/`)
- `demo_nmap.xml` - 2 hosts, 6 open ports, 2 NSE vulnerability scripts (8 findings)
- `demo_nessus.nessus` - 4 CVSS/CVE-tagged vulnerabilities across Critical/High/Medium/Low
- `demo_burp.xml` - 4 web/API issues with HTTP request/response evidence (SQLi, IDOR, XSS, CORS/headers)
