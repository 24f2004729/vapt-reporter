# =============================================================================
#  vapt_reporter / backend / app / parsers / nmap_parser.py
#  ---------------------------------------------------------------------------
#  Nmap XML Output Parser
#  ---------------------------------------------------------------------------
#  Parses the XML output from:
#      nmap -sV -sC -O --script vuln -oX scan.xml <target>
#
#  Extracts:
#    • Per-host information (IP, hostname, OS, status)
#    • Open ports with service name, version, and product
#    • NSE script output (vulnerability scan results)
#    • Converts raw findings into standardised Finding dicts
#
#  Nmap XML structure (simplified):
#  <nmaprun>
#    <host>
#      <address addr="10.0.0.1" addrtype="ipv4"/>
#      <hostnames><hostname name="router.local"/></hostnames>
#      <os><osmatch name="Linux 4.x" accuracy="95"/></os>
#      <ports>
#        <port protocol="tcp" portid="80">
#          <state state="open"/>
#          <service name="http" product="Apache" version="2.4.49"/>
#          <script id="http-vuln-cve2021-41773" output="..."/>
#        </port>
#      </ports>
#    </host>
#  </nmaprun>
# =============================================================================

import xml.etree.ElementTree as ET
from typing import Optional
import logging

logger = logging.getLogger(__name__)


# =============================================================================
#  Severity inference from NSE script ID / output
# =============================================================================

# Known CVE/script → severity mappings
_SCRIPT_SEVERITY = {
    "smb-vuln-ms17-010":      "CRITICAL",   # EternalBlue
    "smb-vuln-ms08-067":      "CRITICAL",
    "http-vuln-cve2021-41773": "CRITICAL",  # Apache Path Traversal
    "http-vuln-cve2017-5638":  "CRITICAL",  # Apache Struts
    "ssl-heartbleed":          "CRITICAL",  # Heartbleed
    "ftp-anon":                "HIGH",      # Anonymous FTP login
    "http-shellshock":         "CRITICAL",
    "smb-vuln-ms10-054":       "HIGH",
    "smtp-open-relay":         "MEDIUM",
    "ssl-poodle":              "MEDIUM",
    "ssl-drown":               "HIGH",
    "rdp-vuln-ms12-020":       "HIGH",
    "http-csrf":               "MEDIUM",
    "http-dombased-xss":       "MEDIUM",
    "http-stored-xss":         "HIGH",
    "dns-recursion":           "LOW",
    "snmp-info":               "MEDIUM",
    "ssh-weakalgos":           "LOW",
}

# Ports that are inherently high-risk when open
_RISKY_PORTS = {
    21:   ("FTP Open",                "MEDIUM"),
    22:   ("SSH Exposed",             "LOW"),
    23:   ("Telnet Open",             "HIGH"),
    25:   ("SMTP Open",               "LOW"),
    53:   ("DNS Open",                "LOW"),
    80:   ("HTTP (Unencrypted)",      "INFO"),
    110:  ("POP3 Open",               "LOW"),
    135:  ("RPC Open",                "MEDIUM"),
    139:  ("NetBIOS Open",            "MEDIUM"),
    143:  ("IMAP Open",               "LOW"),
    443:  ("HTTPS Open",              "INFO"),
    445:  ("SMB Open",                "HIGH"),
    1433: ("MSSQL Exposed",           "HIGH"),
    1521: ("Oracle DB Exposed",       "HIGH"),
    3306: ("MySQL Exposed",           "HIGH"),
    3389: ("RDP Exposed",             "HIGH"),
    5432: ("PostgreSQL Exposed",      "HIGH"),
    5900: ("VNC Exposed",             "HIGH"),
    6379: ("Redis Exposed",           "CRITICAL"),
    8080: ("HTTP Alt Port Open",      "LOW"),
    8443: ("HTTPS Alt Port Open",     "INFO"),
    27017:("MongoDB Exposed",         "CRITICAL"),
}


def _infer_severity(script_id: str, output: str) -> str:
    """
    Infer severity from NSE script ID.
    Falls back to keyword matching in output if script ID not in map.
    """
    # Direct script ID lookup
    for key, sev in _SCRIPT_SEVERITY.items():
        if key in script_id.lower():
            return sev

    # Keyword matching in script output
    output_lower = output.lower()
    if any(k in output_lower for k in ["critical", "remote code execution", "rce", "unauthenticated"]):
        return "CRITICAL"
    if any(k in output_lower for k in ["high", "privilege escalation", "authentication bypass"]):
        return "HIGH"
    if any(k in output_lower for k in ["medium", "information disclosure", "misconfiguration"]):
        return "MEDIUM"
    if "vulnerable" in output_lower:
        return "HIGH"   # assume HIGH if marked vulnerable but no specific keyword

    return "LOW"


def _build_finding(
    host_ip:     str,
    host_name:   str,
    port:        Optional[int],
    protocol:    Optional[str],
    service:     Optional[str],
    title:       str,
    description: str,
    severity:    str,
    evidence:    str = "",
    tool:        str = "Nmap"
) -> dict:
    """
    Build a standardised finding dict.
    All parsers produce dicts in this same format so the frontend and
    PDF generator can process findings from any tool identically.
    """
    return {
        "tool":        tool,
        "severity":    severity,
        "title":       title,
        "description": description,
        "host":        host_ip,
        "hostname":    host_name,
        "port":        port,
        "protocol":    protocol,
        "service":     service or "",
        "evidence":    evidence,
        "cvss":        None,   # Nmap doesn't provide CVSS — Nessus does
        "cve":         None,
    }


# =============================================================================
#  Public parse function
# =============================================================================

def parse_nmap_xml(xml_content: str) -> dict:
    """
    Parse Nmap XML string and return structured findings + host summary.

    Parameters
    ----------
    xml_content : str
        Raw XML string from nmap -oX output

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
    scan_info = {}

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
    # Extract scan metadata from <nmaprun> attributes
    # -----------------------------------------------------------------------
    scan_info = {
        "scanner":    "Nmap",
        "version":    root.attrib.get("version", "unknown"),
        "args":       root.attrib.get("args", ""),
        "start_time": root.attrib.get("startstr", ""),
        "host_count": 0,
    }

    # -----------------------------------------------------------------------
    # Process each <host> element
    # -----------------------------------------------------------------------
    for host_elem in root.findall("host"):

        # Skip hosts that are down
        status = host_elem.find("status")
        if status is not None and status.attrib.get("state") != "up":
            continue

        # IP address
        host_ip   = ""
        host_name = ""
        for addr in host_elem.findall("address"):
            if addr.attrib.get("addrtype") in ("ipv4", "ipv6"):
                host_ip = addr.attrib.get("addr", "")
                break

        # Hostname
        hostnames_elem = host_elem.find("hostnames")
        if hostnames_elem is not None:
            hn = hostnames_elem.find("hostname")
            if hn is not None:
                host_name = hn.attrib.get("name", "")

        # OS detection
        os_name = "Unknown"
        os_elem = host_elem.find("os")
        if os_elem is not None:
            best_match = os_elem.find("osmatch")
            if best_match is not None:
                os_name  = best_match.attrib.get("name", "Unknown")
                os_acc   = best_match.attrib.get("accuracy", "0")

        open_ports = []

        # -------------------------------------------------------------------
        # Process each <port> element
        # -------------------------------------------------------------------
        ports_elem = host_elem.find("ports")
        if ports_elem is not None:
            for port_elem in ports_elem.findall("port"):

                port_id  = int(port_elem.attrib.get("portid", 0))
                protocol = port_elem.attrib.get("protocol", "tcp")

                # Only care about open ports
                state_elem = port_elem.find("state")
                if state_elem is None or state_elem.attrib.get("state") != "open":
                    continue

                # Service info
                svc_elem  = port_elem.find("service")
                svc_name  = ""
                svc_prod  = ""
                svc_ver   = ""
                if svc_elem is not None:
                    svc_name = svc_elem.attrib.get("name", "")
                    svc_prod = svc_elem.attrib.get("product", "")
                    svc_ver  = svc_elem.attrib.get("version", "")

                service_str = " ".join(filter(None, [svc_prod, svc_ver])) or svc_name

                open_ports.append({
                    "port":     port_id,
                    "protocol": protocol,
                    "service":  svc_name,
                    "product":  svc_prod,
                    "version":  svc_ver,
                })

                # Add a finding for risky open ports
                if port_id in _RISKY_PORTS:
                    risk_title, risk_sev = _RISKY_PORTS[port_id]
                    findings.append(_build_finding(
                        host_ip     = host_ip,
                        host_name   = host_name,
                        port        = port_id,
                        protocol    = protocol,
                        service     = svc_name,
                        title       = f"{risk_title} on {host_ip}:{port_id}",
                        description = (
                            f"Port {port_id}/{protocol} ({svc_name}) is open on {host_ip}. "
                            f"Service identified as: {service_str or 'unknown'}. "
                            f"Open {svc_name.upper()} ports may expose the system to "
                            f"brute force, exploitation of known vulnerabilities, or "
                            f"unauthorised access."
                        ),
                        severity    = risk_sev,
                        evidence    = f"nmap: {host_ip}:{port_id}/{protocol} open  {svc_name}  {service_str}",
                    ))

                # ---------------------------------------------------------------
                # Process NSE <script> elements on this port
                # ---------------------------------------------------------------
                for script_elem in port_elem.findall("script"):
                    script_id  = script_elem.attrib.get("id", "")
                    script_out = script_elem.attrib.get("output", "")

                    # Skip informational scripts with no vulnerability output
                    if not script_out or len(script_out) < 10:
                        continue

                    severity = _infer_severity(script_id, script_out)

                    # Extract CVE if present in script ID
                    cve = None
                    if "cve" in script_id.lower():
                        parts = script_id.upper().split("CVE")
                        if len(parts) > 1:
                            cve = "CVE" + parts[1].replace("-", "-", 1)

                    finding = _build_finding(
                        host_ip     = host_ip,
                        host_name   = host_name,
                        port        = port_id,
                        protocol    = protocol,
                        service     = svc_name,
                        title       = f"[{script_id}] on {host_ip}:{port_id}",
                        description = (
                            f"Nmap NSE script '{script_id}' flagged a potential vulnerability "
                            f"on {host_ip} port {port_id}/{protocol} ({svc_name}). "
                            f"Script output indicates: {script_out[:300]}"
                        ),
                        severity    = severity,
                        evidence    = f"Script: {script_id}\nOutput:\n{script_out[:1000]}",
                    )
                    finding["cve"] = cve
                    findings.append(finding)

        # Host summary
        hosts.append({
            "ip":         host_ip,
            "hostname":   host_name,
            "os":         os_name,
            "open_ports": open_ports,
            "port_count": len(open_ports),
        })

    scan_info["host_count"] = len(hosts)

    # Deduplicate identical findings (same title + host)
    seen     = set()
    unique   = []
    for f in findings:
        key = (f["title"], f["host"])
        if key not in seen:
            seen.add(key)
            unique.append(f)

    logger.info(f"Nmap parse: {len(hosts)} hosts, {len(unique)} findings")

    return {
        "findings":  unique,
        "hosts":     hosts,
        "scan_info": scan_info,
        "errors":    errors,
    }
