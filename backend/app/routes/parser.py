# =============================================================================
#  vapt_reporter / backend / app / routes / parser.py
#  ---------------------------------------------------------------------------
#  Parser Routes — accept XML uploads, return structured findings JSON
# =============================================================================

from flask          import Blueprint, request, jsonify
from app.parsers.nmap_parser   import parse_nmap_xml
from app.parsers.nessus_parser import parse_nessus_xml
from app.parsers.burp_parser   import parse_burp_xml

parser_bp = Blueprint("parser", __name__)


def _get_xml_content(req) -> tuple[str | None, str | None]:
    """
    Extract XML content from either:
      - multipart/form-data file upload (field name 'file')
      - JSON body with 'content' key (pasted XML)
    Returns (xml_string, error_message).
    """
    # File upload
    if "file" in req.files:
        f = req.files["file"]
        try:
            return f.read().decode("utf-8", errors="replace"), None
        except Exception as exc:
            return None, f"File read error: {exc}"

    # JSON body with pasted content
    data = req.get_json(silent=True)
    if data and data.get("content"):
        return data["content"], None

    return None, "No file or content provided"


@parser_bp.route("/nmap", methods=["POST"])
def parse_nmap():
    """
    POST /api/parse/nmap
    Accepts Nmap XML (file upload or JSON body) and returns structured findings.
    """
    content, err = _get_xml_content(request)
    if err:
        return jsonify({"error": err}), 400

    result = parse_nmap_xml(content)
    return jsonify(result), 200


@parser_bp.route("/nessus", methods=["POST"])
def parse_nessus():
    """POST /api/parse/nessus — parses .nessus XML export."""
    content, err = _get_xml_content(request)
    if err:
        return jsonify({"error": err}), 400

    result = parse_nessus_xml(content)
    return jsonify(result), 200


@parser_bp.route("/burp", methods=["POST"])
def parse_burp():
    """POST /api/parse/burp — parses Burp Suite XML export."""
    content, err = _get_xml_content(request)
    if err:
        return jsonify({"error": err}), 400

    result = parse_burp_xml(content)
    return jsonify(result), 200


# =============================================================================
#  vapt_reporter / backend / app / routes / report.py
#  ---------------------------------------------------------------------------
#  Report Generation Route — accepts full report data, returns PDF bytes
# =============================================================================

from flask          import Blueprint, request, jsonify, send_file
from app.generator.pdf_generator import generate_pdf
import io
import logging

logger    = logging.getLogger(__name__)
report_bp = Blueprint("report", __name__)


@report_bp.route("/generate", methods=["POST"])
def generate():
    """
    POST /api/report/generate

    Request body (JSON):
    {
      "engagement": {
        "report_title":     "VAPT Report — Acme Corp",
        "client_name":      "Acme Corporation",
        "tester_name":      "John Doe",
        "tester_org":       "CyberSec Consultants",
        "test_start":       "2026-05-01",
        "test_end":         "2026-05-07",
        "report_date":      "2026-05-10",
        "classification":   "CONFIDENTIAL",
        "scope":            "10.0.0.0/24 — all hosts",
        "test_type":        "Grey-box Penetration Test",
        "tools_used":       ["Nmap", "Nessus", "Burp Suite Pro"]
      },
      "findings": [ ... ]   // list of standardised finding dicts
    }

    Returns: PDF file as application/pdf
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    engagement = data.get("engagement", {})
    findings   = data.get("findings",   [])

    if not findings:
        return jsonify({"error": "No findings provided — cannot generate empty report"}), 400

    if not engagement.get("client_name"):
        return jsonify({"error": "engagement.client_name is required"}), 400

    try:
        pdf_bytes = generate_pdf(engagement, findings)
    except Exception as exc:
        logger.exception("PDF generation failed")
        return jsonify({"error": f"PDF generation error: {exc}"}), 500

    # Build safe filename
    client   = engagement.get("client_name", "report").replace(" ", "_")
    date_str = engagement.get("report_date", "").replace("-", "")
    filename = f"VAPT_Report_{client}_{date_str}.pdf"

    return send_file(
        io.BytesIO(pdf_bytes),
        mimetype="application/pdf",
        as_attachment=True,
        download_name=filename,
    )


@report_bp.route("/preview", methods=["POST"])
def preview():
    """
    POST /api/report/preview
    Same as /generate but returns summary stats instead of PDF.
    Used by the frontend to show a preview before downloading.
    """
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400

    findings   = data.get("findings", [])
    engagement = data.get("engagement", {})

    from collections import Counter
    sev_counts = Counter(f.get("severity", "INFO") for f in findings)
    tool_counts = Counter(f.get("tool", "Manual") for f in findings)

    return jsonify({
        "total_findings":   len(findings),
        "severity_counts":  dict(sev_counts),
        "tool_counts":      dict(tool_counts),
        "client_name":      engagement.get("client_name", ""),
        "report_title":     engagement.get("report_title", ""),
        "ready":            True,
    }), 200
