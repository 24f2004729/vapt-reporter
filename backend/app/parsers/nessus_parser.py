# =============================================================================
#  vapt_reporter / backend / app / parsers / nessus_parser.py
#  ---------------------------------------------------------------------------
#  Nessus .nessus File Parser
#  ---------------------------------------------------------------------------
#  Parses the proprietary .nessus XML format exported from Tenable Nessus.
#
#  Nessus produces the most detailed vulnerability data of the three tools:
#    • CVSS v2 and v3 scores
#    • CVE identifiers
#    • CVSS vector strings
#    • Plugin family classification
#    • Solution/remediation text
#    • See Also links
#
#  .nessus XML structure (simplified):
#  <NessusClientData_v2>
#    <Report name="scan_name">
#      <ReportHost name="10.0.0.1">
#        <HostProperties>
#          <tag name="host-ip">10.0.0.1</tag>
#          <tag name="operating-system">Windows Server 2019</tag>
#        </HostProperties>
#        <ReportItem port="443" svc_name="https" protocol="tcp"
#                    severity="3" pluginID="12345" pluginName="...">
#          <cvss_base_score>9.8</cvss_base_score>
#          <cvss3_base_score>9.1</cvss3_base_score>
#          <cvss_vector>AV:N/AC:L/Au:N/C:C/I:C/A:C</cvss_vector>
#          <cve>CVE-2021-44228</cve>
#          <description>...</description>
#          <solution>...</solution>
#          <synopsis>...</synopsis>
#          <see_also>https://...</see_also>
#          <plugin_output>...</plugin_output>
#        </ReportItem>
#      </ReportHost>
#    </Report>
#  </NessusClientData_v2>
#
#  Nessus severity levels:
#    0 = Info, 1 = Low, 2 = Medium, 3 = High, 4 = Critical
# =============================================================================

import xml.etree.ElementTree as ET
import logging

logger = logging.getLogger(__name__)

# Nessus integer severity → string mapping
NESSUS_SEVERITY = {
    "0": "INFO",
    "1": "LOW",
    "2": "MEDIUM",
    "3": "HIGH",
    "4": "CRITICAL",
}


def _get_tag(host_elem, tag_name: str) -> str:
    """Extract a <tag name="..."> value from <HostProperties>."""
    props = host_elem.find("HostProperties")
    if props is None:
        return ""
    for tag in props.findall("tag"):
        if tag.attrib.get("name") == tag_name:
            return tag.text or ""
    return ""


def _text(elem, tag: str) -> str:
    """Safely get text from a child element."""
    child = elem.find(tag)
    return (child.text or "").strip() if child is not None else ""


def parse_nessus_xml(xml_content: str) -> dict:
    """
    Parse a .nessus XML string and return structured findings + host summary.

    Parameters
    ----------
    xml_content : str
        Raw XML content of the .nessus file

    Returns
    -------
    dict with keys:
        findings  : list of standardised finding dicts
        hosts     : list of host summary dicts
        scan_info : metadata about the scan
        errors    : list of parse error strings
    """
    findings  = []
    hosts     = []
    errors    = []
    scan_info = {"scanner": "Nessus"}

    try:
        root = ET.fromstring(xml_content)
    except ET.ParseError as exc:
        return {
            "findings":  [],
            "hosts":     [],
            "scan_info": {},
            "errors":    [f"XML parse error: {exc}"]
        }

    # -----------------------------------------------------------------------
    # Nessus wraps everything in a <Report> element
    # -----------------------------------------------------------------------
    report = root.find("Report")
    if report is None:
        # Some exports have NessusClientData_v2 → Policy → Report structure
        report = root
    scan_info["scan_name"] = report.attrib.get("name", "Nessus Scan")

    # -----------------------------------------------------------------------
    # Process each <ReportHost> (one per scanned IP)
    # -----------------------------------------------------------------------
    for host_elem in report.findall("ReportHost"):
        host_name = host_elem.attrib.get("name", "")
        host_ip   = _get_tag(host_elem, "host-ip") or host_name
        os_name   = _get_tag(host_elem, "operating-system") or "Unknown"
        fqdn      = _get_tag(host_elem, "host-fqdn") or ""

        host_findings = []

        # -------------------------------------------------------------------
        # Process each <ReportItem> (one vulnerability per item)
        # -------------------------------------------------------------------
        for item in host_elem.findall("ReportItem"):
            port       = int(item.attrib.get("port", 0))
            protocol   = item.attrib.get("protocol", "tcp")
            svc_name   = item.attrib.get("svc_name", "")
            severity_n = item.attrib.get("severity", "0")
            plugin_id  = item.attrib.get("pluginID", "")
            plugin_name = item.attrib.get("pluginName", "")

            severity_str = NESSUS_SEVERITY.get(severity_n, "INFO")

            # Skip pure informational findings unless you want them
            # (uncomment to include INFO findings)
            # if severity_str == "INFO":
            #     continue

            # Extract detailed vulnerability data
            synopsis      = _text(item, "synopsis")
            description   = _text(item, "description")
            solution      = _text(item, "solution")
            see_also      = _text(item, "see_also")
            plugin_output = _text(item, "plugin_output")
            cvss2_score   = _text(item, "cvss_base_score")
            cvss3_score   = _text(item, "cvss3_base_score")
            cvss_vector   = _text(item, "cvss_vector")
            cvss3_vector  = _text(item, "cvss3_vector")
            risk_factor   = _text(item, "risk_factor")

            # CVE identifiers — there may be multiple
            cve_list = [c.text for c in item.findall("cve") if c.text]
            cve_str  = ", ".join(cve_list) if cve_list else None

            # BID, XREF for additional cross-references
            xrefs = [x.text for x in item.findall("xref") if x.text]

            # Use CVSS3 score preferentially, fall back to CVSS2
            cvss_score = cvss3_score or cvss2_score or None
            try:
                cvss_score = float(cvss_score) if cvss_score else None
            except ValueError:
                cvss_score = None

            # Build evidence string
            evidence_parts = []
            if plugin_output:
                evidence_parts.append(f"Plugin Output:\n{plugin_output[:800]}")
            if cvss3_score:
                evidence_parts.append(f"CVSSv3 Score: {cvss3_score}")
            if cvss_vector or cvss3_vector:
                evidence_parts.append(f"CVSS Vector: {cvss3_vector or cvss_vector}")
            if cve_list:
                evidence_parts.append(f"CVE(s): {', '.join(cve_list)}")
            if see_also:
                evidence_parts.append(f"References:\n{see_also[:300]}")

            finding = {
                "tool":        "Nessus",
                "severity":    severity_str,
                "title":       plugin_name or f"Plugin {plugin_id}",
                "description": description or synopsis or f"Vulnerability detected by Nessus plugin {plugin_id}.",
                "solution":    solution,
                "host":        host_ip,
                "hostname":    fqdn or host_name,
                "port":        port if port > 0 else None,
                "protocol":    protocol,
                "service":     svc_name,
                "evidence":    "\n\n".join(evidence_parts),
                "cvss":        cvss_score,
                "cve":         cve_str,
                "plugin_id":   plugin_id,
                "xrefs":       xrefs,
            }

            host_findings.append(finding)
            findings.append(finding)

        # Severity breakdown for this host
        sev_counts = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0, "INFO": 0}
        for f in host_findings:
            sev_counts[f["severity"]] = sev_counts.get(f["severity"], 0) + 1

        hosts.append({
            "ip":             host_ip,
            "hostname":       fqdn or host_name,
            "os":             os_name,
            "finding_count":  len(host_findings),
            "severity_counts": sev_counts,
        })

    scan_info["host_count"]    = len(hosts)
    scan_info["finding_count"] = len(findings)

    # Sort findings by severity (Critical first)
    sev_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "INFO": 4}
    findings.sort(key=lambda f: sev_order.get(f["severity"], 5))

    logger.info(f"Nessus parse: {len(hosts)} hosts, {len(findings)} findings")

    return {
        "findings":  findings,
        "hosts":     hosts,
        "scan_info": scan_info,
        "errors":    errors,
    }
