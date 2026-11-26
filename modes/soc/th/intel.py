"""A fictional threat-intel platform for pivoting practice: sandbox reports, WHOIS / reverse WHOIS, passive DNS,
IP / ASN info and TLS certificates - all generated per seed. Every name, domain and family is invented; addresses
come from documentation ranges."""
import hashlib
import random
import string

FAMILIES = [("SaltLoader", "loader"), ("GullRAT", "remote access trojan"), ("TarpitStealer", "information stealer"), ("PelicanLock", "ransomware")]
ACTORS = ["BRACKISH TIDE", "SILT HERON", "RIPTIDE SPIDER-9"]
REGISTRARS = ["Harborline Registrar LLC", "Tideway Domains Ltd", "QuickReg Online Inc."]
WORDS = ["cdn", "sync", "update", "static", "telemetry", "portal", "api", "secure", "files", "msft", "office", "login", "billing", "track"]
TLDS = [".top", ".xyz", ".click", ".info", ".online"]
ASNS = [("AS64501", "Bayou Hosting LLC", "US"), ("AS64502", "NorthSea VPS B.V.", "NL"), ("AS64503", "Shared Cloud Hosting Inc.", "US"),
        ("AS64504", "Carpathia Servers SRL", "RO")]


def _dom(rng):
    return rng.choice(WORDS) + "-" + "".join(rng.choice(string.ascii_lowercase) for _ in range(rng.randint(4, 6))) + rng.choice(TLDS)


def _ip(rng, used):
    while True:
        ip = f"{rng.choice(['203.0.113', '198.51.100'])}.{rng.randint(2, 250)}"
        if ip not in used:
            used.add(ip)
            return ip


def _date(rng, lo, hi):
    import time
    return time.strftime("%Y-%m-%d", time.gmtime(1790000000 + rng.randint(lo, hi) * 86400))


def build(seed, level=1):
    """Returns (db, questions, facts). db holds every record; the workbench answers lookups from it."""
    rng = random.Random(seed)
    used = set()
    fam, ftype = rng.choice(FAMILIES)
    actor = rng.choice(ACTORS)
    email = rng.choice(["harbor.admin", "tide.ops", "jmarsh", "silt.reg"]) + str(rng.randint(10, 99)) + "@" + rng.choice(["mailbox.example", "anonmail.example", "protonmail.example"])
    c2 = _dom(rng)
    sibs = [_dom(rng) for _ in range(rng.randint(2, 4))]
    domains = [c2] + sibs
    ip_c2 = _ip(rng, used)
    ip_sib = _ip(rng, used)
    shared_ip = _ip(rng, used)
    benign_neighbor = rng.choice(["galveston-bait-shop.example", "kemah-yoga-studio.example", "bayou-bbq-catering.example"])
    sha = hashlib.sha256(f"{seed}{fam}".encode()).hexdigest()
    sha2 = hashlib.sha256(f"{seed}{fam}2".encode()).hexdigest()
    cert = hashlib.sha1(f"{seed}cert".encode()).hexdigest()
    reg = rng.choice(REGISTRARS)
    created = sorted(_date(rng, 0, 60) for _ in domains)
    db = {"sandbox": {}, "whois": {}, "pdns": {}, "ipinfo": {}, "certs": {}, "reports": []}
    db["sandbox"][sha] = {"family": fam, "type": ftype, "filename": rng.choice(["invoice_viewer.exe", "Remittance.pdf.exe", "ShipLabel.js"]),
                          "first_seen": created[0], "c2": [c2], "mutex": f"Global\\{fam.lower()}_{rng.randint(1000, 9999)}",
                          "dropped": [f"C:\\Users\\Public\\{rng.choice(['svc', 'upd', 'host'])}{rng.randint(1, 9)}.exe"], "verdict": "malicious"}
    db["sandbox"][sha2] = {"family": fam, "type": ftype, "filename": "Scan_0045.exe", "first_seen": created[-1], "c2": [sibs[0]],
                           "mutex": db["sandbox"][sha]["mutex"], "dropped": [], "verdict": "malicious"}
    for d, cr in zip(domains, created):
        db["whois"][d] = {"registrar": reg, "created": cr, "registrant_email": email, "registrant_org": "REDACTED FOR PRIVACY" if rng.random() < 0.3 else "Private Person",
                          "name_servers": [f"ns{i}.{reg.split()[0].lower()}-dns.example" for i in (1, 2)]}
    db["whois"][benign_neighbor] = {"registrar": "Big Old Registrar Inc.", "created": "2014-03-02", "registrant_email": "owner@" + benign_neighbor,
                                    "registrant_org": benign_neighbor.split(".")[0].replace("-", " ").title(), "name_servers": ["ns1.sharedcloud.example"]}
    db["pdns"][c2] = [(ip_c2, created[0], "2026-11-20")]
    for d in sibs:
        db["pdns"][d] = [(ip_sib, created[1], "2026-11-21")]
    db["pdns"][sibs[-1]].append((shared_ip, "2026-11-01", "2026-11-22"))
    db["pdns"][benign_neighbor] = [(shared_ip, "2019-06-11", "2026-11-22")]
    db["ipinfo"][ip_c2] = dict(zip(("asn", "as_org", "country"), ASNS[rng.randint(0, 1)]))
    db["ipinfo"][ip_sib] = dict(zip(("asn", "as_org", "country"), ASNS[3]))
    db["ipinfo"][shared_ip] = dict(zip(("asn", "as_org", "country"), ASNS[2]))
    cert_dom = _dom(rng)
    db["certs"][cert] = {"subject_cn": c2, "sans": [c2, cert_dom], "issuer": "R3 Example CA", "not_before": created[0], "ips": [ip_c2]}
    db["pdns"][cert_dom] = [(ip_c2, created[0], "2026-11-19")]
    db["whois"][cert_dom] = {"registrar": "Tideway Domains Ltd", "created": created[0], "registrant_email": "REDACTED FOR PRIVACY", "registrant_org": "Privacy service",
                             "name_servers": ["ns1.tideway-dns.example"]}
    db["reports"].append({"title": f"{actor} uses {fam} against Gulf Coast logistics firms", "tlp": "TLP:AMBER", "source": "Gulf Coast Maritime ISAC",
                          "actor": actor, "family": fam, "ttps": ["T1566.001", "T1204.002", "T1059.001", "T1071.001"],
                          "summary": f"{actor} sends invoice-themed attachments that drop {fam}. Infrastructure is registered in bulk through {reg}."})
    all_mal = sorted(domains + [cert_dom])
    facts = {"sha": sha, "family": fam, "c2": c2, "email": email, "sibs": sibs, "ip_c2": ip_c2, "ip_sib": ip_sib, "shared_ip": shared_ip,
             "neighbor": benign_neighbor, "cert": cert, "cert_dom": cert_dom, "actor": actor, "registrar": reg, "mutex": db["sandbox"][sha]["mutex"],
             "sha2": sha2, "all_mal": all_mal}
    return db, facts


def lookup(db, q):
    """What a pivot on q returns: every record type that mentions it."""
    q = (q or "").strip().lower()
    if not q:
        return {"q": q, "found": False}
    out = {"q": q, "kind": None, "sandbox": [], "whois": None, "reverse_whois": [], "pdns": [], "reverse_pdns": [], "ipinfo": None, "certs": [], "reports": []}
    if q in db["sandbox"]:
        out["kind"] = "sha256"
        out["sandbox"].append({"sha256": q, **db["sandbox"][q]})
    for h, s in db["sandbox"].items():
        if q in [x.lower() for x in s["c2"]] or q == s["mutex"].lower():
            out["sandbox"].append({"sha256": h, **s})
    if q in db["whois"]:
        out["kind"] = out["kind"] or "domain"
        out["whois"] = {"domain": q, **db["whois"][q]}
    if "@" in q:
        out["kind"] = "email"
    rev = [d for d, w in db["whois"].items() if w["registrant_email"].lower() == q]
    if rev:
        out["reverse_whois"] = [{"domain": d, "created": db["whois"][d]["created"], "registrar": db["whois"][d]["registrar"]} for d in sorted(rev)]
    if q in db["pdns"]:
        out["pdns"] = [{"ip": ip, "first_seen": a, "last_seen": b} for ip, a, b in db["pdns"][q]]
    rp = [(d, a, b) for d, recs in db["pdns"].items() for ip, a, b in recs if ip == q]
    if rp:
        out["kind"] = out["kind"] or "ip"
        out["reverse_pdns"] = [{"domain": d, "first_seen": a, "last_seen": b} for d, a, b in sorted(rp)]
    if q in db["ipinfo"]:
        out["kind"] = "ip"
        out["ipinfo"] = {"ip": q, **db["ipinfo"][q]}
    for c, rec in db["certs"].items():
        if q == c or q in rec["sans"] or q in rec["ips"]:
            out["certs"].append({"sha1": c, **rec})
            if q == c:
                out["kind"] = "cert"
    for r in db["reports"]:
        if q in (r["family"].lower(), r["actor"].lower()) or q in r["summary"].lower():
            out["reports"].append(r)
    out["found"] = any(out[k] for k in ("sandbox", "whois", "reverse_whois", "pdns", "reverse_pdns", "ipinfo", "certs", "reports"))
    return out


def questions(facts, Q, level=1):
    f = facts
    qs = [
        Q("family", f"An EDR alert gave you this SHA-256: {f['sha'][:16]}… Which malware family is it?", "text", f["family"],
          ["Search the hash in the intel workbench (Sandbox reports)."], "Start every pivot from what you're sure of - here, the file hash."),
        Q("c2", "Which domain does it use for command-and-control?", "text", f["c2"], ["The sandbox report lists C2 domains."]),
        Q("email", "Who registered that domain (registrant e-mail)?", "text", f["email"], ["Pivot on the domain → WHOIS."]),
        Q("count", "How many domains has that e-mail address registered?", "int", len(f["sibs"]) + 1, ["Pivot on the e-mail → Reverse WHOIS."],
          "Reverse WHOIS links an actor's infrastructure - until they switch to privacy services."),
        Q("ip_sib", f"{f['sibs'][0]} resolves (passive DNS) to which IP?", "text", f["ip_sib"], ["Pivot on the domain → Passive DNS."]),
        Q("country", f"Which country hosts {f['ip_sib']}?", "text", ["RO", "Romania"], ["Pivot on the IP → IP info (ASN)."]),
        Q("cert", f"The TLS certificate on {f['c2']} also covers another domain (a SAN). Which?", "text", f["cert_dom"], ["Pivot on the C2 domain → Certificates."]),
        Q("neighbor", f"{f['shared_ip']} also hosts {f['neighbor']}. Should you block that domain too?", "choice",
          "No - it's shared hosting; a long-lived unrelated site on the same IP is not evidence", choices=[
              "No - it's shared hosting; a long-lived unrelated site on the same IP is not evidence", "Yes - same IP means same attacker",
              "Yes - block the whole ASN"], explain="Shared hosting puts hundreds of unrelated sites on one IP. Check age, registrant and history before you call it bad."),
        Q("actor", "Which threat actor does the ISAC report tie this family to?", "text", f["actor"], ["Pivot on the family name → Reports."]),
        Q("pyramid", "On the Pyramid of Pain, which of these costs the attacker MOST to change if you block it?", "choice", "Their TTPs (how they operate)",
          choices=["The file hash", "The C2 IP address", "The domain names", "Their TTPs (how they operate)"],
          explain="Hashes and IPs are trivial to change; domains a little harder; tools and TTPs hurt the most."),
    ]
    return qs if level >= 2 else qs[:8]
