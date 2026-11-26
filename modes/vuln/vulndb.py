"""Vuln Management - the vulnerability database the scanner uses, plus an exact CVSS v3.1 base-score calculator.

Real, well-known CVEs (with their CISA KEV status) and common scanner configuration findings, written the way Nessus /
OpenVAS / Qualys report them. Every score is CALCULATED from its CVSS vector by cvss31() - one source of truth.

A vulnerability's 'when' is a list of conditions that must ALL be true on an asset:
  ("sw", product, "<", version)   installed product older than version      ("sw==", product, version)
  ("os", [families])              OS family is one of these                 ("patch<", "YYYY-MM")  OS updates older than that month
  ("flag", name)                  a risky setting is present                ("role", name)          the asset has that role
  ("eol",)                        the OS is past end of support
'fix' = the remediation actions that remove it; 'mitig' = compensating controls that lower its risk without removing it.
"""
import math
import re

# ------------------------------------------------------------------ CVSS v3.1 (FIRST specification, base metrics)
W = {"AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2}, "AC": {"L": 0.77, "H": 0.44}, "UI": {"N": 0.85, "R": 0.62},
     "CIA": {"H": 0.56, "L": 0.22, "N": 0.0}}
METRICS = {"AV": ("Attack Vector", {"N": "Network", "A": "Adjacent", "L": "Local", "P": "Physical"}),
           "AC": ("Attack Complexity", {"L": "Low", "H": "High"}),
           "PR": ("Privileges Required", {"N": "None", "L": "Low", "H": "High"}),
           "UI": ("User Interaction", {"N": "None", "R": "Required"}),
           "S": ("Scope", {"U": "Unchanged", "C": "Changed"}),
           "C": ("Confidentiality", {"H": "High", "L": "Low", "N": "None"}),
           "I": ("Integrity", {"H": "High", "L": "Low", "N": "None"}),
           "A": ("Availability", {"H": "High", "L": "Low", "N": "None"})}


def roundup(x):
    i = int(round(x * 100000))
    return i / 100000.0 if i % 10000 == 0 else (math.floor(i / 10000) + 1) / 10.0


def parse_vector(vec):
    vec = str(vec).strip()
    if vec.startswith("CVSS:3.1/") or vec.startswith("CVSS:3.0/"):
        vec = vec[9:]
    m = dict(p.split(":", 1) for p in vec.split("/") if ":" in p)
    for k, (name, opts) in METRICS.items():
        if m.get(k) not in opts:
            raise ValueError(f"Bad or missing {k} ({name}) in the vector.")
    return m


def cvss31(vec):
    m = parse_vector(vec)
    changed = m["S"] == "C"
    pr = {"N": 0.85, "L": 0.68 if changed else 0.62, "H": 0.5 if changed else 0.27}[m["PR"]]
    iss = 1 - (1 - W["CIA"][m["C"]]) * (1 - W["CIA"][m["I"]]) * (1 - W["CIA"][m["A"]])
    impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if changed else 6.42 * iss
    expl = 8.22 * W["AV"][m["AV"]] * W["AC"][m["AC"]] * pr * W["UI"][m["UI"]]
    if impact <= 0:
        return 0.0
    return roundup(min(1.08 * (impact + expl), 10)) if changed else roundup(min(impact + expl, 10))


def severity(score):
    if score == 0:
        return "Info"
    if score < 4:
        return "Low"
    if score < 7:
        return "Medium"
    if score < 9:
        return "High"
    return "Critical"


def vkey(v):
    """'2.4.49' -> (2,4,49); '9.8p1' -> (9,8,1); '17.9.4a' -> (17,9,4,1); '2016-CU19' -> (2016,19)"""
    parts = re.findall(r"\d+|[a-z]", str(v).lower())
    return tuple(int(p) if p.isdigit() else ord(p) - 96 for p in parts)


# ------------------------------------------------------------------ the vulnerabilities
VULNS = []


def V(vid, title, vector, when, fix, desc, solution, cves=(), kev=False, exploit="None known", remote=True, banner=False, web=False,
      mitig=(), cwe="", plugin=None, product=""):
    score = cvss31(vector) if vector else 0.0
    VULNS.append({"id": vid, "title": title, "cves": list(cves), "vector": f"CVSS:3.1/{vector}" if vector else "", "cvss": score, "sev": severity(score),
                  "kev": kev, "exploit": "Exploited in the wild (CISA KEV)" if kev else exploit, "when": when, "fix": list(fix), "mitig": list(mitig),
                  "remote": remote, "banner": banner, "web": web, "desc": desc, "solution": solution, "cwe": cwe, "plugin": plugin or (100000 + len(VULNS) * 137),
                  "product": product})


# --- application / appliance CVEs
V("log4shell", "Apache Log4j 2.x < 2.17.1 Remote Code Execution (Log4Shell)", "AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
  [("sw", "log4j", "<", "2.17.1")], ["upgrade:log4j"], cves=["CVE-2021-44228", "CVE-2021-45046"], kev=True, web=True, remote=True, mitig=["waf"], product="Apache Log4j",
  desc="Log4j's JNDI lookup feature lets an attacker who can get a string like ${jndi:ldap://evil/a} into ANY logged field (a username, a header, a search box) make the server load and run their code. No login needed.",
  solution="Upgrade Log4j to 2.17.1 or later (here: install the application vendor's patched release, which bundles it). A WAF rule blocking ${jndi: patterns is only a temporary virtual patch.",
  cwe="CWE-502 / CWE-917")
V("spring4shell", "Spring Framework < 5.3.18 Remote Code Execution (Spring4Shell)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "spring", "<", "5.3.18")], ["upgrade:spring"], cves=["CVE-2022-22965"], kev=True, remote=False, mitig=["waf"], product="VMware Spring Framework",
  desc="Data binding in Spring MVC on JDK 9+ lets a crafted request write a malicious file (a web shell) to the server.",
  solution="Upgrade Spring Framework to 5.3.18+ (vendor application update).", cwe="CWE-94")
V("fortios_vpn", "Fortinet FortiOS SSL-VPN Path Traversal - credential disclosure", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "fortios", "<", "6.0.5")], ["upgrade:fortios"], cves=["CVE-2018-13379"], kev=True, banner=True, mitig=["acl"], product="Fortinet FortiOS",
  desc="An unauthenticated request with ../ in the SSL-VPN web portal path reads the session file - which contains VPN users' plaintext usernames and passwords. Huge lists of stolen credentials from this bug have been published.",
  solution="Upgrade FortiOS (6.0.5+ / 6.4.x). Then reset ALL VPN users' passwords - assume they were stolen - and enforce MFA on the VPN.", cwe="CWE-22")
V("moveit", "Progress MOVEit Transfer SQL Injection (CVE-2023-34362)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "moveit", "<", "2023.0.1")], ["upgrade:moveit"], cves=["CVE-2023-34362"], kev=True, web=True, mitig=["acl", "waf"], product="Progress MOVEit Transfer",
  desc="SQL injection in the MOVEit Transfer web app lets an unauthenticated attacker read and modify the database and deploy a web shell. Mass-exploited by the Cl0p group in 2023 to steal files from thousands of organisations.",
  solution="Apply the vendor patch (2023.0.1+). Check for the known web shell (human2.aspx) and unexpected admin accounts - patching doesn't remove an attacker already in.", cwe="CWE-89")
V("proxylogon", "Microsoft Exchange Server SSRF / RCE (ProxyLogon)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "exchange", "<", "2021.3")], ["upgrade:exchange"], cves=["CVE-2021-26855", "CVE-2021-27065"], kev=True, banner=True, mitig=["acl"], product="Microsoft Exchange Server",
  desc="A server-side request forgery in Exchange's web front end lets an unauthenticated attacker authenticate as the server, then write a web shell. Exploited by multiple groups within days of release.",
  solution="Install the March 2021 Exchange Security Update (on a supported CU). Then hunt for web shells in the OWA/ECP folders.", cwe="CWE-918")
V("apache_41773", "Apache HTTP Server 2.4.49 Path Traversal", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N",
  [("sw==", "apache", "2.4.49")], ["upgrade:apache", "os_update"], cves=["CVE-2021-41773"], kev=True, banner=True, web=True, mitig=["waf"], product="Apache HTTP Server",
  desc="A path normalisation bug in exactly version 2.4.49 lets requests like /cgi-bin/.%2e/.%2e/etc/passwd read files outside the web root - and run commands if CGI is enabled.",
  solution="Upgrade Apache httpd to 2.4.51 or later (2.4.50's fix was incomplete).", cwe="CWE-22")
V("apache_old", "Apache HTTP Server 2.4.x < 2.4.52 Multiple Vulnerabilities (mod_lua)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "apache", "<", "2.4.52")], ["upgrade:apache", "os_update"], cves=["CVE-2021-44790"], banner=True, exploit="Public proof-of-concept", product="Apache HTTP Server",
  desc="A buffer overflow in mod_lua's multipart parser. Detected by reading the version from the Server: response header.",
  solution="Upgrade httpd to 2.4.52+, or install your Linux distribution's patched httpd package.", cwe="CWE-787")
V("confluence", "Atlassian Confluence OGNL Injection RCE", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "confluence", "<", "7.13.7")], ["upgrade:confluence"], cves=["CVE-2022-26134"], kev=True, banner=True, web=True, mitig=["acl", "waf"], product="Atlassian Confluence",
  desc="An OGNL expression in the request URL is evaluated by the server - unauthenticated remote code execution.",
  solution="Upgrade Confluence to a fixed release (7.13.7+ on this branch).", cwe="CWE-917")
V("ios_xe_webui", "Cisco IOS XE Web UI Privilege Escalation", "AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
  [("flag", "ios_webui"), ("sw", "iosxe", "<", "17.9.4a")], ["config:ios_webui", "upgrade:iosxe"], cves=["CVE-2023-20198"], kev=True, mitig=["acl"], product="Cisco IOS XE",
  desc="The device's web management interface lets an unauthenticated attacker create a privilege-15 (full admin) account. Tens of thousands of devices were implanted in October 2023.",
  solution="Disable the HTTP/HTTPS server feature (no ip http server / no ip http secure-server) and upgrade IOS XE. Check for unknown local users.", cwe="CWE-420")
V("heartbleed", "OpenSSL Heartbeat Information Disclosure (Heartbleed)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N",
  [("sw", "openssl", "<", "1.0.1g"), ("sw", "openssl", ">", "1.0.0z")], ["upgrade:openssl", "os_update"], cves=["CVE-2014-0160"], kev=True, banner=False,
  mitig=["acl"], product="OpenSSL",
  desc="A missing bounds check in the TLS heartbeat extension leaks up to 64 KB of server memory per request - private keys, passwords, session cookies.",
  solution="Upgrade OpenSSL (firmware update on appliances). Then replace the TLS certificate and key - assume they leaked.", cwe="CWE-125")
V("regresshion", "OpenSSH < 9.8p1 Signal Handler Race RCE (regreSSHion)", "AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "openssh", "<", "9.8p1"), ("sw", "openssh", ">", "8.4p9")], ["upgrade:openssh", "os_update"], cves=["CVE-2024-6387"], banner=True, exploit="Public proof-of-concept",
  mitig=["acl"], product="OpenBSD OpenSSH",
  desc="A race condition in sshd's SIGALRM handler on glibc Linux can let an unauthenticated attacker run code as root. Hard to exploit (hours of attempts), but devastating.",
  solution="Install the distribution's patched openssh-server package (many distros backported the fix without changing the version number), or upgrade to 9.8p1+.", cwe="CWE-364")
V("jquery", "jQuery < 3.5.0 Multiple Cross-Site Scripting", "AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N",
  [("sw", "jquery", "<", "3.5.0")], ["upgrade:jquery"], cves=["CVE-2020-11022"], web=True, remote=False, exploit="Public proof-of-concept", product="jQuery",
  desc="Passing untrusted HTML to jQuery's DOM methods can run attacker script even after sanitising. Found by the web application scan in a page's included scripts.",
  solution="Upgrade the site's bundled jQuery to 3.5.0+ (a web content change, usually by the web team).", cwe="CWE-79")
V("chrome", "Google Chrome < 131 Multiple Vulnerabilities", "AV:N/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H",
  [("sw", "chrome", "<", "131")], ["upgrade:chrome"], remote=False, exploit="Public proof-of-concept", product="Google Chrome",
  desc="Several memory-safety bugs fixed in Chrome 131. A user visiting a malicious page could have code run in the browser.",
  solution="Update Chrome (managed update / restart the browser so the pending update applies).", cwe="CWE-416")
V("jenkins", "Jenkins Script Console Accessible Without Authentication", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("flag", "jenkins_noauth")], ["config:jenkins_noauth", "decommission"], web=True, exploit="Trivially exploitable", mitig=["acl"], product="Jenkins",
  desc="Jenkins' /script console runs any Groovy code on the server. With security disabled, anyone who can reach it owns the server - and every credential stored in Jenkins.",
  solution="Enable authentication (or shut the server down if nobody owns it), then rotate every secret stored in it.", cwe="CWE-306")

# --- Windows
V("zerologon", "Microsoft Netlogon Elevation of Privilege (Zerologon)", "AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
  [("role", "dc"), ("patch<", "2020-08")], ["os_update"], cves=["CVE-2020-1472"], kev=True, product="Microsoft Windows Server",
  desc="A flaw in Netlogon's cryptography lets anyone on the network set a domain controller's machine password to empty - and take over the whole domain in seconds.",
  solution="Install the August 2020 (or later) cumulative update on every domain controller and enable enforcement mode.", cwe="CWE-330")
V("printnightmare", "Windows Print Spooler Remote Code Execution (PrintNightmare)", "AV:N/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H",
  [("os", ["win"]), ("patch<", "2021-07"), ("flag", "spooler")], ["os_update", "config:spooler"], cves=["CVE-2021-34527"], kev=True, remote=False, product="Microsoft Windows",
  desc="Any domain user can make the Print Spooler load a malicious driver and run code as SYSTEM. On a domain controller that's domain takeover.",
  solution="Install the July 2021+ update. Servers that don't print - especially domain controllers - should have the Print Spooler service disabled.", cwe="CWE-269")
V("ms17_010", "MS17-010: SMBv1 Remote Code Execution (EternalBlue)", "AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("os", ["win"]), ("patch<", "2017-03"), ("flag", "smbv1")], ["os_update", "config:smbv1"], cves=["CVE-2017-0144"], kev=True, product="Microsoft Windows",
  desc="A bug in SMB version 1 lets an unauthenticated attacker run code as SYSTEM. Used by WannaCry and NotPetya to spread worm-style.",
  solution="Install MS17-010 (any 2017-03+ update) AND disable SMBv1.", cwe="CWE-20")
V("bluekeep", "Remote Desktop Services RCE (BlueKeep)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("os", ["win7", "win2008"]), ("patch<", "2019-05"), ("flag", "rdp")], ["os_update", "config:rdp"], cves=["CVE-2019-0708"], kev=True, mitig=["acl", "isolate"],
  product="Microsoft Windows",
  desc="Pre-authentication RDP bug in Windows 7 / Server 2008 - wormable remote code execution as SYSTEM.",
  solution="Install the May 2019 update (Microsoft released it even for out-of-support versions), enable Network Level Authentication, block RDP at the network edge.", cwe="CWE-416")
V("hivenightmare", "Windows SAM Database ACL Elevation of Privilege (HiveNightmare)", "AV:L/AC:L/PR:L/UI:N/S:U/C:H/I:H/A:H",
  [("os", ["win10", "win11"]), ("patch<", "2021-08")], ["os_update"], cves=["CVE-2021-36934"], kev=True, remote=False, product="Microsoft Windows",
  desc="Ordinary users could read the SAM/SYSTEM registry hives through shadow copies - local password hashes - and become admin.",
  solution="Install the August 2021+ update and delete old shadow copies.", cwe="CWE-732")
V("follina", "Microsoft MSDT Remote Code Execution (Follina)", "AV:L/AC:L/PR:N/UI:R/S:U/C:H/I:H/A:H",
  [("os", ["win10", "win11", "win2016", "win2019"]), ("patch<", "2022-06")], ["os_update"], cves=["CVE-2022-30190"], kev=True, remote=False, product="Microsoft Windows",
  desc="Opening (or previewing) a malicious Word document could launch the troubleshooting tool and run attacker commands.",
  solution="Install the June 2022+ update.", cwe="CWE-610")
V("outlook_23397", "Microsoft Outlook Elevation of Privilege (NTLM leak)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H",
  [("sw", "office", "<", "2023.3")], ["upgrade:office"], cves=["CVE-2023-23397"], kev=True, remote=False, product="Microsoft Office / Outlook",
  desc="A crafted meeting reminder makes Outlook connect to an attacker's server and send the user's NTLM hash - with no click at all.",
  solution="Install the March 2023+ Office update. Block outbound SMB (TCP 445) at the firewall.", cwe="CWE-294")
V("win_eol", "Microsoft Windows Unsupported Version Detection", "AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H",
  [("eol",)], ["replace_os", "decommission"], mitig=["isolate", "acl"], product="Microsoft Windows",
  desc="This Windows version no longer receives security updates. Every new vulnerability found from now on will stay unfixed forever.",
  solution="Upgrade/replace the operating system. If the business can't yet (vendor-locked software), isolate the system, restrict access to what it needs, and track a time-limited risk exception with a replacement plan.",
  cwe="CWE-1104")

# --- configuration findings (no CVE - but real scanner findings)
V("smb_signing", "SMB Signing not required", "AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N", [("flag", "smb_nosign")], ["config:smb_nosign"], plugin=57608,
  desc="The server accepts unsigned SMB, so an attacker on the network can relay captured authentication (NTLM relay) to it.",
  solution="Require SMB signing via Group Policy ('Microsoft network server: Digitally sign communications (always)').")
V("smbv1", "Microsoft Windows SMBv1 enabled", "AV:N/AC:H/PR:N/UI:N/S:U/C:H/I:N/A:N", [("flag", "smbv1")], ["config:smbv1"],
  desc="SMB version 1 is a 30-year-old protocol with no modern protections - the protocol EternalBlue abused.",
  solution="Disable SMBv1 (Remove-WindowsFeature FS-SMB1 / Set-SmbServerConfiguration -EnableSMB1Protocol $false). Check first that no old device still needs it.")
V("tls_old", "TLS Version 1.0 / 1.1 Protocol Detection", "AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N", [("flag", "tls10")], ["config:tls10"], plugin=104743,
  desc="The service still accepts TLS 1.0/1.1, which are deprecated and have known cryptographic weaknesses.",
  solution="Disable TLS 1.0 and 1.1; allow TLS 1.2+ only. Check with the business that no old client still needs them.")
V("sweet32", "SSL Medium Strength Cipher Suites Supported (SWEET32)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N", [("flag", "3des")], ["config:3des"],
  cves=["CVE-2016-2183"], plugin=42873,
  desc="64-bit block ciphers like 3DES are allowed; long sessions can be decrypted by a birthday attack.",
  solution="Remove 3DES and other 64-bit block ciphers from the TLS configuration.")
V("cert_expired", "SSL Certificate Expiry", "AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:L/A:N", [("flag", "cert_expired")], ["config:cert_expired"], plugin=15901,
  desc="The TLS certificate has expired. Users get browser warnings - and learn to click through them, which trains them to accept real attacks.",
  solution="Renew and install a new certificate; put renewal dates on a calendar or automate it (ACME).")
V("self_signed", "SSL Certificate Cannot Be Trusted", "AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N", [("flag", "self_signed")], ["config:self_signed"], plugin=51192,
  desc="The certificate isn't signed by a trusted CA (self-signed), so clients can't tell the real server from an impostor.",
  solution="Issue a certificate from the internal CA (internal systems) or a public CA (internet-facing).")
V("default_creds", "Web Management Interface Default Credentials (admin/admin)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H", [("flag", "default_creds")],
  ["config:default_creds"], exploit="Trivially exploitable", mitig=["acl", "isolate"],
  desc="The device's admin interface accepts the factory default username and password.",
  solution="Change the admin password (to a unique one from the password vault) and restrict the management interface to the admin network.", cwe="CWE-1392")
V("snmp_public", "SNMP Agent Default Community Name (public)", "AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:N/A:N", [("flag", "snmp_public")], ["config:snmp_public"], plugin=41028,
  desc="SNMP answers to the community string 'public' - anyone can read the device's configuration, interfaces and sometimes write to it.",
  solution="Change the community string, restrict SNMP to the monitoring server, or move to SNMPv3 with authentication.", cwe="CWE-1392")
V("telnet", "Unencrypted Telnet Server", "AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:N", [("flag", "telnet")], ["config:telnet"], plugin=42263,
  desc="Telnet sends everything - including the admin password - in clear text.",
  solution="Disable Telnet and use SSH for management.", cwe="CWE-319")
V("rdp_internet", "Remote Desktop exposed to the internet", "AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:L/A:L", [("flag", "rdp_internet")], ["config:rdp_internet"],
  desc="RDP (TCP 3389) answers from the internet. It's the #1 initial access route for ransomware crews (password spraying, stolen credentials, RDP bugs).",
  solution="Close 3389 at the firewall; use the VPN (with MFA) or a remote access gateway instead.")
V("anon_ftp", "Anonymous FTP Enabled", "AV:N/AC:L/PR:N/UI:N/S:U/C:L/I:N/A:N", [("flag", "anon_ftp")], ["config:anon_ftp"], plugin=10079,
  desc="Anyone can log in to FTP as 'anonymous' and read (maybe write) files.",
  solution="Disable anonymous FTP; use SFTP with named accounts.", cwe="CWE-284")
V("modbus", "Modbus/TCP Unauthenticated Access (OT)", "AV:N/AC:L/PR:N/UI:N/S:U/C:N/I:H/A:H", [("flag", "modbus")], ["isolate"], mitig=["isolate", "acl"],
  desc="The controller answers Modbus commands from anyone on its network - Modbus has no authentication by design. Anyone who reaches it can stop or change the process.",
  solution="Modbus can't be 'patched' to have authentication. Segment it: put OT devices on an isolated network reachable only from the HMI/engineering station.", cwe="CWE-306")
V("headers", "Web Server Missing Security Headers", None, [("flag", "noheaders")], ["config:noheaders"], web=True, remote=False,
  desc="Content-Security-Policy, Strict-Transport-Security and X-Frame-Options are not set. Informational - defence in depth.",
  solution="Add the security headers in the web server configuration.")

BY_ID = {v["id"]: v for v in VULNS}

# safe versions an 'upgrade:<product>' change installs
UPGRADES = {"log4j": "2.17.1", "spring": "5.3.39", "fortios": "6.4.15", "moveit": "2023.0.1", "exchange": "2026.10", "apache": "2.4.62", "confluence": "7.13.7",
            "iosxe": "17.9.5", "openssl": "3.0.15", "openssh": "9.8p1", "jquery": "3.7.1", "chrome": "131", "office": "2026.11"}
CONFIG_NAMES = {"smbv1": "Disable SMBv1", "smb_nosign": "Require SMB signing", "tls10": "Disable TLS 1.0/1.1", "3des": "Remove 3DES ciphers",
                "cert_expired": "Renew the TLS certificate", "self_signed": "Install a CA-signed certificate", "default_creds": "Change the default admin password",
                "snmp_public": "Change the SNMP community / use SNMPv3", "telnet": "Disable Telnet (use SSH)", "rdp_internet": "Close RDP (3389) at the firewall",
                "anon_ftp": "Disable anonymous FTP", "spooler": "Disable the Print Spooler service", "rdp": "Disable Remote Desktop",
                "jenkins_noauth": "Enable Jenkins authentication", "ios_webui": "Disable the IOS XE HTTP(S) server", "noheaders": "Add HTTP security headers"}
MITIGATIONS = {"waf": "WAF virtual patch (block the exploit pattern at the web firewall)", "acl": "Firewall ACL - only allow the hosts that need it",
               "isolate": "Move to an isolated network segment (VLAN)"}
