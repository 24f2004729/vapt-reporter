# =============================================================================
#  vapt_reporter / backend / app / parsers / burp_parser.py
#  ---------------------------------------------------------------------------
#  Burp Suite Pro XML Export Parser
#  ---------------------------------------------------------------------------
#  Parses the XML export from Burp Suite Pro (Scanner → Issues → Save).
#
#  Burp Suite is focused on web application vulnerabilities:
#    • SQL Injection, XSS, CSRF, SSRF
#    • Authentication and authorisation issues
#    • Information disclosure
#    • HTTP security header misconfigurations
#    • TLS/SSL issues
#
#  Burp XML structure:
#  <issues burpVersion="..." exportTime="...">
#    <issue>
#      <serialNumber>...</serialNumber>
#      <type>...</type>
#      <name>SQL injection</name>
#      <host ip="10.0.0.1">http://10.0.0.1</host>
#      <path>/login</path>
#      <location>POST /login parameter 'username'</location>
#      <severity>High</severity>
#      <confidence>Certain</confidence>
#      <issueBackground>...</issueBackground>
#      <remediationBackground>...</remediationBackground>
#      <issueDetail>...</issueDetail>
#      <remediationDetail>...</remediationDetail>
#      <requestresponse>
#        <request base64="true">...</request>
#        <response base64="true">...</response>
#      </requestresponse>
#    </issue>
#  </issues>
# =============================================================================

import xml.etree.ElementTree as ET
import base64
import re
import logging

logger = logging.getLogger(__name__)

# Burp severity string → standardised severity
BURP_SEVERITY_MAP = {
    "critical":        "CRITICAL",
    "high":            "HIGH",
    "medium":          "MEDIUM",
    "low":             "LOW",
    "informational":   "INFO",
    "info":            "INFO",
    "information":     "INFO",
}

# Confidence levels — used to annotate findings
BURP_CONFIDENCE_MAP = {
    "certain":   "Certain",
    "firm":      "Firm",
    "tentative": "Tentative",
}


def _decode_field(elem) -> str:
    """
    Burp XML fields may be plain text or base64-encoded (attribute base64="true").
    Safely decode and return the string content.
    """
    if elem is None:
        return ""
    text = elem.text or ""
    if elem.attrib.get("base64") == "true" and text:
        try:
            decoded = base64.b64decode(text).decode("utf-8", errors="replace")
            return decoded
        except Exception:
            return text
    return text.strip()


def _extract_port_from_host(host_text: str) -> tuple[str, int | None]:
    """
    Extract port from a URL or host string like 'http://10.0.0.1:8080'.
    Returns (base_url, port_number).
    """
    # Try to find :port pattern
    match = re.search(r":(\d+)(?:/|$)", host_text)
    if match:
        port = int(match.group(1))
        # Filter out standard http/https ports if they're implicit
        if port in (80, 443, 8080, 8443, 8888):
            return host_text, port
        return host_text, port
    # Infer from scheme
    if host_text.startswith("https"):
        return host_text, 443
    if host_text.startswith("http"):
        return host_text, 80
    return host_text, None


def _clean_html(text: str) -> str:
    """Remove basic HTML tags from Burp's rich text fields."""
    if not text:
        return ""
    clean = re.sub(r"<[^>]+>", " ", text)
    clean = re.sub(r"\s+", " ", clean)
    return clean.strip()


def parse_burp_xml(xml_content: str) -> dict:
    """
    Parse Burp Suite Pro XML export string.

    Parameters
    ----------
    xml_content : str
        Raw XML string from Burp Suite Scanner export

    Returns
    -------
    dict with keys:
        findings  : list of standardised finding dicts
        hosts     : list of host summary dicts
        scan_info : metadata about the scan
        errors    : list of parse error strings
    """
    findings  = []
    hosts_map = {}   # host_url → host summary dict
    errors    = []
    scan_info = {"scanner": "Burp Suite Pro"}

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as exc:
        return {
            "findings":  [],
            "hosts":     [],
            "scan_info": {},
            "errors":    [f"XML parse error: {exc}"]
        }

    # Scan metadata from root attributes
    scan_info["burp_version"] = root.attrib.get("burpVersion", "unknown")
    scan_info["export_time"]  = root.attrib.get("exportTime", "")

    # -----------------------------------------------------------------------
    # Process each <issue>
    # -----------------------------------------------------------------------
    for issue_elem in root.findall("issue"):

        # Basic fields
        issue_name  = _decode_field(issue_elem.find("name"))
        severity_raw = _decode_field(issue_elem.find("severity")).lower()
        confidence   = _decode_field(issue_elem.find("confidence")).lower()
        path         = _decode_field(issue_elem.find("path"))
        location     = _decode_field(issue_elem.find("location"))
        issue_type   = _decode_field(issue_elem.find("type"))

        severity = BURP_SEVERITY_MAP.get(severity_raw, "INFO")
        conf_str = BURP_CONFIDENCE_MAP.get(confidence, confidence.capitalize())

        # Host info
        host_elem = issue_elem.find("host")
        host_url  = ""
        host_ip   = ""
        if host_elem is not None:
            host_url = (host_elem.text or "").strip()
            host_ip  = host_elem.attrib.get("ip", "")

        _, port = _extract_port_from_host(host_url)

        # Detailed description fields (may contain HTML)
        issue_background      = _clean_html(_decode_field(issue_elem.find("issueBackground")))
        remediation_background = _clean_html(_decode_field(issue_elem.find("remediationBackground")))
        issue_detail          = _clean_html(_decode_field(issue_elem.find("issueDetail")))
        remediation_detail    = _clean_html(_decode_field(issue_elem.find("remediationDetail")))

        # Build description: combine background + specific detail
        description_parts = []
        if issue_background:
            description_parts.append(issue_background)
        if issue_detail:
            description_parts.append(f"Instance detail: {issue_detail}")
        description = " ".join(description_parts) or f"Burp Suite identified: {issue_name}"

        # Build solution
        solution_parts = []
        if remediation_background:
            solution_parts.append(remediation_background)
        if remediation_detail:
            solution_parts.append(remediation_detail)
        solution = " ".join(solution_parts)

        # Request/response evidence (first pair only to keep report size manageable)
        evidence_parts = [f"Location: {location}", f"Confidence: {conf_str}"]
        rr_elem = issue_elem.find("requestresponse")
        if rr_elem is not None:
            req_elem  = rr_elem.find("request")
            resp_elem = rr_elem.find("response")
            if req_elem is not None:
                req_text = _decode_field(req_elem)
                if req_text:
                    evidence_parts.append(f"Request (excerpt):\n{req_text[:500]}")
            if resp_elem is not None:
                resp_text = _decode_field(resp_elem)
                if resp_text:
                    evidence_parts.append(f"Response (excerpt):\n{resp_text[:300]}")

        finding = {
            "tool":        "Burp Suite",
            "severity":    severity,
            "title":       f"{issue_name} — {host_url}{path}" if path else issue_name,
            "description": description,
            "solution":    solution,
            "host":        host_ip or host_url,
            "hostname":    host_url,
            "port":        port,
            "protocol":    "tcp",
            "service":     "http/https",
            "evidence":    "\n\n".join(evidence_parts),
            "cvss":        None,   # Burp doesn't provide CVSS scores
            "cve":         None,
            "confidence":  conf_str,
            "path":        path,
            "location":    location,
        }

        findings.append(finding)

        # Track unique hosts
        if host_url not in hosts_map:
            hosts_map[host_url] = {
                "ip":             host_ip,
                "hostname":       host_url,
                "os":             "Web Application",
                "finding_count":  0,
                "severity_counts": {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
            }
        hosts_map[host_url]["finding_count"] += 1
        hosts_map[host_url]["severity_counts"][severity] = \
            hosts_map[host_url]["severity_counts"].get(severity, 0) + 1

    # Sort findings by severity
    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
    findings.sort(key=lambda f: sev_order.get(f["severity"], 5))

    scan_info["host_count"]    = len(hosts_map)
    scan_info["finding_count"] = len(findings)

    logger.info(f"Burp parse: {len(hosts_map)} hosts, {len(findings)} findings")

    return {
        "findings":  findings,
        "hosts":     list(hosts_map.values()),
        "scan_info": scan_info,
        "errors":    errors,
    }
