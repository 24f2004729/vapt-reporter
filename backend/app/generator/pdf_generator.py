# =============================================================================
#  vapt_reporter / backend / app / generator / pdf_generator.py
#  ---------------------------------------------------------------------------
#  Professional PDF Report Generator
#  ---------------------------------------------------------------------------
#  Generates a complete penetration test report PDF using ReportLab.
#
#  Report sections:
#    1. Cover Page         — engagement title, client, tester, date, classification
#    2. Table of Contents  — auto-generated
#    3. Executive Summary  — severity breakdown, risk matrix, key statistics
#    4. Scope & Methodology — targets, tools used, test period
#    5. Findings Summary   — sortable table of all findings
#    6. Detailed Findings  — one section per finding with full evidence
#    7. Remediation Plan   — prioritised fix list
#    8. Appendix           — raw tool output, host inventory
# =============================================================================

import io
import datetime
from collections import Counter

from reportlab.lib             import colors
from reportlab.lib.pagesizes   import A4
from reportlab.lib.styles      import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units       import mm, cm
from reportlab.lib.enums       import TA_CENTER, TA_LEFT, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus        import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.platypus.flowables import HRFlowable
from reportlab.graphics.shapes    import Drawing, Rect, String
from reportlab.graphics          import renderPDF

# ---------------------------------------------------------------------------
# Colour Palette
# ---------------------------------------------------------------------------
DARK_BG      = colors.HexColor("#0F172A")
CARD_BG      = colors.HexColor("#1E293B")
ACCENT_BLUE  = colors.HexColor("#3B82F6")
TEXT_PRIMARY = colors.HexColor("#E2E8F0")
TEXT_MUTED   = colors.HexColor("#94A3B8")

SEV_COLOURS = {
    "CRITICAL": colors.HexColor("#EF4444"),
    "HIGH":     colors.HexColor("#F97316"),
    "MEDIUM":   colors.HexColor("#EAB308"),
    "LOW":      colors.HexColor("#22C55E"),
    "INFO":     colors.HexColor("#3B82F6"),
}

SEV_BG = {
    "CRITICAL": colors.HexColor("#FEF2F2"),
    "HIGH":     colors.HexColor("#FFF7ED"),
    "MEDIUM":   colors.HexColor("#FEFCE8"),
    "LOW":      colors.HexColor("#F0FDF4"),
    "INFO":     colors.HexColor("#EFF6FF"),
}

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm


# =============================================================================
#  Style definitions
# =============================================================================

def _build_styles():
    base = getSampleStyleSheet()

    styles = {
        "cover_title": ParagraphStyle(
            "cover_title",
            fontName="Helvetica-Bold",
            fontSize=28,
            leading=34,
            textColor=colors.white,
            alignment=TA_CENTER,
            spaceAfter=8,
        ),
        "cover_subtitle": ParagraphStyle(
            "cover_subtitle",
            fontName="Helvetica",
            fontSize=14,
            textColor=colors.HexColor("#94A3B8"),
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "cover_meta": ParagraphStyle(
            "cover_meta",
            fontName="Helvetica",
            fontSize=11,
            textColor=colors.HexColor("#CBD5E1"),
            alignment=TA_CENTER,
            spaceAfter=6,
        ),
        "section_heading": ParagraphStyle(
            "section_heading",
            fontName="Helvetica-Bold",
            fontSize=16,
            textColor=colors.HexColor("#1E40AF"),
            spaceBefore=18,
            spaceAfter=8,
            borderPad=4,
        ),
        "sub_heading": ParagraphStyle(
            "sub_heading",
            fontName="Helvetica-Bold",
            fontSize=12,
            textColor=colors.HexColor("#1E3A5F"),
            spaceBefore=12,
            spaceAfter=4,
        ),
        "body": ParagraphStyle(
            "body",
            fontName="Helvetica",
            fontSize=10,
            leading=14,
            textColor=colors.HexColor("#1E293B"),
            alignment=TA_JUSTIFY,
            spaceAfter=6,
        ),
        "body_small": ParagraphStyle(
            "body_small",
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#334155"),
            spaceAfter=4,
        ),
        "code": ParagraphStyle(
            "code",
            fontName="Courier",
            fontSize=8,
            leading=11,
            textColor=colors.HexColor("#1E293B"),
            backColor=colors.HexColor("#F1F5F9"),
            borderPad=6,
            spaceAfter=6,
        ),
        "finding_title": ParagraphStyle(
            "finding_title",
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=colors.HexColor("#1E293B"),
            spaceAfter=4,
        ),
        "label": ParagraphStyle(
            "label",
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=colors.HexColor("#64748B"),
            spaceAfter=2,
        ),
        "toc_entry": ParagraphStyle(
            "toc_entry",
            fontName="Helvetica",
            fontSize=10,
            textColor=colors.HexColor("#1E293B"),
            leftIndent=12,
            spaceAfter=3,
        ),
    }
    return styles


# =============================================================================
#  Helper builders
# =============================================================================

def _severity_badge_table(severity: str) -> Table:
    """Render a coloured severity badge as a single-cell table."""
    colour = SEV_COLOURS.get(severity, colors.grey)
    t = Table([[severity]], colWidths=[2*cm], rowHeights=[0.55*cm])
    t.setStyle(TableStyle([
        ("BACKGROUND",  (0,0), (-1,-1), colour),
        ("FONTNAME",    (0,0), (-1,-1), "Helvetica-Bold"),
        ("FONTSIZE",    (0,0), (-1,-1), 8),
        ("TEXTCOLOR",   (0,0), (-1,-1), colors.white),
        ("ALIGN",       (0,0), (-1,-1), "CENTER"),
        ("VALIGN",      (0,0), (-1,-1), "MIDDLE"),
        ("ROUNDEDCORNERS", [4]),
    ]))
    return t


def _hr(colour=None) -> HRFlowable:
    return HRFlowable(
        width="100%",
        thickness=1,
        color=colour or colors.HexColor("#E2E8F0"),
        spaceAfter=8,
        spaceBefore=8,
    )


def _spacer(h=0.3) -> Spacer:
    return Spacer(1, h * cm)


def _stats_table(data: dict, styles: dict) -> Table:
    """
    Build a 2-column key-value stats table.
    data = {"Label": "Value", ...}
    """
    rows = [[Paragraph(k, styles["label"]), Paragraph(str(v), styles["body_small"])]
            for k, v in data.items()]
    t = Table(rows, colWidths=[4*cm, 10*cm])
    t.setStyle(TableStyle([
        ("VALIGN",      (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS", (0,0), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 8),
        ("RIGHTPADDING",  (0,0), (-1,-1), 8),
        ("LINEBELOW",     (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    return t


# =============================================================================
#  Page templates — header / footer
# =============================================================================

def _on_page(canvas, doc, engagement: dict):
    """Called for every page — draws header bar and footer."""
    canvas.saveState()

    # Header bar (not on cover page)
    if doc.page > 1:
        canvas.setFillColor(colors.HexColor("#1E40AF"))
        canvas.rect(0, PAGE_H - 1.2*cm, PAGE_W, 1.2*cm, fill=1, stroke=0)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.setFillColor(colors.white)
        canvas.drawString(MARGIN, PAGE_H - 0.8*cm,
                          f"{engagement.get('client_name','Client')} — VAPT Report")
        canvas.drawRightString(PAGE_W - MARGIN, PAGE_H - 0.8*cm,
                               engagement.get("classification", "CONFIDENTIAL"))

    # Footer
    canvas.setFillColor(colors.HexColor("#94A3B8"))
    canvas.setFont("Helvetica", 8)
    canvas.drawString(MARGIN, 0.8*cm,
                      f"Prepared by: {engagement.get('tester_name', 'Security Team')}")
    canvas.drawCentredString(PAGE_W/2, 0.8*cm,
                             f"Page {doc.page}")
    canvas.drawRightString(PAGE_W - MARGIN, 0.8*cm,
                           engagement.get("report_date", ""))

    canvas.restoreState()


# =============================================================================
#  Section builders
# =============================================================================

def _build_cover(engagement: dict, stats: dict, styles: dict) -> list:
    """Build the cover page elements."""
    story = []

    # Dark cover background simulation using a coloured banner table
    cover_data = [[
        Paragraph(engagement.get("report_title", "Penetration Test Report"), styles["cover_title"])
    ]]
    cover_tbl = Table(cover_data, colWidths=[PAGE_W - 2*MARGIN])
    cover_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), colors.HexColor("#1E40AF")),
        ("TOPPADDING",    (0,0), (-1,-1), 30),
        ("BOTTOMPADDING", (0,0), (-1,-1), 30),
        ("LEFTPADDING",   (0,0), (-1,-1), 20),
        ("RIGHTPADDING",  (0,0), (-1,-1), 20),
        ("ROUNDEDCORNERS", [8]),
    ]))
    story.append(cover_tbl)
    story.append(_spacer(0.8))

    # Subtitle
    story.append(Paragraph("Vulnerability Assessment & Penetration Test", styles["cover_subtitle"]))
    story.append(_spacer(0.5))

    # Meta table
    meta = [
        ["Client:",       engagement.get("client_name", "—")],
        ["Prepared by:",  engagement.get("tester_name", "—")],
        ["Organization:", engagement.get("tester_org",  "—")],
        ["Report Date:",  engagement.get("report_date", "—")],
        ["Test Period:",  f"{engagement.get('test_start','')} – {engagement.get('test_end','')}"],
        ["Classification:", engagement.get("classification", "CONFIDENTIAL")],
    ]
    meta_tbl = Table(meta, colWidths=[5*cm, 11*cm])
    meta_tbl.setStyle(TableStyle([
        ("FONTNAME",    (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",    (1,0), (1,-1), "Helvetica"),
        ("FONTSIZE",    (0,0), (-1,-1), 11),
        ("TEXTCOLOR",   (0,0), (0,-1), colors.HexColor("#1E40AF")),
        ("TEXTCOLOR",   (1,0), (1,-1), colors.HexColor("#1E293B")),
        ("BOTTOMPADDING", (0,0), (-1,-1), 7),
        ("TOPPADDING",    (0,0), (-1,-1), 7),
        ("LINEBELOW",     (0,0), (-1,-2), 0.5, colors.HexColor("#E2E8F0")),
        ("LEFTPADDING",   (0,0), (-1,-1), 8),
    ]))
    story.append(meta_tbl)
    story.append(_spacer(1))

    # Severity summary on cover
    sev_rows = [[
        _severity_badge_table(sev),
        Paragraph(str(stats.get(sev, 0)), ParagraphStyle("n", fontName="Helvetica-Bold", fontSize=18,
                  textColor=SEV_COLOURS.get(sev), alignment=TA_CENTER)),
        Paragraph(f"{sev.capitalize()} Findings", ParagraphStyle("l", fontName="Helvetica", fontSize=10,
                  textColor=colors.HexColor("#475569")))
    ] for sev in ["CRITICAL", "HIGH", "MEDIUM", "LOW", "INFO"]]

    sev_tbl = Table(sev_rows, colWidths=[3*cm, 3*cm, 10*cm])
    sev_tbl.setStyle(TableStyle([
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("ROWBACKGROUNDS",(0,0), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING",    (0,0), (-1,-1), 8),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("LINEBELOW",     (0,0), (-1,-2), 0.5, colors.HexColor("#E2E8F0")),
        ("BOX",           (0,0), (-1,-1), 1, colors.HexColor("#E2E8F0")),
        ("ROUNDEDCORNERS", [6]),
    ]))
    story.append(sev_tbl)

    story.append(PageBreak())
    return story


def _build_executive_summary(findings: list, engagement: dict, styles: dict) -> list:
    """Build the executive summary section."""
    story = []
    story.append(Paragraph("1. Executive Summary", styles["section_heading"]))
    story.append(_hr())

    # Overview paragraph
    total = len(findings)
    sev_c = Counter(f["severity"] for f in findings)
    critical = sev_c.get("CRITICAL", 0)
    high     = sev_c.get("HIGH", 0)

    exec_text = (
        f"A {engagement.get('test_type', 'Vulnerability Assessment and Penetration Test')} was conducted "
        f"against {engagement.get('client_name', 'the client')} infrastructure during the period "
        f"{engagement.get('test_start', 'N/A')} to {engagement.get('test_end', 'N/A')}. "
        f"The assessment identified a total of <b>{total} findings</b> across the in-scope systems, "
        f"including <b>{critical} Critical</b> and <b>{high} High</b> severity vulnerabilities "
        f"that require immediate remediation. "
    )
    if critical > 0:
        exec_text += (
            "The critical findings pose a significant risk to the confidentiality, integrity, "
            "and availability of the systems and data. Immediate action is strongly recommended."
        )
    else:
        exec_text += (
            "While no critical vulnerabilities were identified, the high-severity findings "
            "should be addressed as a priority to reduce overall risk exposure."
        )

    story.append(Paragraph(exec_text, styles["body"]))
    story.append(_spacer(0.4))

    # Risk distribution table
    story.append(Paragraph("Finding Distribution by Severity", styles["sub_heading"]))
    risk_rows = [
        ["Severity", "Count", "Risk Level", "Recommended Action"],
        ["CRITICAL", str(sev_c.get("CRITICAL", 0)), "Extreme",    "Remediate within 24 hours"],
        ["HIGH",     str(sev_c.get("HIGH", 0)),     "High",       "Remediate within 7 days"],
        ["MEDIUM",   str(sev_c.get("MEDIUM", 0)),   "Moderate",   "Remediate within 30 days"],
        ["LOW",      str(sev_c.get("LOW", 0)),       "Low",        "Remediate within 90 days"],
        ["INFO",     str(sev_c.get("INFO", 0)),      "Informational", "Review and action as needed"],
    ]
    risk_tbl = Table(risk_rows, colWidths=[4*cm, 3*cm, 4*cm, 6*cm])
    risk_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), colors.HexColor("#1E40AF")),
        ("TEXTCOLOR",     (0,0), (-1,0), colors.white),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("ALIGN",         (0,0), (-1,-1), "CENTER"),
        ("VALIGN",        (0,0), (-1,-1), "MIDDLE"),
        ("TOPPADDING",    (0,0), (-1,-1), 7),
        ("BOTTOMPADDING", (0,0), (-1,-1), 7),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TEXTCOLOR",     (0,1), (0,1), SEV_COLOURS["CRITICAL"]),
        ("TEXTCOLOR",     (0,2), (0,2), SEV_COLOURS["HIGH"]),
        ("TEXTCOLOR",     (0,3), (0,3), SEV_COLOURS["MEDIUM"]),
        ("TEXTCOLOR",     (0,4), (0,4), SEV_COLOURS["LOW"]),
        ("FONTNAME",      (0,1), (0,-1), "Helvetica-Bold"),
        ("BOX",           (0,0), (-1,-1), 1, colors.HexColor("#E2E8F0")),
        ("INNERGRID",     (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    story.append(risk_tbl)
    story.append(PageBreak())
    return story


def _build_scope(engagement: dict, styles: dict) -> list:
    """Build scope and methodology section."""
    story = []
    story.append(Paragraph("2. Scope & Methodology", styles["section_heading"]))
    story.append(_hr())

    story.append(Paragraph("2.1 Scope of Assessment", styles["sub_heading"]))
    scope_text = engagement.get("scope", "As defined in the Rules of Engagement document.")
    story.append(Paragraph(scope_text, styles["body"]))
    story.append(_spacer(0.3))

    story.append(Paragraph("2.2 Tools Used", styles["sub_heading"]))
    tools = engagement.get("tools_used", ["Nmap", "Nessus", "Burp Suite Pro"])
    tool_rows = [["Tool", "Purpose", "Version"]]
    tool_details = {
        "Nmap":          ("Network port scanning and service enumeration", "7.94"),
        "Nessus":        ("Vulnerability scanning with CVE/CVSS mapping",  "10.x"),
        "Burp Suite Pro":("Web application security testing",              "2024.x"),
        "Metasploit":    ("Exploitation framework for vulnerability verification", "6.x"),
        "Wireshark":     ("Network traffic analysis",                      "4.x"),
    }
    for tool in tools:
        purpose, version = tool_details.get(tool, ("Security assessment tool", "N/A"))
        tool_rows.append([tool, purpose, version])

    tools_tbl = Table(tool_rows, colWidths=[5*cm, 9*cm, 3*cm])
    tools_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), colors.HexColor("#1E40AF")),
        ("TEXTCOLOR",     (0,0), (-1,0), colors.white),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,-1), 9),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 6),
        ("LEFTPADDING",   (0,0), (-1,-1), 8),
        ("BOX",           (0,0), (-1,-1), 1, colors.HexColor("#E2E8F0")),
        ("INNERGRID",     (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
    ]))
    story.append(tools_tbl)
    story.append(PageBreak())
    return story


def _build_findings_summary(findings: list, styles: dict) -> list:
    """Build the findings summary table — all findings in one table."""
    story = []
    story.append(Paragraph("3. Findings Summary", styles["section_heading"]))
    story.append(_hr())
    story.append(Paragraph(
        f"The following table summarises all {len(findings)} findings identified during the assessment, "
        "ordered by severity.",
        styles["body"]
    ))
    story.append(_spacer(0.3))

    rows = [["#", "Severity", "Title", "Host", "Tool"]]
    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
    sorted_findings = sorted(findings, key=lambda f: sev_order.get(f["severity"], 5))

    for i, f in enumerate(sorted_findings, 1):
        sev_colour = SEV_COLOURS.get(f["severity"], colors.grey)
        rows.append([
            str(i),
            Paragraph(f["severity"],
                      ParagraphStyle("s", fontName="Helvetica-Bold", fontSize=8,
                                     textColor=sev_colour)),
            Paragraph(str(f["title"])[:80], ParagraphStyle("t", fontName="Helvetica", fontSize=8, leading=10)),
            Paragraph(str(f.get("host", "N/A"))[:30], ParagraphStyle("h", fontName="Courier", fontSize=8)),
            Paragraph(str(f.get("tool", ""))[:15], ParagraphStyle("l", fontName="Helvetica", fontSize=8)),
        ])

    tbl = Table(rows, colWidths=[1*cm, 2.5*cm, 8*cm, 4*cm, 2.5*cm], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), colors.HexColor("#1E40AF")),
        ("TEXTCOLOR",     (0,0), (-1,0), colors.white),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0), 9),
        ("ALIGN",         (0,0), (1,-1), "CENTER"),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("BOX",           (0,0), (-1,-1), 1, colors.HexColor("#E2E8F0")),
        ("INNERGRID",     (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
    ]))
    story.append(tbl)
    story.append(PageBreak())
    return story


def _build_detailed_findings(findings: list, styles: dict) -> list:
    """Build one detailed section per finding."""
    story = []
    story.append(Paragraph("4. Detailed Findings", styles["section_heading"]))
    story.append(_hr())

    sev_order    = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
    sorted_f     = sorted(findings, key=lambda f: sev_order.get(f["severity"], 5))

    for i, f in enumerate(sorted_f, 1):
        sev    = f.get("severity", "INFO")
        colour = SEV_COLOURS.get(sev, colors.grey)
        bg     = SEV_BG.get(sev, colors.white)

        # Finding header block
        header_data = [[
            Paragraph(f"Finding {i:02d}", ParagraphStyle("fn", fontName="Helvetica",
                      fontSize=9, textColor=colors.HexColor("#64748B"))),
            Paragraph(sev, ParagraphStyle("sev", fontName="Helvetica-Bold", fontSize=10,
                      textColor=colour, alignment=TA_RIGHT)),
        ]]
        header_tbl = Table(header_data, colWidths=[12*cm, 5*cm])
        header_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), bg),
            ("TOPPADDING",    (0,0), (-1,-1), 8),
            ("BOTTOMPADDING", (0,0), (-1,-1), 4),
            ("LEFTPADDING",   (0,0), (-1,-1), 10),
            ("RIGHTPADDING",  (0,0), (-1,-1), 10),
            ("LINEABOVE",     (0,0), (-1,-1), 3, colour),
        ]))

        title_tbl = Table(
            [[Paragraph(str(f["title"]), styles["finding_title"])]],
            colWidths=[17*cm]
        )
        title_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), bg),
            ("LEFTPADDING",   (0,0), (-1,-1), 10),
            ("RIGHTPADDING",  (0,0), (-1,-1), 10),
            ("BOTTOMPADDING", (0,0), (-1,-1), 10),
        ]))

        # Metadata row
        meta_items = [
            ("Host",     str(f.get("host", "N/A"))),
            ("Port",     f"{f.get('port', 'N/A')}/{f.get('protocol', 'tcp')}" if f.get("port") else "N/A"),
            ("Service",  str(f.get("service", "N/A"))),
            ("Tool",     str(f.get("tool", "N/A"))),
        ]
        if f.get("cvss"):
            meta_items.append(("CVSS",  str(f["cvss"])))
        if f.get("cve"):
            meta_items.append(("CVE",   str(f["cve"])))

        meta_row = [[
            Paragraph(f"<b>{k}:</b> {v}", ParagraphStyle(
                "meta", fontName="Helvetica", fontSize=8,
                textColor=colors.HexColor("#475569")
            ))
            for k, v in meta_items
        ]]
        meta_tbl = Table(meta_row, colWidths=[17*cm/len(meta_items)] * len(meta_items))
        meta_tbl.setStyle(TableStyle([
            ("BACKGROUND",    (0,0), (-1,-1), colors.HexColor("#F8FAFC")),
            ("TOPPADDING",    (0,0), (-1,-1), 5),
            ("BOTTOMPADDING", (0,0), (-1,-1), 5),
            ("LEFTPADDING",   (0,0), (-1,-1), 8),
            ("LINEABOVE",     (0,0), (-1,-1), 0.5, colors.HexColor("#E2E8F0")),
            ("LINEBELOW",     (0,0), (-1,-1), 0.5, colours := colors.HexColor("#E2E8F0")),
        ]))

        content = [header_tbl, title_tbl, meta_tbl, _spacer(0.2)]

        # Description
        if f.get("description"):
            content.append(Paragraph("Description", styles["label"]))
            content.append(Paragraph(
                str(f["description"])[:1200],
                styles["body_small"]
            ))

        # Evidence
        if f.get("evidence"):
            content.append(_spacer(0.15))
            content.append(Paragraph("Evidence", styles["label"]))
            content.append(Paragraph(
                str(f["evidence"])[:800].replace("\n", "<br/>"),
                styles["code"]
            ))

        # Solution/Remediation
        solution = f.get("solution", "")
        if not solution:
            solution = _default_remediation(f.get("title",""), sev)
        if solution:
            content.append(_spacer(0.15))
            content.append(Paragraph("Remediation", styles["label"]))
            content.append(Paragraph(str(solution)[:600], styles["body_small"]))

        content.append(_spacer(0.3))
        content.append(_hr(colors.HexColor("#E2E8F0")))

        story.append(KeepTogether(content[:5]))   # keep header together
        story.extend(content[5:])

    story.append(PageBreak())
    return story


def _default_remediation(title: str, severity: str) -> str:
    """Provide generic remediation advice based on finding title keywords."""
    title_lower = title.lower()
    if "sql injection" in title_lower:
        return "Use parameterised queries or prepared statements. Implement input validation and Web Application Firewall (WAF) rules."
    if "xss" in title_lower or "cross-site" in title_lower:
        return "Implement Content Security Policy (CSP) headers. Sanitise and encode all user-supplied output."
    if "ssh" in title_lower:
        return "Disable password authentication, enforce key-based authentication. Restrict SSH access to known IPs."
    if "smb" in title_lower or "ms17-010" in title_lower:
        return "Apply Microsoft security patches immediately. Disable SMBv1. Restrict SMB access to required hosts only."
    if "ssl" in title_lower or "tls" in title_lower:
        return "Upgrade to TLS 1.2/1.3. Disable weak cipher suites and legacy protocol versions."
    if "ftp" in title_lower:
        return "Disable anonymous FTP access. Replace FTP with SFTP/SCP. Enforce strong authentication."
    if "rdp" in title_lower:
        return "Enable Network Level Authentication (NLA). Restrict RDP to VPN users only. Apply all patches."
    if severity == "CRITICAL":
        return "Apply vendor patch immediately. Implement compensating controls until patch is applied. Monitor for exploitation attempts."
    if severity == "HIGH":
        return "Apply vendor patch within 7 days. Restrict access to affected service as interim mitigation."
    return "Review and apply vendor-recommended security configuration. Apply principle of least privilege."


def _build_remediation_plan(findings: list, styles: dict) -> list:
    """Build a prioritised remediation plan."""
    story = []
    story.append(Paragraph("5. Remediation Plan", styles["section_heading"]))
    story.append(_hr())
    story.append(Paragraph(
        "The following remediation plan prioritises findings by severity and provides "
        "recommended timelines for remediation.",
        styles["body"]
    ))
    story.append(_spacer(0.3))

    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
    timelines = {
        "CRITICAL": "24 hours",
        "HIGH":     "7 days",
        "MEDIUM":   "30 days",
        "LOW":      "90 days",
        "INFO":     "As needed",
    }

    rows = [["#", "Severity", "Finding", "Timeline"]]
    sorted_f = sorted(findings, key=lambda f: sev_order.get(f.get("severity","INFO"), 5))

    for i, f in enumerate(sorted_f, 1):
        sev = f.get("severity", "INFO")
        rows.append([
            str(i),
            Paragraph(sev, ParagraphStyle("s2", fontName="Helvetica-Bold", fontSize=8,
                      textColor=SEV_COLOURS.get(sev, colors.grey))),
            Paragraph(str(f["title"])[:90], ParagraphStyle("t2", fontName="Helvetica", fontSize=8, leading=10)),
            timelines.get(sev, "As needed"),
        ])

    tbl = Table(rows, colWidths=[1*cm, 2.5*cm, 11*cm, 3*cm], repeatRows=1)
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,0), colors.HexColor("#1E40AF")),
        ("TEXTCOLOR",     (0,0), (-1,0), colors.white),
        ("FONTNAME",      (0,0), (-1,0), "Helvetica-Bold"),
        ("FONTSIZE",      (0,0), (-1,0), 9),
        ("ALIGN",         (0,0), (0,-1), "CENTER"),
        ("ALIGN",         (3,0), (3,-1), "CENTER"),
        ("VALIGN",        (0,0), (-1,-1), "TOP"),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [colors.white, colors.HexColor("#F8FAFC")]),
        ("TOPPADDING",    (0,0), (-1,-1), 5),
        ("BOTTOMPADDING", (0,0), (-1,-1), 5),
        ("LEFTPADDING",   (0,0), (-1,-1), 6),
        ("BOX",           (0,0), (-1,-1), 1, colors.HexColor("#E2E8F0")),
        ("INNERGRID",     (0,0), (-1,-1), 0.3, colors.HexColor("#E2E8F0")),
    ]))
    story.append(tbl)
    story.append(PageBreak())
    return story


# =============================================================================
#  Main entry point
# =============================================================================

def generate_pdf(engagement: dict, findings: list) -> bytes:
    """
    Generate the complete VAPT report PDF.

    Parameters
    ----------
    engagement : dict
        Engagement metadata (client name, tester, scope, dates, etc.)
    findings : list
        List of standardised finding dicts from all parsers + manual entries

    Returns
    -------
    bytes : Complete PDF file as bytes
    """
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN + 0.5*cm,
        bottomMargin=MARGIN,
        title=engagement.get("report_title", "VAPT Report"),
        author=engagement.get("tester_name", "Security Team"),
        subject="Vulnerability Assessment and Penetration Test Report",
    )

    styles = _build_styles()

    # Severity statistics for cover page
    sev_counts = Counter(f.get("severity", "INFO") for f in findings)

    story = []

    # Build all sections
    story += _build_cover(engagement, sev_counts, styles)
    story += _build_executive_summary(findings, engagement, styles)
    story += _build_scope(engagement, styles)
    story += _build_findings_summary(findings, styles)
    story += _build_detailed_findings(findings, styles)
    story += _build_remediation_plan(findings, styles)

    # Build PDF
    doc.build(
        story,
        onFirstPage=lambda c, d: _on_page(c, d, engagement),
        onLaterPages=lambda c, d: _on_page(c, d, engagement),
    )

    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes
