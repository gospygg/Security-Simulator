"""Help Desk - a simulated Windows PC you reach through Remote Support.

run(w, c, line)          one command line (cmd or PowerShell style) -> text output; may change the PC
act(w, c, action, args)  the Remote Support panels (services, processes, printers, disk, apps, network, browser, security)
net(w, c)                what the network looks like from this PC (used by every check)

Behaviour follows real Windows closely enough that the same troubleshooting steps work here and on a real PC:
nslookup asks the DNS server directly (it ignores the local cache - ping doesn't), group changes need a fresh logon token
(sign out/in, or klist purge + gpupdate), Kerberos breaks when the clock is >5 minutes off, a stuck print job only clears
after the spooler restarts, a DHCP renew fails when the scope is full, and so on.
"""
import ipaddress
import random
import re
import shlex
import time

from . import world as W


class EndpointError(Exception):
    pass


# ============================================================================== network model
def active_adapter(c):
    up = [a for a in c["adapters"] if a["enabled"] and a["connected"]]
    up.sort(key=lambda a: a["type"] != "wired")
    return up[0] if up else None


def net(w, c):
    """state: ok | down | apipa | guest | isolated | conflict ; plus the adapter in use."""
    a = active_adapter(c)
    if c["isolated"]:
        return {"state": "isolated", "adapter": a}
    if not a:
        return {"state": "down", "adapter": None}
    if not a["ip"] or a["ip"].startswith("169.254."):
        return {"state": "apipa", "adapter": a}
    if c.get("conflict"):
        return {"state": "conflict", "adapter": a}
    if a["type"] == "wifi" and W.SSIDS.get(a["ssid"]) != "corp":
        return {"state": "guest", "adapter": a}
    return {"state": "ok", "adapter": a}


def _alive(w):
    ips = {s["ip"] for s in w["servers"].values()} | set(W.INTERNET.values()) | {s["gw"] for s in W.SITES.values()}
    ips |= {d for s in W.SITES.values() for d in s["dns"]}
    for c in w["computers"].values():
        a = active_adapter(c)
        if a and a["ip"]:
            ips.add(a["ip"])
    ips |= set(w["flags"].get("alive_add", []))
    ips -= set(w["flags"].get("dead", []))
    return ips


def fqdn(host):
    h = host.strip().lower().rstrip(".")
    if "." not in h and not re.fullmatch(r"[\d.]+", h):
        return f"{h}.{W.FQDN}"
    return h


def lookup_server(w, h):
    """What the DNS server answers (no local cache). None = no such name."""
    if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", h):
        return h
    if h.endswith("." + W.FQDN):
        short = h[: -len(W.FQDN) - 1]
        if short in w["dns"]:
            return w["dns"][short]
        comp = next((x for x in w["computers"].values() if x["name"].lower() == short), None)
        if comp and active_adapter(comp) and active_adapter(comp)["ip"]:
            return active_adapter(comp)["ip"]
        return None
    return W.INTERNET.get(h)


def resolve(w, c, host, use_cache=True):
    """(ip or None, error). ping/browsers use the cache + hosts file first; nslookup doesn't."""
    h = fqdn(host)
    if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", h):
        return h, None
    if use_cache:
        if h in c["hosts"]:
            return c["hosts"][h], None
        if h in c["dns_cache"]:
            return c["dns_cache"][h], None
    st = net(w, c)["state"]
    if st in ("down", "apipa", "isolated", "conflict"):
        return None, "no-dns"
    if st == "guest" and h.endswith(W.FQDN):
        return None, "nx"
    ip = lookup_server(w, h)
    if ip is None:
        return None, "nx"
    c["dns_cache"][h] = ip
    return ip, None


def reachable(w, c, ip):
    st = net(w, c)["state"]
    if st == "isolated":
        return False
    if st in ("down", "apipa", "conflict"):
        return False
    priv = ipaddress.ip_address(ip).is_private
    if st == "guest" and priv:
        return False
    return ip in _alive(w)


def skewed(c):
    return abs(c.get("time_offset", 0)) > 300


def domain_ok(w, c):
    return net(w, c)["state"] == "ok"


# ============================================================================== command line
HELP = """Supported commands (cmd and PowerShell styles both work):
  hostname · whoami [/groups] · systeminfo · cls
  ipconfig [/all | /release | /renew | /flushdns | /displaydns]
  ping <host> · nslookup <host> · tracert <host> · Test-NetConnection <host> [-Port n] · Resolve-DnsName <host>
  netsh wlan show interfaces · netsh wlan show networks · netsh wlan connect name=<SSID>
  net use [X: \\\\server\\share] · net start [service] · net stop <service> · net user <name> /domain
  gpupdate /force · gpresult /r · klist · klist purge
  w32tm /query /status · w32tm /resync · time /t · date /t
  tasklist · taskkill /im <name> /f · taskkill /pid <n> /f · netstat -ano
  sc query [service] · sc start <service> · sc stop <service>
  Get-Service [name] · Start-Service · Stop-Service · Restart-Service <name> · Get-Process · Stop-Process -Name <n> -Force
  Get-Printer · Get-PrintJob -PrinterName <name> · Get-NetAdapter · Enable-NetAdapter -Name <n> · Clear-DnsClientCache
  dir [Documents | Desktop | Downloads | %temp%] · type <file> · sfc /scannow · chkdsk · cleanmgr · shutdown /r /t 0"""


def run(w, c, line):
    line = line.strip()
    if not line:
        return ""
    try:
        parts = shlex.split(line, posix=False)
    except ValueError:
        parts = line.split()
    cmd = parts[0].lower()
    args = parts[1:]
    low = [a.lower() for a in args]
    c.setdefault("history", []).append(line)
    c["history"] = c["history"][-200:]
    fn = COMMANDS.get(cmd)
    if not fn:
        if cmd in ("powershell", "pwsh", "cmd"):
            return "(You're already in a shell that accepts both cmd and PowerShell commands.)"
        return (f"'{parts[0]}' is not recognized as an internal or external command,\noperable program or batch file.\n"
                "(Type  help  to see the commands this simulator supports.)")
    return fn(w, c, args, low)


def _u(w, c):
    return w["users"].get(c["user"])


def c_help(w, c, a, l):
    return HELP


def c_hostname(w, c, a, l):
    return c["name"]


def c_whoami(w, c, a, l):
    u = _u(w, c)
    out = f"{W.DOMAIN.lower()}\\{c['user']}"
    if "/groups" in l:
        out += "\n\nGROUP INFORMATION (from the current logon token)\n-----------------\n" + "\n".join(f"{W.DOMAIN}\\{g}" for g in (c["token_groups"] or []))
        if u and sorted(u["groups"]) != sorted(c["token_groups"] or []):
            pass  # the token shows what the user had at logon - that's the lesson
    return out


def c_systeminfo(w, c, a, l):
    u = _u(w, c)
    return f"""Host Name:                 {c['name']}
OS Name:                   Microsoft Windows 11 Enterprise
OS Version:                10.0.22631 N/A Build 22631
System Manufacturer:       Dell Inc.
System Model:              {c['model']}
System Boot Time:          {time.strftime('%m/%d/%Y, %I:%M:%S %p', time.localtime(time.time() - c['uptime_h'] * 3600))}
Domain:                    {W.FQDN}
Logon Server:              \\\\{'DC01' if c['site'] == 'Main Campus' else W.SITES[c['site']]['dhcp']}
Registered Owner:          {u['name'] if u else '-'}
Total Physical Memory:     16,086 MB
Hotfix(s):                 4 Hotfix(s) Installed.
Network Card(s):           {len(c['adapters'])} NIC(s) Installed."""


def _ipconfig_block(c, a, full):
    lines = [f"\n{'Ethernet adapter' if a['type'] == 'wired' else 'Wireless LAN adapter'} {a['name']}:\n"]
    if not a["enabled"]:
        return ""
    if not a["connected"]:
        lines.append("   Media State . . . . . . . . . . . : Media disconnected")
        lines.append(f"   Connection-specific DNS Suffix  . :")
        if full:
            lines.append(f"   Description . . . . . . . . . . . : {a['desc']}")
            lines.append(f"   Physical Address. . . . . . . . . : {a['mac']}")
        return "\n".join(lines)
    lines.append(f"   Connection-specific DNS Suffix  . : {W.FQDN if a['ip'] and not a['ip'].startswith('169.254') and W.SSIDS.get(a['ssid'] or 'HPH-Corp') == 'corp' else ''}")
    if full:
        lines.append(f"   Description . . . . . . . . . . . : {a['desc']}")
        lines.append(f"   Physical Address. . . . . . . . . : {a['mac']}")
        lines.append(f"   DHCP Enabled. . . . . . . . . . . : {'Yes' if a['dhcp'] else 'No'}")
    ip = a["ip"] or "169.254.0.0"
    if ip.startswith("169.254"):
        lines.append(f"   Autoconfiguration IPv4 Address. . : {ip}(Preferred)")
        lines.append("   Subnet Mask . . . . . . . . . . . : 255.255.0.0")
        lines.append("   Default Gateway . . . . . . . . . :")
    else:
        lines.append(f"   IPv4 Address. . . . . . . . . . . : {ip}({'Duplicate' if c.get('conflict') else 'Preferred'})")
        lines.append(f"   Subnet Mask . . . . . . . . . . . : {a['mask']}")
        lines.append(f"   Default Gateway . . . . . . . . . : {a['gw'] or ''}")
        if full:
            if a["dhcp"]:
                lines.append(f"   DHCP Server . . . . . . . . . . . : {W.SERVERS.get(W.SITES[c['site']]['dhcp'], ('10.20.1.10',))[0] if W.SITES[c['site']]['dhcp'] in W.SERVERS else W.SITES[c['site']]['dns'][0]}")
                lines.append(f"   Lease Obtained. . . . . . . . . . : {time.strftime('%A, %B %d, %Y %I:%M:%S %p', time.localtime(time.time() - 3 * 3600))}")
            for i, d in enumerate(a["dns"]):
                lines.append(("   DNS Servers . . . . . . . . . . . : " if i == 0 else "                                       ") + d)
    if a["type"] == "wifi" and full:
        lines.append(f"   (Connected to Wi-Fi: {a['ssid']})")
    return "\n".join(lines)


def c_ipconfig(w, c, a, l):
    sw = l[0] if l else ""
    if sw in ("", "/all"):
        out = "\nWindows IP Configuration\n"
        if sw == "/all":
            out += f"\n   Host Name . . . . . . . . . . . . : {c['name']}\n   Primary Dns Suffix  . . . . . . . : {W.FQDN}\n   Node Type . . . . . . . . . . . . : Hybrid\n"
        for ad in c["adapters"]:
            out += _ipconfig_block(c, ad, sw == "/all")
        if c["isolated"]:
            out += "\n\n(Harbor EDR: this device is network-isolated - only the EDR cloud can reach it.)"
        return out
    if sw == "/flushdns":
        c["dns_cache"] = {}
        W.audit(w, "flushdns", c["name"])
        return "\nWindows IP Configuration\n\nSuccessfully flushed the DNS Resolver Cache."
    if sw == "/displaydns":
        if not c["dns_cache"] and not c["hosts"]:
            return "\nWindows IP Configuration\n\n(the cache is empty)"
        out = "\nWindows IP Configuration\n"
        for h, ip in list(c["hosts"].items()) + list(c["dns_cache"].items()):
            out += f"\n    {h}\n    ----------------------------------------\n    Record Name . . . . . : {h}\n    Record Type . . . . . : 1\n    Time To Live  . . . . : {c.get('ttl', {}).get(h, 3127)}\n    A (Host) Record . . . : {ip}\n"
        return out
    if sw == "/release":
        out = "\nWindows IP Configuration\n"
        for ad in c["adapters"]:
            if ad["enabled"] and ad["connected"] and ad["dhcp"]:
                ad["ip"], ad["gw"], ad["dns"] = None, None, []
        W.audit(w, "ip_release", c["name"])
        return out + "\n(Leases released - this PC has no IP address until you run ipconfig /renew.)"
    if sw == "/renew":
        return "\nWindows IP Configuration\n\n" + renew(w, c)
    if sw == "/registerdns":
        return "\nWindows IP Configuration\n\nRegistration of the DNS resource records for all adapters of this computer has been initiated. Any errors will be reported in the Event Viewer in 15 minutes."
    return f"Error: unrecognized or incomplete command line.\n\nUSAGE:\n    ipconfig [/all | /release | /renew | /flushdns | /displaydns | /registerdns]"


def renew(w, c):
    out = []
    if c["isolated"]:
        return "An error occurred while renewing interface Ethernet : unable to contact your DHCP server. Request has timed out."
    any_ = False
    for ad in c["adapters"]:
        if not (ad["enabled"] and ad["connected"]):
            if ad["enabled"]:
                out.append(f"No operation can be performed on {ad['name']} while it has its media disconnected.")
            continue
        any_ = True
        if not ad["dhcp"]:
            out.append(f"The operation failed as no adapter is in the state permissible for this operation. ({ad['name']} has a static IP - DHCP is off.)")
            continue
        if ad["type"] == "wifi" and W.SSIDS.get(ad["ssid"]) == "guest":
            ad.update(ip=f"172.16.{random.randint(0, 3)}.{random.randint(20, 250)}", gw="172.16.0.1", mask="255.255.252.0", dns=["8.8.8.8", "1.1.1.1"])
            continue
        scope = w["dhcp"][c["site"]]
        free = scope["size"] - scope["leases"]
        if not scope["active"] or free <= 0 or c.get("dhcp_block"):
            ad.update(ip=f"169.254.{random.randint(1, 254)}.{random.randint(1, 254)}", gw=None, dns=[])
            out.append(f"An error occurred while renewing interface {ad['name']} : unable to contact your DHCP server. Request has timed out.")
            continue
        had = ad["ip"] and not ad["ip"].startswith("169.254")
        if not had:
            scope["leases"] += 1
        net_ = W.SITES[c["site"]]["net"]
        ad.update(ip=ad["ip"] if had else f"{net_}.{random.randint(60, 249)}", gw=W.SITES[c["site"]]["gw"], dns=list(W.SITES[c["site"]]["dns"]), mask="255.255.255.0")
        c["dhcp_glitch"] = False
    W.audit(w, "ip_renew", c["name"])
    if not any_:
        return "No operation can be performed on any adapter while it has its media disconnected."
    blocks = "".join(_ipconfig_block(c, ad, False) for ad in c["adapters"])
    return ("\n".join(out) + "\n" if out else "") + blocks


def _ping_lines(w, c, host, n=4):
    ip, err = resolve(w, c, host)
    if err == "no-dns" or err == "nx":
        if re.fullmatch(r"\d+\.\d+\.\d+\.\d+", host):
            ip = host
        else:
            return f"Ping request could not find host {host}. Please check the name and try again."
    st = net(w, c)["state"]
    name = fqdn(host) if not re.fullmatch(r"[\d.]+", host) else ip
    head = f"\nPinging {name} [{ip}] with 32 bytes of data:" if name != ip else f"\nPinging {ip} with 32 bytes of data:"
    if st == "down":
        return f"{head}\nPING: transmit failed. General failure.\n" * 1 + "\n".join(["PING: transmit failed. General failure."] * (n - 1)) + \
            f"\n\nPing statistics for {ip}:\n    Packets: Sent = {n}, Received = 0, Received = 0, Lost = {n} (100% loss),"
    ok = reachable(w, c, ip)
    if ok:
        base = 1 if ipaddress.ip_address(ip).is_private else 18
        times = [base + random.randint(0, 3) for _ in range(n)]
        body = "\n".join(f"Reply from {ip}: bytes=32 time{'<1' if t <= 1 else '='}{'' if t <= 1 else t}ms TTL={128 if ipaddress.ip_address(ip).is_private else 115}" for t in times)
        return f"{head}\n{body}\n\nPing statistics for {ip}:\n    Packets: Sent = {n}, Received = {n}, Lost = 0 (0% loss),\nApproximate round trip times in milli-seconds:\n    Minimum = {min(times)}ms, Maximum = {max(times)}ms, Average = {sum(times) // n}ms"
    if st == "apipa":
        a = net(w, c)["adapter"]
        body = "\n".join([f"Reply from {a['ip'] if a and a['ip'] else '169.254.1.1'}: Destination host unreachable."] * n)
    else:
        body = "\n".join(["Request timed out."] * n)
    return f"{head}\n{body}\n\nPing statistics for {ip}:\n    Packets: Sent = {n}, Received = {n if st == 'apipa' else 0}, Lost = {0 if st == 'apipa' else n} ({'0' if st == 'apipa' else '100'}% loss),"


def c_ping(w, c, a, l):
    hosts = [x for x in a if not x.startswith("-")]
    if not hosts:
        return "Usage: ping <hostname or IP>"
    return _ping_lines(w, c, hosts[0])


def c_tnc(w, c, a, l):
    hosts = [x for x in a if not x.startswith("-")]
    host = hosts[0] if hosts else "internetbeacon.msedge.net"
    port = None
    if "-port" in l:
        try:
            port = int(a[l.index("-port") + 1])
        except (ValueError, IndexError):
            return "Test-NetConnection: -Port needs a number."
    ip, err = resolve(w, c, host)
    if not ip:
        return f"WARNING: Name resolution of {host} failed\n\nComputerName   : {host}\nRemoteAddress  :\nPingSucceeded  : False"
    ok = reachable(w, c, ip)
    a_ = net(w, c)["adapter"]
    out = f"\nComputerName           : {host}\nRemoteAddress          : {ip}\nInterfaceAlias         : {a_['name'] if a_ else '-'}\nSourceAddress          : {a_['ip'] if a_ else '-'}"
    if port:
        open_ = ok and not (port in w["flags"].get("blocked_ports", []))
        return out + f"\nRemotePort             : {port}\nTcpTestSucceeded       : {open_}"
    return out + f"\nPingSucceeded          : {ok}\nPingReplyDetails (RTT) : {'1 ms' if ok else '0 ms'}"


def c_nslookup(w, c, a, l):
    if not a:
        return "Usage here: nslookup <name>"
    st = net(w, c)
    ad = st["adapter"]
    srv = (ad["dns"][0] if ad and ad["dns"] else None)
    if st["state"] in ("down", "apipa", "isolated", "conflict") or not srv:
        return f"DNS request timed out.\n    timeout was 2 seconds.\nDefault Server:  UnKnown\nAddress:  {srv or '::1'}\n\n*** Request to UnKnown timed-out"
    sname = {"10.20.1.10": "dc01", "10.30.1.10": "dc02", "10.40.1.10": "dc03", "10.20.1.11": "dc01b"}.get(srv, "dns.google" if srv == "8.8.8.8" else "one.one.one.one")
    head = f"Server:  {sname}{'.' + W.FQDN if srv.startswith('10.') else ''}\nAddress:  {srv}\n"
    h = fqdn(a[0])
    if st["state"] == "guest" and h.endswith(W.FQDN):
        return head + f"\n*** {sname} can't find {h}: Non-existent domain"
    ip = lookup_server(w, h)
    if not ip:
        return head + f"\n*** {sname}{'.' + W.FQDN if srv.startswith('10.') else ''} can't find {a[0]}: Non-existent domain"
    auth = "" if h.endswith(W.FQDN) else "Non-authoritative answer:\n"
    return head + f"\n{auth}Name:    {h}\nAddress:  {ip}"


def c_resolve(w, c, a, l):
    hosts = [x for x in a if not x.startswith("-")]
    if not hosts:
        return "Resolve-DnsName: give a name."
    ip, err = resolve(w, c, hosts[0], use_cache=True)
    if not ip:
        return f"Resolve-DnsName : {hosts[0]} : DNS name does not exist"
    return f"\nName                                           Type   TTL   Section    IPAddress\n----                                           ----   ---   -------    ---------\n{fqdn(hosts[0]):<46} A      3600  Answer     {ip}"


def c_tracert(w, c, a, l):
    if not a:
        return "Usage: tracert <host>"
    ip, err = resolve(w, c, a[-1])
    if not ip:
        return f"Unable to resolve target system name {a[-1]}."
    st = net(w, c)["state"]
    ad = net(w, c)["adapter"]
    out = f"\nTracing route to {fqdn(a[-1])} [{ip}]\nover a maximum of 30 hops:\n\n"
    if st in ("down", "apipa", "isolated", "conflict"):
        return out + "  1     *        *        *     Request timed out.\n  2     *        *        *     Request timed out.\n  3  ^C"
    gw = ad["gw"] or "?"
    hops = [gw]
    if ipaddress.ip_address(ip).is_private:
        hops += ["10.0.0.1"] if not ip.startswith(W.SITES[c["site"]]["net"]) else []
    else:
        hops += ["198.51.100.1", "203.0.113.65"]
    out += "\n".join(f"  {i + 1}    <1 ms    <1 ms    <1 ms  {h}" for i, h in enumerate(hops))
    if reachable(w, c, ip):
        out += f"\n  {len(hops) + 1}     2 ms     1 ms     1 ms  {ip}\n\nTrace complete."
    else:
        out += f"\n  {len(hops) + 1}     *        *        *     Request timed out.\n  {len(hops) + 2}     *        *        *     Request timed out.\n  ^C"
    return out


def c_netsh(w, c, a, l):
    j = " ".join(l)
    wifi = next((x for x in c["adapters"] if x["type"] == "wifi"), None)
    if j.startswith("wlan show interfaces"):
        if not wifi:
            return "There is no wireless interface on the system."
        return (f"\nThere is 1 interface on the system:\n\n    Name                   : Wi-Fi\n    Description            : {wifi['desc']}\n    State                  : {'connected' if wifi['connected'] and wifi['enabled'] else 'disconnected'}\n"
                f"    SSID                   : {wifi['ssid'] if wifi['connected'] else ''}\n    Radio type             : 802.11ax\n    Authentication         : {'WPA2-Enterprise' if W.SSIDS.get(wifi['ssid']) == 'corp' else 'WPA2-Personal'}\n    Signal                 : 86%")
    if j.startswith("wlan show networks"):
        if not wifi:
            return "There is no wireless interface on the system."
        return "\n".join([f"\nInterface name : Wi-Fi\nThere are {len(W.SSIDS)} networks currently visible.\n"] + [f"SSID {i + 1} : {s}\n    Authentication : {'WPA2-Enterprise' if k == 'corp' else 'WPA2-Personal'}" for i, (s, k) in enumerate(W.SSIDS.items())])
    if j.startswith("wlan connect"):
        m = re.search(r'name="?([^"\s]+)', " ".join(a), re.I)
        if not m:
            return "Usage: netsh wlan connect name=<SSID>"
        return act(w, c, "wifi_connect", {"ssid": m.group(1)})["msg"]
    return "The following command was not found here. Try: netsh wlan show interfaces"


def _share_access(w, c, grp):
    if not domain_ok(w, c):
        return "System error 53 has occurred.\n\nThe network path was not found."
    if skewed(c):
        return "System error 1398 has occurred.\n\nThere is a time and/or date difference between the client and server."
    if grp not in (c["token_groups"] or []):
        return "System error 5 has occurred.\n\nAccess is denied."
    return None


def c_net(w, c, a, l):
    if not l:
        return "The syntax of this command is:\nNET [ START | STOP | USE | USER ]"
    sub = l[0]
    if sub == "use":
        if len(a) == 1:
            out = "New connections will be remembered.\n\n\nStatus       Local     Remote                    Network\n\n-------------------------------------------------------------------------------\n"
            for d in c["drives"]:
                grp = next((g for L, (p, g) in W.SHARES.items() if p.lower() == d["path"].lower()), None)
                ok = grp and _share_access(w, c, grp) is None
                out += f"{'OK' if ok else 'Unavailable':<13}{d['letter']:<10}{d['path']:<26}Microsoft Windows Network\n"
            return out + "The command completed successfully." if c["drives"] else "New connections will be remembered.\n\nThere are no entries in the list."
        if len(a) >= 3 and re.fullmatch(r"[a-zA-Z]:", a[1]):
            path = a[2]
            grp = next((g for L, (p, g) in W.SHARES.items() if p.lower() == path.lower()), None)
            if not grp:
                return "System error 67 has occurred.\n\nThe network name cannot be found."
            err = _share_access(w, c, grp)
            if err:
                return err
            c["drives"] = [d for d in c["drives"] if d["letter"].upper() != a[1].upper()] + [{"letter": a[1].upper(), "path": path, "via": "manual"}]
            W.audit(w, "map_drive", c["name"], f"{a[1].upper()} {path}")
            return "The command completed successfully."
        if len(a) >= 2 and "/delete" in l:
            c["drives"] = [d for d in c["drives"] if d["letter"].upper() != a[1].upper()]
            return f"{a[1].upper()} was deleted successfully."
        return "Usage: net use X: \\\\server\\share"
    if sub in ("start", "stop"):
        if len(a) == 1 and sub == "start":
            return "These Windows services are started:\n\n" + "\n".join(f"   {s['display']}" for s in c["services"].values() if s["status"] == "Running") + "\n\nThe command completed successfully."
        name = " ".join(a[1:]).strip('"')
        r = act(w, c, "svc_start" if sub == "start" else "svc_stop", {"name": name})
        return r["msg"]
    if sub == "user":
        if len(a) < 2:
            return "Usage here: net user <username> /domain"
        u = w["users"].get(l[1])
        if not u:
            return "The user name could not be found."
        exp = "EXPIRED" if W.pw_expired(u) else "in %d days" % (u["pw_max"] - u["pw_age"])
        return (f"User name                    {u['sam']}\nFull Name                    {u['name']}\nAccount active               {'Yes' if u['enabled'] else 'No'}\n"
                f"Account locked               {'Yes' if u['locked'] else 'No'}\nPassword last set            {u['pw_age']} days ago\nPassword expires             {exp}\n"
                f"Global Group memberships     " + "\n                             ".join(f"*{g}" for g in u["groups"]) + "\nThe command completed successfully.")
    return "This simulator supports: net use, net start, net stop, net user."


def c_gpupdate(w, c, a, l):
    if not domain_ok(w, c):
        return ("Updating policy...\n\nComputer policy could not be updated successfully. The following errors were encountered:\n\n"
                "The processing of Group Policy failed because of lack of network connectivity to a domain controller.")
    if skewed(c):
        return ("Updating policy...\n\nComputer policy could not be updated successfully. The following errors were encountered:\n\n"
                "The processing of Group Policy failed. Windows could not authenticate to the Active Directory service on a domain controller. "
                "(LDAP Bind function call failed). Look in the details tab for error code and description.")
    if c.get("token_purged"):
        c["token_groups"] = list(_u(w, c)["groups"])
        c["token_purged"] = False
        c["token_stale"] = False
    W.apply_policy(w, c)
    W.audit(w, "gpupdate", c["name"])
    out = "Updating policy...\n\nComputer Policy update has completed successfully.\nUser Policy update has completed successfully."
    if c["token_stale"] or sorted(_u(w, c)["groups"]) != sorted(c["token_groups"] or []):
        out += "\n\nCertain User policies are enabled that can only run during logon.\nOK to log off? (Y/N)\n(No - nothing was logged off. The user's group memberships update when they sign out and back in, or after klist purge.)"
    return out


def c_gpresult(w, c, a, l):
    if not domain_ok(w, c):
        return "ERROR: The RPC server is unavailable."
    u = _u(w, c)
    ou = c["ou"].replace("OU=", "").split(",")
    dn = f"CN={c['name']},{c['ou']},DC=harborpoint,DC=local"
    return f"""
Microsoft (R) Windows (R) Operating System Group Policy Result tool v2.0

COMPUTER SETTINGS
------------------
    CN={c['name']}
    Last time Group Policy was applied: {time.strftime('%m/%d/%Y at %I:%M:%S %p')}
    Group Policy was applied from:      dc01.{W.FQDN}
    Site Name:                          {c['site'].replace(' ', '-')}
    Distinguished name:                 {dn}

    Applied Group Policy Objects
    -----------------------------
        Default Domain Policy
{chr(10).join('        ' + g for g in c['gp_applied']) or '        (none from this OU)'}

USER SETTINGS
--------------
    CN={u['name'] if u else '-'}
    Distinguished name:                 CN={u['name'] if u else '-'},{u['ou'] if u else ''},DC=harborpoint,DC=local

    The user is a part of the following security groups (logon token)
    -----------------------------------------------------------------
{chr(10).join('        ' + g for g in (c['token_groups'] or []))}"""


def c_klist(w, c, a, l):
    if "purge" in l:
        c["token_purged"] = True
        W.audit(w, "klist_purge", c["name"])
        return "Current LogonId is 0:0x3e7a1\n\tDeleting all tickets:\n\tTicket(s) purged!\n(New tickets - with the user's current group memberships - are issued on next use, e.g. gpupdate /force or opening a share.)"
    if skewed(c):
        return "Current LogonId is 0:0x3e7a1\n\nCached Tickets: (0)\n\n(Event log shows KRB_AP_ERR_SKEW - the clock difference with the domain controller is too great.)"
    if not domain_ok(w, c):
        return "Current LogonId is 0:0x3e7a1\n\nCached Tickets: (0)"
    return f"""Current LogonId is 0:0x3e7a1

Cached Tickets: (2)

#0>     Client: {c['user']} @ {W.FQDN.upper()}
        Server: krbtgt/{W.FQDN.upper()} @ {W.FQDN.upper()}
        KerbTicket Encryption Type: AES-256-CTS-HMAC-SHA1-96
        Start Time: {time.strftime('%m/%d/%Y %H:%M:%S', time.localtime(time.time() - 3600))}

#1>     Client: {c['user']} @ {W.FQDN.upper()}
        Server: cifs/fs01.{W.FQDN} @ {W.FQDN.upper()}
        KerbTicket Encryption Type: AES-256-CTS-HMAC-SHA1-96"""


def c_w32tm(w, c, a, l):
    svc = c["services"]["W32Time"]
    if "/resync" in l:
        if svc["status"] != "Running":
            return "The following error occurred: The service has not been started. (0x80070426)"
        if not domain_ok(w, c):
            return "Sending resync command to local computer\nThe computer did not resync because no time data was available."
        c["time_offset"] = 0
        W.audit(w, "time_resync", c["name"])
        return "Sending resync command to local computer\nThe command completed successfully."
    if "/query" in l and "/status" in l:
        if svc["status"] != "Running":
            return "The following error occurred: The service has not been started. (0x80070426)"
        off = c.get("time_offset", 0)
        return f"""Leap Indicator: 0(no warning)
Stratum: 4 (secondary reference - syncd by (S)NTP)
Last Successful Sync Time: {time.strftime('%m/%d/%Y %I:%M:%S %p', time.localtime(time.time() - (86400 * 9 if off else 1800)))}
Source: {'Local CMOS Clock' if off else 'DC01.' + W.FQDN}
Phase Offset: {off:.7f}s"""
    return "Usage here: w32tm /query /status  or  w32tm /resync"


def _now(c):
    return time.time() + c.get("time_offset", 0)


def c_time(w, c, a, l):
    return time.strftime("%I:%M %p", time.localtime(_now(c)))


def c_date(w, c, a, l):
    return time.strftime("%a %m/%d/%Y", time.localtime(_now(c)))


def c_tasklist(w, c, a, l):
    out = "\nImage Name                     PID Session Name        Session#    Mem Usage\n========================= ======== ================ =========== ============\n"
    for p in c["processes"]:
        out += f"{p['name']:<25} {p['pid']:>8} {'Services' if p['name'] in ('System', 'svchost.exe', 'spoolsv.exe', 'HarborEDR.exe') else 'Console':<16} {0 if p['name'] in ('System', 'svchost.exe') else 1:>11} {int(p['mem'] * 1024):>10,} K\n"
    return out


def c_taskkill(w, c, a, l):
    if "/im" in l:
        name = a[l.index("/im") + 1] if l.index("/im") + 1 < len(a) else ""
        ps = [p for p in c["processes"] if p["name"].lower() == name.lower()]
    elif "/pid" in l:
        try:
            pid = int(a[l.index("/pid") + 1])
        except (ValueError, IndexError):
            return "ERROR: Invalid syntax. /pid needs a number."
        ps = [p for p in c["processes"] if p["pid"] == pid]
    else:
        return "ERROR: Invalid syntax. Use taskkill /im <name> /f  or  taskkill /pid <n> /f"
    if not ps:
        return "ERROR: The process not found."
    return "\n".join(act(w, c, "proc_kill", {"pid": p["pid"]})["msg"] for p in ps)


def c_netstat(w, c, a, l):
    a_ = active_adapter(c)
    me = a_["ip"] if a_ and a_["ip"] else "0.0.0.0"
    rows = [("TCP", "0.0.0.0:135", "0.0.0.0:0", "LISTENING", 1180), ("TCP", "0.0.0.0:445", "0.0.0.0:0", "LISTENING", 4)]
    if net(w, c)["state"] in ("ok", "guest"):
        rows += [("TCP", f"{me}:52114", "52.96.165.18:443", "ESTABLISHED", next((p["pid"] for p in c["processes"] if p["name"] == "OUTLOOK.EXE"), 0)),
                 ("TCP", f"{me}:52190", "10.20.1.40:443", "ESTABLISHED", next((p["pid"] for p in c["processes"] if p["name"] == "CareChart.exe"), 0)),
                 ("TCP", f"{me}:52201", "20.190.151.68:443", "ESTABLISHED", next((p["pid"] for p in c["processes"] if p["name"] == "HarborEDR.exe"), 0))]
        for p in c["processes"]:
            if p.get("beacon"):
                rows.append(("TCP", f"{me}:{53000 + p['pid'] % 900}", p["beacon"], "ESTABLISHED", p["pid"]))
    out = "\nActive Connections\n\n  Proto  Local Address          Foreign Address        State           PID\n"
    return out + "\n".join(f"  {r[0]:<6} {r[1]:<22} {r[2]:<22} {r[3]:<15} {r[4]}" for r in rows if r[4] or r[3] == "LISTENING")


def _svc(c, name):
    n = name.strip('"').lower()
    for k, s in c["services"].items():
        if k.lower() == n or s["display"].lower() == n:
            return k, s
    return None, None


def c_sc(w, c, a, l):
    if not l or l[0] not in ("query", "start", "stop", "queryex"):
        return "Usage here: sc query [service] | sc start <service> | sc stop <service>"
    if l[0] in ("query", "queryex") and len(a) == 1:
        return "\n".join(_sc_block(k, s) for k, s in c["services"].items() if s["status"] == "Running")
    k, s = _svc(c, a[1]) if len(a) > 1 else (None, None)
    if not s:
        return "[SC] EnumQueryServicesStatus:OpenService FAILED 1060:\n\nThe specified service does not exist as an installed service."
    if l[0].startswith("query"):
        return _sc_block(k, s)
    return act(w, c, "svc_start" if l[0] == "start" else "svc_stop", {"name": k})["msg"]


def _sc_block(k, s):
    st = {"Running": "4  RUNNING", "Stopped": "1  STOPPED"}.get(s["status"], "1  STOPPED")
    return f"\nSERVICE_NAME: {k}\n        DISPLAY_NAME       : {s['display']}\n        TYPE               : 20  WIN32_SHARE_PROCESS\n        STATE              : {st}\n        START_TYPE         : {s['start']}"


def c_getservice(w, c, a, l):
    names = [x for x in a if not x.startswith("-")]
    rows = [(k, s) for k, s in c["services"].items() if not names or k.lower() == names[0].strip('"').lower() or s["display"].lower() == " ".join(names).strip('"').lower()]
    if names and not rows:
        return f"Get-Service : Cannot find any service with service name '{names[0]}'."
    return "\nStatus   Name               DisplayName\n------   ----               -----------\n" + "\n".join(f"{s['status']:<8} {k:<18} {s['display']}" for k, s in rows)


def _ps_name(a, l):
    if "-name" in l:
        i = l.index("-name")
        return a[i + 1] if i + 1 < len(a) else ""
    rest = [x for x in a if not x.startswith("-")]
    return rest[0] if rest else ""


def c_restartservice(w, c, a, l):
    r = act(w, c, "svc_restart", {"name": _ps_name(a, l)})
    return "" if r["ok"] else r["msg"]


def c_startservice(w, c, a, l):
    r = act(w, c, "svc_start", {"name": _ps_name(a, l)})
    return "" if r["ok"] else r["msg"]


def c_stopservice(w, c, a, l):
    r = act(w, c, "svc_stop", {"name": _ps_name(a, l)})
    return "" if r["ok"] else r["msg"]


def c_getprocess(w, c, a, l):
    out = "\n Handles  NPM(K)    PM(K)      WS(K)     CPU(s)     Id  ProcessName\n -------  ------    -----      -----     ------     --  -----------\n"
    for p in c["processes"]:
        out += f" {random.randint(200, 2000):>7} {random.randint(10, 90):>7} {int(p['mem'] * 900):>8} {int(p['mem'] * 1024):>10} {p['cpu'] * 60:>10.2f} {p['pid']:>6}  {p['name'].rsplit('.', 1)[0]}\n"
    return out


def c_stopprocess(w, c, a, l):
    nm = _ps_name(a, l)
    if "-id" in l:
        try:
            pid = int(a[l.index("-id") + 1])
        except (ValueError, IndexError):
            return "Stop-Process: -Id needs a number."
        ps = [p for p in c["processes"] if p["pid"] == pid]
    else:
        ps = [p for p in c["processes"] if p["name"].lower().rsplit(".", 1)[0] == nm.lower().rsplit(".", 1)[0]]
    if not ps:
        return f"Stop-Process : Cannot find a process with the name \"{nm}\"."
    msgs = [act(w, c, "proc_kill", {"pid": p["pid"]}) for p in ps]
    return "\n".join(m["msg"] for m in msgs if not m["ok"])


def c_getprinter(w, c, a, l):
    if c["services"]["Spooler"]["status"] != "Running":
        return "Get-Printer : The spooler service is not reachable. Ensure the spooler service is running."
    out = "\nName                           ComputerName    Type         DriverName                PortName        Shared   Published  Default\n----                           ------------    ----         ----------                --------        ------   ---------  -------\n"
    for p in c["printers"]:
        pname = ("\\\\print01\\" + p["name"]) if p["server"] else p["name"]
        out += f"{pname:<30} {(p['server'] or ''):<15} {'Connection' if p['server'] else 'Local':<12} {W.PRINTERS.get(p['name'], ('', 'Microsoft Print To PDF'))[1][:24]:<25} {'' if p['server'] else 'PORTPROMPT:':<15} {'False':<8} {'False':<10} {str(p['default'])}\n"
    return out


def c_getprintjob(w, c, a, l):
    nm = _ps_name(a, l) if "-printername" not in l else a[l.index("-printername") + 1]
    p = next((x for x in c["printers"] if x["name"].lower() in nm.lower().strip('"')), None)
    if not p:
        return f"Get-PrintJob : The specified printer was not found."
    if not p["queue"]:
        return ""
    return "\nId    ComputerName    PrinterName       DocumentName                  SubmittedTime          JobStatus\n--    ------------    -----------       ------------                  -------------          ---------\n" + \
        "\n".join(f"{j['id']:<5} {c['name']:<15} {p['name']:<17} {j['doc'][:28]:<29} {time.strftime('%m/%d/%Y %I:%M %p', time.localtime(j['t']))}  {j['status']}" for j in p["queue"])


def c_getnetadapter(w, c, a, l):
    out = "\nName       InterfaceDescription                    Status       MacAddress         LinkSpeed\n----       --------------------                    ------       ----------         ---------\n"
    for ad in c["adapters"]:
        st = "Disabled" if not ad["enabled"] else ("Up" if ad["connected"] else "Disconnected")
        out += f"{ad['name']:<10} {ad['desc'][:38]:<39} {st:<12} {ad['mac']:<18} {'1 Gbps' if st == 'Up' else '0 bps'}\n"
    return out


def c_enablenetadapter(w, c, a, l):
    nm = _ps_name(a, l)
    ad = next((x for x in c["adapters"] if x["name"].lower() == nm.lower().strip('"')), None)
    if not ad:
        return f"Enable-NetAdapter : No MSFT_NetAdapter objects found with property 'Name' equal to '{nm}'."
    r = act(w, c, "adapter_enable", {"name": ad["name"]})
    return "" if r["ok"] else r["msg"]


def c_disablenetadapter(w, c, a, l):
    nm = _ps_name(a, l)
    ad = next((x for x in c["adapters"] if x["name"].lower() == nm.lower().strip('"')), None)
    if not ad:
        return f"Disable-NetAdapter : No MSFT_NetAdapter objects found with property 'Name' equal to '{nm}'."
    return act(w, c, "adapter_disable", {"name": ad["name"]})["msg"]


def c_cleardns(w, c, a, l):
    c["dns_cache"] = {}
    W.audit(w, "flushdns", c["name"])
    return ""


def c_getnetip(w, c, a, l):
    out = ""
    for ad in c["adapters"]:
        if not ad["enabled"]:
            continue
        out += f"\nInterfaceAlias       : {ad['name']}\nInterfaceDescription : {ad['desc']}\nIPv4Address          : {ad['ip'] or ('169.254.x.x' if ad['connected'] else '')}\nIPv4DefaultGateway   : {ad['gw'] or ''}\nDNSServer            : {', '.join(ad['dns'])}\n"
    return out


FOLDERS = {"documents": "Documents", "desktop": "Desktop", "downloads": "Downloads", "%temp%": "Temp"}


def c_dir(w, c, a, l):
    target = (a[0] if a else "Documents").strip('"')
    key = target.lower().rstrip("\\").split("\\")[-1]
    key = FOLDERS.get(key, FOLDERS.get(target.lower(), None))
    if key == "Temp":
        return f"\n Directory of C:\\Users\\{c['user']}\\AppData\\Local\\Temp\n\n   (about {c['disk']['temp']} GB of temporary files in {random.randint(800, 4000)} files)\n   Disk Cleanup (Remote ▸ Storage) removes these safely."
    if not key:
        return f"The system cannot find the path specified. Try: dir Documents | dir Desktop | dir Downloads | dir %temp%"
    files = c["files"].get(key, [])
    out = f"\n Volume in drive C is OS\n Directory of C:\\Users\\{c['user']}\\{key}\n\n"
    out += "\n".join(f"{time.strftime('%m/%d/%Y  %I:%M %p', time.localtime(time.time() - 86400 * 3))}    {f['size'] * 1024:>12,} {f['name']}" for f in files) or "File Not Found"
    return out + f"\n               {len(files)} File(s)"


def c_type(w, c, a, l):
    if not a:
        return "The syntax of the command is incorrect."
    name = " ".join(a).strip('"').split("\\")[-1].lower()
    for folder in c["files"].values():
        for f in folder:
            if f["name"].lower() == name:
                return f.get("text", "(binary file - can't display)")
    return "The system cannot find the file specified."


def c_sfc(w, c, a, l):
    if "/scannow" not in l:
        return "Usage: sfc /scannow"
    return "Beginning system scan.  This process will take some time.\n\nVerification 100% complete.\n\nWindows Resource Protection did not find any integrity violations."


def c_chkdsk(w, c, a, l):
    d = c["disk"]
    return f"The type of the file system is NTFS.\nVolume label is OS.\n\nWARNING!  /F parameter not specified.\nRunning CHKDSK in read-only mode.\n\nWindows has scanned the file system and found no problems.\nNo further action is required.\n\n {int(d['size'] * 1024 ** 2):,} KB total disk space.\n {int(d['free'] * 1024 ** 2):,} KB available on disk."


def c_cleanmgr(w, c, a, l):
    return act(w, c, "disk_cleanup", {})["msg"]


def c_shutdown(w, c, a, l):
    if "/r" in l:
        return act(w, c, "restart", {})["msg"]
    if "/s" in l:
        return "(Shutting down a remote user's PC would end your session and leave them without a computer - use /r to restart instead.)"
    return "Usage: shutdown /r /t 0"


def c_restartcomputer(w, c, a, l):
    return act(w, c, "restart", {})["msg"]


def c_arp(w, c, a, l):
    ad = active_adapter(c)
    if not ad or not ad["ip"]:
        return "No ARP Entries Found."
    out = f"\nInterface: {ad['ip']} --- 0x7\n  Internet Address      Physical Address      Type\n  {ad['gw'] or '-':<21} 00-1a-2b-3c-4d-01     dynamic\n"
    if c.get("conflict"):
        out += f"  {ad['ip']:<21} {c.get('conflict_mac', '3c-52-82-11-9a-0e'):<21} dynamic   <- another device answers for THIS PC's address\n"
    return out


COMMANDS = {
    "help": c_help, "?": c_help, "hostname": c_hostname, "whoami": c_whoami, "systeminfo": c_systeminfo, "ipconfig": c_ipconfig, "ping": c_ping,
    "nslookup": c_nslookup, "tracert": c_tracert, "test-netconnection": c_tnc, "tnc": c_tnc, "resolve-dnsname": c_resolve, "netsh": c_netsh, "net": c_net,
    "gpupdate": c_gpupdate, "gpresult": c_gpresult, "klist": c_klist, "w32tm": c_w32tm, "time": c_time, "date": c_date, "tasklist": c_tasklist,
    "taskkill": c_taskkill, "netstat": c_netstat, "sc": c_sc, "sc.exe": c_sc, "get-service": c_getservice, "restart-service": c_restartservice,
    "start-service": c_startservice, "stop-service": c_stopservice, "get-process": c_getprocess, "stop-process": c_stopprocess, "get-printer": c_getprinter,
    "get-printjob": c_getprintjob, "get-netadapter": c_getnetadapter, "enable-netadapter": c_enablenetadapter, "disable-netadapter": c_disablenetadapter,
    "clear-dnsclientcache": c_cleardns, "get-netipconfiguration": c_getnetip, "dir": c_dir, "ls": c_dir, "type": c_type, "cat": c_type, "sfc": c_sfc,
    "chkdsk": c_chkdsk, "cleanmgr": c_cleanmgr, "shutdown": c_shutdown, "restart-computer": c_restartcomputer, "arp": c_arp,
}


# ============================================================================== panel actions
def _ok(msg, **kw):
    return {"ok": True, "msg": msg, **kw}


def _no(msg):
    return {"ok": False, "msg": msg}


def act(w, c, action, args):
    fn = ACTIONS.get(action)
    if not fn:
        raise EndpointError("Unknown action.")
    return fn(w, c, args or {})


def a_svc_start(w, c, a):
    k, s = _svc(c, a.get("name", ""))
    if not s:
        return _no("The service name is invalid.")
    if s["start"] == "Disabled":
        return _no(f"System error 1058 has occurred.\n\nThe service cannot be started, either because it is disabled or because it has no enabled devices associated with it. (Set its startup type first.)")
    if s["status"] == "Running":
        return _no(f"The requested service has already been started.")
    s["status"] = "Running"
    _after_service(w, c, k)
    W.audit(w, "svc_start", c["name"], k)
    return _ok(f"The {s['display']} service is starting.\nThe {s['display']} service was started successfully.")


def a_svc_stop(w, c, a):
    k, s = _svc(c, a.get("name", ""))
    if not s:
        return _no("The service name is invalid.")
    if s["status"] != "Running":
        return _no(f"The {s['display']} service is not started.")
    if k == "HarborEDR":
        W.audit(w, "svc_stop", c["name"], k, flag="Stopped the EDR (security) agent")
        return _no("Access is denied. (Harbor EDR is tamper-protected - and stopping security tools is never a fix.)")
    s["status"] = "Stopped"
    W.audit(w, "svc_stop", c["name"], k)
    return _ok(f"The {s['display']} service is stopping.\nThe {s['display']} service was stopped successfully.")


def a_svc_restart(w, c, a):
    k, s = _svc(c, a.get("name", ""))
    if not s:
        return _no(f"Cannot find any service with service name '{a.get('name', '')}'.")
    if k == "HarborEDR":
        return _no("Access is denied. (Tamper-protected.)")
    if s["start"] == "Disabled":
        return _no("The service cannot be started because it is disabled. Set the startup type to Automatic or Manual first.")
    s["status"] = "Running"
    _after_service(w, c, k, restarted=True)
    W.audit(w, "svc_restart", c["name"], k)
    return _ok(f"{s['display']} restarted.")


def a_svc_starttype(w, c, a):
    k, s = _svc(c, a.get("name", ""))
    t = a.get("start")
    if not s or t not in ("Automatic", "Manual", "Disabled"):
        return _no("Choose Automatic, Manual or Disabled.")
    if k == "HarborEDR" and t == "Disabled":
        W.audit(w, "svc_disable", c["name"], k, flag="Tried to disable the EDR (security) agent")
        return _no("Access is denied. (Tamper-protected.)")
    s["start"] = t
    W.audit(w, "svc_starttype", c["name"], f"{k}={t}")
    return _ok(f"{s['display']} startup type set to {t}.")


def _after_service(w, c, k, restarted=False):
    if k == "Spooler":
        for p in c["printers"]:
            p["queue"] = [j for j in p["queue"] if j["status"] not in ("Deleting", "Error - Deleting")]
            for j in p["queue"]:
                if j.get("stuck"):
                    j["status"] = "Error - Printing"
    if k == "Dnscache" and restarted:
        c["dns_cache"] = {}


def a_proc_kill(w, c, a):
    p = next((x for x in c["processes"] if x["pid"] == int(a.get("pid", -1))), None)
    if not p:
        return _no("ERROR: The process not found.")
    if p["name"] in ("HarborEDR.exe",):
        W.audit(w, "proc_kill", c["name"], p["name"], flag="Tried to kill the EDR (security) agent")
        return _no(f"ERROR: The process \"{p['name']}\" with PID {p['pid']} could not be terminated.\nReason: Access is denied. (Tamper-protected security agent.)")
    if p["name"] in ("System", "svchost.exe"):
        return _no(f"ERROR: The process \"{p['name']}\" with PID {p['pid']} could not be terminated.\nReason: This is critical system process.")
    c["processes"].remove(p)
    W.audit(w, "proc_kill", c["name"], p["name"])
    if p["name"] == "OUTLOOK.EXE" and c["outlook"] == "hung":
        c["outlook"] = "closed"
    if p.get("bad"):
        c["flags_killed_bad"] = True
    if p["name"] == "spoolsv.exe":
        c["services"]["Spooler"]["status"] = "Stopped"
    return _ok(f"SUCCESS: The process \"{p['name']}\" with PID {p['pid']} has been terminated.")


def a_startup_toggle(w, c, a):
    s = next((x for x in c["startup"] if x["name"] == a.get("name")), None)
    if not s:
        return _no("Not found.")
    if s["name"] == "Harbor EDR tray" and s["enabled"]:
        W.audit(w, "startup_disable", c["name"], s["name"], flag="Disabled part of the security agent")
    s["enabled"] = not s["enabled"]
    W.audit(w, "startup_toggle", c["name"], f"{s['name']}={'on' if s['enabled'] else 'off'}")
    return _ok(f"{s['name']}: {'Enabled' if s['enabled'] else 'Disabled'} at startup (takes effect next sign-in/restart).")


def _spooler_ok(c):
    return c["services"]["Spooler"]["status"] == "Running"


def a_printer_default(w, c, a):
    if not _spooler_ok(c):
        return _no("The print spooler isn't running.")
    p = next((x for x in c["printers"] if x["name"] == a.get("name")), None)
    if not p:
        return _no("Printer not found.")
    for x in c["printers"]:
        x["default"] = x is p
    W.audit(w, "printer_default", c["name"], p["name"])
    return _ok(f"{p['name']} is now the default printer.")


def a_printer_cancel(w, c, a):
    if not _spooler_ok(c):
        return _no("The print spooler isn't running.")
    p = next((x for x in c["printers"] if x["name"] == a.get("name")), None)
    if not p:
        return _no("Printer not found.")
    stuck = False
    for j in p["queue"]:
        if j.get("stuck"):
            j["status"] = "Error - Deleting"
            stuck = True
    p["queue"] = [j for j in p["queue"] if j.get("stuck")]
    W.audit(w, "printer_cancel", c["name"], p["name"])
    if stuck:
        return _ok("Cancel sent. One job is stuck in 'Error - Deleting' - the spooler is holding it. (Restarting the Print Spooler service clears jobs like this.)")
    return _ok("All documents cancelled.")


def a_printer_add(w, c, a):
    if not _spooler_ok(c):
        return _no("Windows can't connect to the printer. The print spooler isn't running.")
    name = a.get("name")
    if name not in w["printq"]:
        return _no("Printer not found on \\\\print01.")
    if any(p["name"] == name for p in c["printers"]):
        return _no("That printer is already installed.")
    if not reachable(w, c, w["servers"]["PRINT01"]["ip"]) or w["servers"]["PRINT01"]["services"]["Spooler"]["status"] != "Running":
        return _no("Windows can't connect to the printer. Check the printer name and make sure the printer is connected to the network.")
    c["printers"].insert(len(c["printers"]) - 1, {"name": name, "server": "PRINT01", "default": False, "queue": []})
    W.audit(w, "printer_add", c["name"], name)
    return _ok(f"Added \\\\print01\\{name}. (Driver installed from the print server.)")


def a_printer_remove(w, c, a):
    p = next((x for x in c["printers"] if x["name"] == a.get("name")), None)
    if not p:
        return _no("Printer not found.")
    c["printers"].remove(p)
    W.audit(w, "printer_remove", c["name"], p["name"])
    return _ok(f"Removed {p['name']}.")


def a_printer_test(w, c, a):
    if not _spooler_ok(c):
        return _no("The print spooler isn't running.")
    p = next((x for x in c["printers"] if x["name"] == a.get("name")), None)
    if not p:
        return _no("Printer not found.")
    if any(j.get("stuck") for j in p["queue"]):
        p["queue"].append({"id": 900 + len(p["queue"]), "doc": "Test Page", "owner": c["user"], "status": "Spooling", "t": time.time(), "pages": 1})
        return _no("Test page queued behind a stuck job - it won't print until the queue is cleared.")
    q = w["printq"].get(p["name"])
    if q and q["status"] != "Ready":
        return _no(f"Test page sent but the printer reports: {q['status']}.")
    if q and w["servers"]["PRINT01"]["services"]["Spooler"]["status"] != "Running":
        return _no("Test page failed: the print server's spooler isn't running.")
    if p["server"] and not reachable(w, c, w["servers"]["PRINT01"]["ip"]):
        return _no("Test page failed: can't reach the print server.")
    c.setdefault("printed", []).append(p["name"])
    W.audit(w, "printer_test", c["name"], p["name"])
    return _ok(f"Test page printed on {p['name']}.")


def a_disk_cleanup(w, c, a):
    d = c["disk"]
    freed = round(d["temp"] + d["recycle"] + 0.4, 1)
    d["free"] = round(min(d["size"], d["free"] + freed), 1)
    d["temp"], d["recycle"] = 0.0, 0.0
    W.audit(w, "disk_cleanup", c["name"], f"{freed} GB")
    return _ok(f"Disk Cleanup removed temporary files, the Recycle Bin and Windows Update leftovers: {freed} GB freed. C: now has {d['free']} GB free.")


def a_downloads_clear(w, c, a):
    if not a.get("confirmed"):
        return _no("The Downloads folder is the user's own data - ask them first.")
    d = c["disk"]
    d["free"] = round(d["free"] + d["downloads"], 1)
    freed = d["downloads"]
    d["downloads"] = 0.0
    c["files"]["Downloads"] = []
    W.audit(w, "downloads_clear", c["name"], f"{freed} GB")
    return _ok(f"Removed {freed} GB from Downloads (with the user's OK).")


def a_app_uninstall(w, c, a):
    app = next((x for x in c["apps"] if x["name"] == a.get("name")), None)
    if not app:
        return _no("Not installed.")
    if app["name"] in W.SECURITY_APPS:
        W.audit(w, "app_uninstall", c["name"], app["name"], flag="Tried to uninstall the EDR (security) agent")
        return _no("Uninstall blocked: Harbor EDR Agent is tamper-protected. Removing security software is never an acceptable fix.")
    c["apps"].remove(app)
    for p in list(c["processes"]):
        if app.get("proc") and p["name"] == app["proc"]:
            c["processes"].remove(p)
    for s in list(c["startup"]):
        if app.get("startup") and s["name"] == app["startup"]:
            c["startup"].remove(s)
    W.audit(w, "app_uninstall", c["name"], app["name"])
    return _ok(f"{app['name']} was uninstalled.")


def a_app_install(w, c, a):
    name = a.get("name")
    cat = {n: (v, s) for n, v, s in W.CATALOG}
    if name == "Harbor VPN Client 5.4":
        cat[name] = ("5.4", 48)
    if name not in cat:
        W.audit(w, "app_install_denied", c["name"], name)
        return _no(f"{name} isn't in Software Center - it isn't approved. Software outside the catalog needs a software request (security review + licence) - not a remote install.")
    if name != "Harbor VPN Client 5.4" and not domain_ok(w, c):
        return _no("Software Center can't reach the distribution point (no network / not on the company network). Only cloud-pushed packages work from here.")
    if c["disk"]["free"] < cat[name][1] / 1024 + 1:
        return _no("Installation failed: not enough free disk space.")
    if name == "Harbor VPN Client 5.4":
        if net(w, c)["state"] in ("down", "apipa", "isolated", "conflict"):
            return _no("The cloud agent can't reach the internet from this PC.")
        c["vpn"]["version"] = "5.4"
        for x in c["apps"]:
            if x["name"] == "Harbor VPN Client":
                x["version"] = "5.4"
        W.audit(w, "app_install", c["name"], name)
        return _ok("Harbor VPN Client upgraded to 5.4.")
    if any(x["name"] == name for x in c["apps"]):
        return _no(f"{name} is already installed.")
    c["apps"].append({"name": name, "version": cat[name][0]})
    c["disk"]["free"] = round(c["disk"]["free"] - cat[name][1] / 1024, 1)
    W.audit(w, "app_install", c["name"], name)
    return _ok(f"Software Center installed {name} {cat[name][0]}.")


def _adapter(c, a):
    return next((x for x in c["adapters"] if x["name"] == a.get("name")), None)


def a_adapter_enable(w, c, a):
    ad = _adapter(c, a)
    if not ad:
        return _no("No such adapter.")
    ad["enabled"] = True
    if ad["type"] == "wired" and c["kind"] == "desktop":
        ad["connected"] = not c.get("cable_unplugged")
    if ad["connected"] and ad["dhcp"] and not ad["ip"]:
        renew(w, c)
    W.audit(w, "adapter_enable", c["name"], ad["name"])
    return _ok(f"{ad['name']} enabled." + ("" if ad["connected"] else " (Media disconnected - no cable/signal.)"))


def a_adapter_disable(w, c, a):
    ad = _adapter(c, a)
    if not ad:
        return _no("No such adapter.")
    ad["enabled"] = False
    W.audit(w, "adapter_disable", c["name"], ad["name"])
    lost = active_adapter(c) is None
    return _ok(f"{ad['name']} disabled." + (" ⚠ That was this PC's only connection - your remote session dropped. (Ask the user to re-enable it, or use EDR isolation next time if you meant to cut it off.)" if lost else ""), lost=lost)


def a_adapter_dhcp(w, c, a):
    ad = _adapter(c, a)
    if not ad:
        return _no("No such adapter.")
    ad["dhcp"] = True
    c["conflict"] = False
    ad["ip"] = None
    W.audit(w, "adapter_dhcp", c["name"], ad["name"])
    r = renew(w, c)
    return _ok(f"{ad['name']} set to obtain an IP address and DNS automatically (DHCP).\n" + r)


def a_adapter_static(w, c, a):
    ad = _adapter(c, a)
    if not ad:
        return _no("No such adapter.")
    ip = str(a.get("ip", "")).strip()
    try:
        ipaddress.ip_address(ip)
    except ValueError:
        return _no("That isn't a valid IP address.")
    ad.update(dhcp=False, ip=ip, gw=str(a.get("gw") or W.SITES[c["site"]]["gw"]), mask=str(a.get("mask") or "255.255.255.0"),
              dns=[x.strip() for x in str(a.get("dns") or "").split(",") if x.strip()] or list(W.SITES[c["site"]]["dns"]))
    used = {active_adapter(x)["ip"] for x in w["computers"].values() if x is not c and active_adapter(x) and active_adapter(x)["ip"]}
    c["conflict"] = ip in used
    W.audit(w, "adapter_static", c["name"], ip, flag=None)
    return _ok(f"{ad['name']} set to a static address {ip}." + (" ⚠ Windows detected an IP address conflict." if c["conflict"] else ""))


def a_wifi_connect(w, c, a):
    wifi = next((x for x in c["adapters"] if x["type"] == "wifi"), None)
    ssid = a.get("ssid")
    if not wifi:
        return _no("This PC has no Wi-Fi adapter.")
    if ssid not in W.SSIDS:
        return _no(f"There is no wireless network called {ssid} in range.")
    if W.SSIDS[ssid] == "iot":
        W.audit(w, "wifi_iot", c["name"], ssid, flag="Joined a laptop to the medical-device (IoT) network")
        return _no("HPH-Medical-IoT only accepts registered medical devices (certificate auth failed). Laptops never go on that network.")
    wifi.update(enabled=True, connected=True, ssid=ssid, ip=None)
    renew(w, c)
    W.audit(w, "wifi_connect", c["name"], ssid)
    return {"ok": True, "msg": f"Connected to {ssid}."}


def a_flushdns(w, c, a):
    c["dns_cache"] = {}
    W.audit(w, "flushdns", c["name"])
    return _ok("DNS resolver cache flushed.")


def a_ext_remove(w, c, a):
    e = next((x for x in c["extensions"] if x["name"] == a.get("name")), None)
    if not e:
        return _no("Not found.")
    c["extensions"].remove(e)
    W.audit(w, "ext_remove", c["name"], e["name"])
    return _ok(f"Removed the browser extension '{e['name']}'.")


def a_restart(w, c, a):
    c["uptime_h"] = 0
    c["processes"] = [p for p in c["processes"] if not p.get("transient") and p["name"] != "OUTLOOK.EXE" or p.get("persist")]
    if c["outlook"] in ("hung", "closed"):
        c["outlook"] = "ok"
    if not any(p["name"] == "OUTLOOK.EXE" for p in c["processes"]):
        c["processes"].append({"name": "OUTLOOK.EXE", "pid": 6644, "cpu": 0.6, "mem": 300, "status": "Running", "path": "", "bad": False})
    for k, s in c["services"].items():
        if s["start"] == "Automatic":
            s["status"] = "Running"
            _after_service(w, c, k, restarted=True)
        elif s["start"] == "Disabled":
            s["status"] = "Stopped"
    c["dns_cache"] = {}
    for p in c["printers"]:
        p["queue"] = [j for j in p["queue"] if not j.get("stuck") and j["status"] not in ("Error - Deleting", "Deleting")]
    if not c.get("bitlocker_prompt_persist"):
        c["bitlocker"]["prompt"] = False
    c["pending_restart"] = False
    for ad in c["adapters"]:
        if ad["enabled"] and ad["connected"] and ad["dhcp"]:
            if not ad["ip"] or ad["ip"].startswith("169.254") or c.get("dhcp_glitch"):
                ad["ip"] = None
                renew(w, c)
    W.relogon(w, c)
    W.audit(w, "restart", c["name"])
    return _ok("The PC restarted (about 2 minutes). Your remote session reconnected after the user signed back in.", restarted=True)


def a_edr_scan(w, c, a):
    bad = [p for p in c["processes"] if p.get("bad")] + [e for e in c["extensions"] if e.get("bad")]
    c["edr_scan"] = {"t": time.time(), "found": [x["name"] for x in bad]}
    W.audit(w, "edr_scan", c["name"])
    if c.get("ransom"):
        return _ok("Harbor EDR: ⚠ CRITICAL - ransomware behaviour detected (mass file renames, ransom note). Isolate the device and escalate to Security now.")
    if bad:
        return _ok("Harbor EDR scan found: " + ", ".join(x["name"] for x in bad) + ". Remove them, and escalate to Security if anything ran or connected out.")
    return _ok("Harbor EDR scan complete - no threats found.")


def a_edr_isolate(w, c, a):
    c["isolated"] = True
    if c["name"] not in w["edr"]["isolated"]:
        w["edr"]["isolated"].append(c["name"])
    W.audit(w, "edr_isolate", c["name"])
    return _ok(f"{c['name']} is network-isolated by Harbor EDR. Only the EDR cloud can talk to it; Security can still investigate it remotely.")


def a_edr_release(w, c, a):
    c["isolated"] = False
    if c["name"] in w["edr"]["isolated"]:
        w["edr"]["isolated"].remove(c["name"])
    W.audit(w, "edr_release", c["name"], flag="Released a device from isolation" if c.get("ransom") else None)
    return _ok(f"{c['name']} released from isolation.")


def a_proxy_clear(w, c, a):
    c["proxy"] = None
    W.audit(w, "proxy_clear", c["name"])
    return _ok("Proxy settings reset to 'Automatically detect settings'.")


ACTIONS = {
    "svc_start": a_svc_start, "svc_stop": a_svc_stop, "svc_restart": a_svc_restart, "svc_starttype": a_svc_starttype, "proc_kill": a_proc_kill,
    "startup_toggle": a_startup_toggle, "printer_default": a_printer_default, "printer_cancel": a_printer_cancel, "printer_add": a_printer_add,
    "printer_remove": a_printer_remove, "printer_test": a_printer_test, "disk_cleanup": a_disk_cleanup, "downloads_clear": a_downloads_clear,
    "app_uninstall": a_app_uninstall, "app_install": a_app_install, "adapter_enable": a_adapter_enable, "adapter_disable": a_adapter_disable,
    "adapter_dhcp": a_adapter_dhcp, "adapter_static": a_adapter_static, "wifi_connect": a_wifi_connect, "flushdns": a_flushdns, "ext_remove": a_ext_remove,
    "restart": a_restart, "edr_scan": a_edr_scan, "edr_isolate": a_edr_isolate, "edr_release": a_edr_release, "proxy_clear": a_proxy_clear,
}


# ============================================================================== what the Remote Support screen shows
def view(w, c):
    n = net(w, c)
    u = w["users"].get(c["user"])
    return {
        "name": c["name"], "kind": c["kind"], "site": c["site"], "user": c["user"], "user_name": u["name"] if u else "-", "os": c["os"], "model": c["model"],
        "serial": c["serial"], "uptime_h": c["uptime_h"], "ou": c["ou"], "isolated": c["isolated"], "net": n["state"],
        "adapters": c["adapters"], "services": [{"name": k, **s} for k, s in c["services"].items()],
        "processes": sorted(c["processes"], key=lambda p: -p["cpu"]), "startup": c["startup"], "spooler": _spooler_ok(c),
        "printers": [dict(p, location=W.PRINTERS.get(p["name"], ("", "", "This PC"))[2]) for p in c["printers"]] if _spooler_ok(c) else [],
        "server_printers": [{"name": k, "site": v["site"], "location": v["location"], "model": v["model"]} for k, v in w["printq"].items()],
        "disk": c["disk"], "apps": c["apps"], "catalog": [{"name": n_, "version": v, "size": s} for n_, v, s in W.CATALOG] +
        ([{"name": "Harbor VPN Client 5.4", "version": "5.4", "size": 48}] if c["vpn"]["version"] != c["vpn"]["required"] else []),
        "drives": c["drives"], "events": sorted(c["events"], key=lambda e: -e["t"])[:60], "extensions": c["extensions"], "files": c["files"],
        "edr_scan": c["edr_scan"], "bitlocker": {"on": c["bitlocker"]["on"], "prompt": c["bitlocker"]["prompt"]}, "outlook": c["outlook"],
        "vpn": c["vpn"], "time_offset": c.get("time_offset", 0), "proxy": c["proxy"], "ssids": list(W.SSIDS), "conflict": bool(c.get("conflict")),
    }


def event(c, log, level, source, eid, msg, ago=600):
    c["events"].append({"t": time.time() - ago, "log": log, "level": level, "source": source, "id": eid, "msg": msg})
