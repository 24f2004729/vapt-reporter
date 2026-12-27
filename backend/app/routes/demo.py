# =============================================================================
#  vapt_reporter / backend / app / routes / demo.py
#  ---------------------------------------------------------------------------
#  Synthetic Demo Environment Routes
#  Serves fictional RFC 5737 / example.com sample scans from backend/samples/
#  so the full 4-step workflow can be simulated live in minutes.
# =============================================================================

import os
from flask import Blueprint, jsonify, send_file

demo_bp = Blueprint("demo", __name__)

_SAMPLES_DIR = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", "samples")
)

_SAMPLE_FILES = {
    "nmap": ("demo_nmap.xml", "application/xml"),
    "nessus": ("demo_nessus.nessus", "application/xml"),
    "burp": ("demo_burp.xml", "application/xml"),
}

DEMO_ENGAGEMENT = {
    "report_title": "VAPT Report: Meridian FinTech External & API Assessment (Demo)",
    "client_name": "Meridian FinTech Pvt. Ltd.",
    "tester_name": "Ojas Komal Barhate",
    "tester_org": "Security Assessment Demo Environment",
    "test_start": "2026-12-08",
    "test_end": "2026-12-12",
    "report_date": "2026-12-14",
    "classification": "CONFIDENTIAL",
    "scope": "203.0.113.0/24\nhttps://portal.meridian.example.com",
    "test_type": "Grey-box Penetration Test",
    "tools_used": ["Nmap", "Nessus", "Burp Suite Pro"],
}


def _read_sample(tool: str) -> str:
    filename, _ = _SAMPLE_FILES[tool]
    path = os.path.join(_SAMPLES_DIR, filename)
    with open(path, "r", encoding="utf-8") as f:
        return f.read()


@demo_bp.route("/samples", methods=["GET"])
def get_demo_samples():
    """Return fictional demo engagement metadata and raw synthetic XML scans."""
    return jsonify({
        "is_demo": True,
        "notice": "All targets use RFC 5737 documentation IPs (203.0.113.0/24) and example.com domains.",
        "engagement": DEMO_ENGAGEMENT,
        "samples": {
            "nmap": _read_sample("nmap"),
            "nessus": _read_sample("nessus"),
            "burp": _read_sample("burp"),
        },
        "filenames": {k: v[0] for k, v in _SAMPLE_FILES.items()},
    }), 200


@demo_bp.route("/download/<tool>", methods=["GET"])
def download_demo_sample(tool: str):
    """Download an individual synthetic scan file for live upload demos."""
    if tool not in _SAMPLE_FILES:
        return jsonify({"error": f"Unknown tool '{tool}'. Use nmap, nessus, or burp."}), 404
    filename, mimetype = _SAMPLE_FILES[tool]
    path = os.path.join(_SAMPLES_DIR, filename)
    if not os.path.exists(path):
        return jsonify({"error": f"Sample file {filename} missing on server"}), 404
    return send_file(path, mimetype=mimetype, as_attachment=True, download_name=filename)
