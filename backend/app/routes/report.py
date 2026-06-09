# =============================================================================
#  vapt_reporter / backend / app / routes / report.py
#  Report generation route — re-exported from parser.py combined module
# =============================================================================
from flask          import Blueprint, request, jsonify, send_file
from app.generator.pdf_generator import generate_pdf
import io, logging

logger    = logging.getLogger(__name__)
report_bp = Blueprint("report", __name__)

@report_bp.route("/generate", methods=["POST"])
def generate():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    engagement = data.get("engagement", {})
    findings   = data.get("findings",   [])
    if not findings:
        return jsonify({"error": "No findings provided"}), 400
    if not engagement.get("client_name"):
        return jsonify({"error": "engagement.client_name required"}), 400
    try:
        pdf_bytes = generate_pdf(engagement, findings)
    except Exception as exc:
        logger.exception("PDF generation failed")
        return jsonify({"error": f"PDF error: {exc}"}), 500
    client   = engagement.get("client_name","report").replace(" ","_")
    date_str = engagement.get("report_date","").replace("-","")
    filename = f"VAPT_Report_{client}_{date_str}.pdf"
    return send_file(io.BytesIO(pdf_bytes), mimetype="application/pdf",
                     as_attachment=True, download_name=filename)

@report_bp.route("/preview", methods=["POST"])
def preview():
    data = request.get_json()
    if not data:
        return jsonify({"error": "No data provided"}), 400
    findings   = data.get("findings",   [])
    engagement = data.get("engagement", {})
    from collections import Counter
    sev_counts  = Counter(f.get("severity","INFO") for f in findings)
    tool_counts = Counter(f.get("tool","Manual")   for f in findings)
    return jsonify({
        "total_findings":  len(findings),
        "severity_counts": dict(sev_counts),
        "tool_counts":     dict(tool_counts),
        "client_name":     engagement.get("client_name",""),
        "ready":           True,
    }), 200
