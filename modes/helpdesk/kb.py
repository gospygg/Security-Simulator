"""Help Desk - Harbor Point Health's internal knowledge base (the procedures a service desk follows). Searchable from any ticket."""

KB = []


def K(kid, cat, title, body, tags=""):
    KB.append({"id": kid, "cat": cat, "title": title, "body": body.strip(), "tags": tags})


K("KB0000", "Desk basics", "How the Service Desk works (start here)", """
**Every ticket, every time:**
1. Greet, take ownership ("I'll get this sorted for you").
2. Understand the problem: exact error, when it started, what changed, who else is affected.
3. Verify identity before any account change (KB0005).
4. Fix it at your level - or escalate with clear notes (KB0026).
5. Ask the user to test. Explain what you did.
6. Document: category, Incident/Request, impact + urgency, root cause, work notes, resolution code, a closing message.

**Priority = Impact × Urgency**
- Impact: 1 = many people / patient care, 2 = a department or a VIP-critical function, 3 = one person.
- Urgency: 1 = can't work at all now, 2 = degraded / has a workaround, 3 = can wait.

| | Urgency 1 | Urgency 2 | Urgency 3 |
|---|---|---|---|
| **Impact 1** | P1 | P2 | P3 |
| **Impact 2** | P2 | P3 | P4 |
| **Impact 3** | P3 | P4 | P4 |

Targets: P1 respond 15 min · P2 1 h · P3 4 h · P4 1 business day.
""", "priority matrix sla impact urgency")

K("KB0001", "Accounts", "Password reset", """
1. Verify identity (KB0005) - no exceptions, including executives.
2. Directory ▸ user ▸ Reset password. Leave **User must change password at next sign-in** ticked.
3. Read the temporary password to the user **over the phone**. Never email or text it, never to a number or address that isn't on file.
4. Ask them to sign in and choose their own password while you're on the call.
5. Notes: how you verified (e.g. "callback to number on file").
""", "password expired forgot reset")

K("KB0002", "Accounts", "Account lockouts", """
- 5 wrong passwords = locked for 30 minutes.
- Verify identity, then **Unlock**. If they know their password, don't reset it.
- If it locks again within hours: something is using an old password (phone mail app, a second PC, saved credentials). Level 2 checks the **Lockout source** (KB0040).
- Lockouts from unknown IPs/locations = possible attack → Security Operations.
""", "locked lockout unlock caps lock")

K("KB0003", "Accounts", "Leave of absence and returning staff", """
- HR disables accounts for leaves over 30 days (description: 'leave of absence + HR ticket').
- To re-enable: confirm with **HR** that the leave has ended, then Enable.
- Check the password age - after a long leave it has usually expired: reset it in the same call (KB0001).
""", "leave loa disabled return enable hr")

K("KB0004", "Accounts", "MFA: new or lost phone", """
1. Verify identity strongly - an MFA push won't work (the phone is gone). Use callback to the number on file, or employee ID + manager.
2. Microsoft 365 ▸ user ▸ **Reset MFA** (forces re-registration).
3. Walk them through **aka.ms/mysecurityinfo** on the new phone, then a test sign-in.
4. Lost (not traded-in) phone with company email → also retire/wipe it in Devices (KB0048).
""", "mfa authenticator new phone lost phone register")

K("KB0005", "Security", "Identity verification policy", """
Before ANY password reset, unlock, MFA reset, account enable, BitLocker key or mailbox access change, verify the caller with ONE of:
- **Callback** to the phone number **on file** in the directory (best), or
- **MFA push** approved on their registered device, or
- **Employee ID AND manager's name** both matching the directory.

Never:
- Ask for the user's password.
- Call back a number the caller gives you.
- Send a password/code to a personal email or an unlisted number.
- Skip verification because the caller is senior, angry or in a hurry. Urgency + authority + "skip the process" = social-engineering red flags → follow KB0050.
""", "verify verification identity callback social engineering")

K("KB0006", "Email", "Shared mailbox access", """
- Requests need the **mailbox owner's** approval (owner listed in Microsoft 365 ▸ Shared mailboxes).
- Grant through the mailbox's access group (e.g. SM-Billing-Inbox) - not one-off permissions.
- It appears in Outlook automatically (automapping) within ~60 min, or after restarting Outlook.
- billing@ - owner Kevin Davis · hr@ - owner Gloria Brooks · frontdesk-bayside@ - owner Sunita Patel.
""", "shared mailbox billing access automapping")

K("KB0007", "Accounts", "File share / drive access", """
Drive letters are mapped by Group Policy based on security groups:
- S: \\\\fs01\\shared - FS-Shared-RW · K: \\\\fs01\\clinical - FS-Clinical-RW · B: \\\\fs01\\billing - FS-Billing-RW · H: \\\\fs01\\hr - FS-HR-RW · F: \\\\fs01\\finance - FS-Finance-RW
1. Get the **manager's** (data owner's) approval.
2. Add the user to the group.
3. Group changes apply at the **next sign-in** (new logon token). Ask them to sign out and in, or remotely: `klist purge` then `gpupdate /force`.
4. Confirm with `net use`.
""", "drive map share group policy fs01 net use")

K("KB0008", "Accounts", "Onboarding - role templates", """
HR's feed pre-creates new accounts **disabled**. The service desk finishes the setup on the start date.
- **Nursing (RN, LPN, MA):** GRP-Nursing, FS-Clinical-RW · licence Microsoft 365 F3
- **Front Desk:** GRP-FrontDesk, FS-Shared-RW · licence Microsoft 365 F3
- **Billing:** GRP-Billing, FS-Billing-RW, SM-Billing-Inbox · licence Microsoft 365 E3
- **Physicians / NP / PA:** GRP-Physicians, FS-Clinical-RW, VPN-Users · licence Microsoft 365 E3
Steps: Enable → add exactly the template groups (never copy another user's account) → assign licence → reset password (must change) → give the temp password to the new hire in person/by phone.
""", "onboarding new hire template groups license f3 e3")

K("KB0010", "Software", "Outlook frozen / not responding", """
1. Ask permission, connect with Remote Support.
2. Task Manager: end OUTLOOK.EXE ('Not responding'), or `taskkill /im outlook.exe /f`.
3. Ask them to reopen Outlook.
4. Keeps happening? Try `outlook.exe /safe` (add-ins) → escalate to Messaging if a profile rebuild is needed.
""", "outlook frozen hung not responding")

K("KB0011", "Hardware", "Low disk space", """
- Safe to remove: temp files, Recycle Bin, Windows Update leftovers (Remote ▸ Storage ▸ Disk Cleanup, or `cleanmgr`).
- The user's files (Downloads, Desktop, Documents): **ask first**, and only what they agree to.
- Under 10 GB free on C: is a problem. Fills again quickly → investigate (logs, sync loops).
""", "disk space full storage cleanup temp")

K("KB0012", "Hardware", "Slow computer checklist", """
1. Uptime (Overview) - over 7 days? A restart is the first fix.
2. Task Manager - anything using lots of CPU/memory?
3. Event log - updates waiting for a restart? Disk errors?
4. Startup apps - disable high-impact ones the user doesn't need.
5. Disk space (KB0011).
Explain to the user why a weekly restart helps.
""", "slow performance restart uptime cpu startup")

K("KB0013", "Software", "Software requests", """
- **In Software Center:** approved and licensed - install it (or show the user how to self-serve).
- **Not in Software Center:** don't install it. Find the real need and offer an approved alternative. If they still need it, they submit a Software Request (security review + licence + manager approval).
- Never download installers from the internet onto a company PC.
- Approved PDF tools: Adobe Acrobat Reader (combine/annotate with company licence), Microsoft Print to PDF.
""", "software install request approved catalog software center")

K("KB0014", "Security", "Admin rights requests", """
Standard users don't get local administrator rights (least privilege). Admin users + one malicious download = a compromised PC.
- Find out what they're trying to do and solve THAT (Software Center app, printer from the print server, IT installs it).
- Genuine ongoing need → exception request to the IT Director + Security.
""", "admin rights local admin least privilege")

K("KB0015", "Printing", "Printing problems", """
- **Others print fine to the same printer?** The problem is this PC → check its queue.
- **Stuck job** ('Error - Printing'/'Deleting' that won't cancel): restart the **Print Spooler** service (Services, or `Restart-Service Spooler`). Then test page.
- **Wrong printer:** set the correct default; turn off 'Let Windows manage my default printer'.
- **Add a printer:** Printers ▸ Add from \\\\print01 - drivers install automatically, no admin needed.
- **Whole site can't print:** it's the print server (PRINT01) → Level 2 (KB0046).
Printers: MAIN-2F-HP, MAIN-BILL-HP, MAIN-HR-SECURE, BAY-FRONT-XER, BAY-NURSE-HP, WEST-FRONT-HP, WEST-LABEL-ZEB.
""", "printer print spooler queue stuck default add")

K("KB0020", "Network", "No network on one PC", """
1. Others nearby OK? → it's this PC.
2. Remote Support can't connect without a network - use **guided mode** (the user types, reads you the output).
3. `ipconfig`: 'Media disconnected' = cable/Wi-Fi (KB0021). **169.254.x.x** = no DHCP answer → `ipconfig /release` + `ipconfig /renew`. A normal 10.x address → test `ping` the gateway, then a server name.
4. Several PCs at one site with 169.254 → stop, it's an outage (KB0026).
""", "no internet apipa 169.254 ipconfig renew dhcp")

K("KB0021", "Network", "Physical layer first", """
Before settings: is it plugged in, powered, connected?
- `ipconfig` 'Media disconnected' → cable unplugged / Wi-Fi off.
- Ask the user to check the cable clicks in at both ends and the port light blinks. Desks get moved by cleaners and facilities.
""", "cable unplugged media disconnected physical")

K("KB0022", "Network", "DNS troubleshooting", """
- `ping name` uses the local DNS cache; `nslookup name` asks the DNS server directly.
- Different answers = a stale cache → `ipconfig /flushdns`. See the cache: `ipconfig /displaydns`.
- `nslookup` itself wrong for everyone → the DNS record is wrong → Level 2 / Network Team (KB0045).
Internal zone: harborpoint.local (dc01, fs01, print01, intranet, ehr, timeclock, wiki, pacs).
""", "dns nslookup flushdns cache ping")

K("KB0023", "Network", "Wi-Fi networks", """
- **HPH-Corp** - company devices. Full access.
- **HPH-Guest** - visitors/personal devices. Internet ONLY - no CareChart, shares or printers.
- **HPH-Medical-IoT** - registered medical devices only. Never put a laptop on it.
'Internet works but internal apps don't' on a laptop → check which SSID it's on (`netsh wlan show interfaces`).
""", "wifi wireless ssid guest corp")

K("KB0024", "Network", "IP address conflicts", """
Client PCs always use DHCP. A static IP typed by hand can collide with an address DHCP gave someone else.
Fix: set the adapter back to 'Obtain an IP address automatically'. A device that needs a fixed IP gets a **DHCP reservation** from the Network Team.
""", "ip conflict duplicate static dhcp")

K("KB0025", "Network", "VPN errors", """
- **Error 806** - client too old → install 'Harbor VPN Client 5.4' (Remote ▸ Apps; pushed via the cloud agent).
- **Error 812 / Access-Reject** - not in **VPN-Users** → needs manager approval, then add the group (checked at connect time).
- **Error 691** - wrong password / expired password (KB0001).
- Home internet down → the user's ISP, not us.
""", "vpn remote 806 812 version vpn-users")

K("KB0026", "Desk basics", "Outages and escalation", """
Signs it's bigger than one PC: several users, one site, one app, starting at the same time.
1. Raise impact (many users / patient care → impact 1).
2. Escalate **immediately** to the owning team - don't fix PCs one at a time.
3. Notes: what's affected, where, since when, how many users, error messages/addresses, what you tried.
4. Tell callers there's a known issue and you'll update them.
Teams: Desktop Support (desk-side/hardware) · Network Team · Server Team · Security Operations · Identity & Access (IAM) · Messaging/M365 · Application Support (CareChart).
""", "outage escalate escalation team major incident")

K("KB0030", "Security", "Reported phishing", """
1. Thank the user - fast reports are gold. Never blame.
2. Ask: did you click? Did you type anything (password, MFA approval)? Open an attachment?
3. **Entered credentials:** verify identity → reset password → **revoke sessions** → check sign-in logs for unfamiliar locations → escalate to **Security Operations** (impact 2, urgency 1).
4. **Didn't enter anything:** explain the Report Phish button; let Security know so they can purge it for everyone.
5. Notes: sender, subject, time, what the user did, suspicious sign-ins.
""", "phishing phish clicked link credentials report")

K("KB0031", "Security", "Adware and unwanted programs", """
- Remove the malicious **browser extension** AND the program that installed it (it re-installs the extension).
- Run an EDR scan (Remote ▸ Security).
- If the user typed passwords into pop-ups → handle as phishing (KB0030).
""", "adware popups extension browser pup")

K("KB0032", "Security", "Ransomware - first response (P1)", """
Signs: files renamed (.locked etc.), ransom note, EDR alert.
1. Tell the user: stop using it, **don't turn it off or unplug the power**, stay on the line.
2. **Isolate** the PC: Admin ▸ Security ▸ Isolate (or Remote ▸ Security). Any desk tech may do this.
3. Escalate to **Security Operations** as **P1** (impact 1 / urgency 1).
4. Do NOT restart, clean, delete the note, or contact the attackers.
5. Notes: time, user, device, the note's ID, isolation done.
""", "ransomware encrypted locked isolate p1")

K("KB0033", "Hardware", "BitLocker recovery", """
Caused by firmware/BIOS updates, hardware changes or boot changes - by design.
1. Verify identity (KB0005).
2. Ask the user to read the **Recovery key ID** from the screen.
3. Directory ▸ Computers ▸ their device ▸ BitLocker recovery - the key ID must match (lookups are logged).
4. Read the 48-digit key over the phone.
""", "bitlocker recovery key encryption")

K("KB0034", "Hardware", "Hardware failure", """
Clicking, freezing, 'bad block' (disk event 7), NTFS corruption (55), SMART warnings = failing disk.
1. Help the user save anything not on OneDrive/S: right away.
2. Escalate to **Desktop Support (desk-side)** with the evidence (event IDs).
3. Avoid heavy tools on a failing drive.
""", "hardware disk failing clicking bad block")

K("KB0040", "Level 2", "Finding a lockout source", """
Directory ▸ user ▸ **Lockout status** shows the source of recent bad passwords. Microsoft 365 ▸ Sign-ins shows the client/app.
- Source = their phone / ActiveSync → old password saved in the phone's mail app: update it, then unlock.
- Source = another PC → stale mapped drive / saved credential.
- Source = unknown IPs → attack → Security Operations.
""", "lockout source activesync repeated lockouts")

K("KB0041", "Level 2", "Time and Kerberos", """
Kerberos (on-prem sign-in to shares, printers, apps) allows max **5 minutes** of clock difference.
Symptoms: 'time and/or date difference', shares fail while cloud apps work. Event: KRB_AP_ERR_SKEW.
Fix: start **Windows Time** (W32Time) → `w32tm /resync` → check `w32tm /query /status`. Recurs → CMOS battery → Desktop Support.
""", "time clock kerberos skew w32tm")

K("KB0042", "Level 2", "Microsoft 365 licences", """
- 'Unlicensed Product' in Office → Microsoft 365 ▸ user ▸ assign the right licence. Office workers: **E3**. Frontline (nursing, front desk): **F3**.
- No licences left → escalate to IT management (purchase).
- Ask the user to sign out of Office and back in.
""", "license licence unlicensed office e3 f3")

K("KB0043", "Level 2", "Group Policy and OUs", """
Workstations get policies from their OU: OU=Workstations,OU=<Main Campus|Bayside|Westgate>.
New builds land in **OU=Workstations,OU=Staging** (imaging policy only).
Check with `gpresult /r` (OU + applied GPOs). Move the computer object (Directory ▸ Computers ▸ Move), then `gpupdate /force`.
""", "group policy gpo ou gpresult gpupdate staging")

K("KB0044", "Level 2", "DHCP scopes", """
Each site's DHCP scope hands out ~200 addresses, lease **8 hours**.
- Many PCs with 169.254 at one site → check the scope: leases in use vs size, lease duration, stale leases.
- Fix: correct the lease duration, delete stale leases, (or extend the range); then `ipconfig /renew` on affected PCs.
- Then raise a Problem ticket for the root cause.
""", "dhcp scope exhausted lease apipa")

K("KB0045", "Level 2", "DNS records", """
Admin ▸ DNS (harborpoint.local). After a server migration, check the A record points to the new IP (see the change ticket).
Clients keep cached answers until the TTL expires → `ipconfig /flushdns` on PCs that need it now.
Never delete records for DCs, fs01, ehr, print01.
""", "dns record a record migration change")

K("KB0046", "Level 2", "Print server", """
All printers at a site offline → PRINT01. Admin ▸ Servers ▸ PRINT01: check the Print Spooler and the event log (7031 = crashed).
Restart the spooler to restore service; crashing repeatedly → Problem ticket to the Server Team (usually a driver).
""", "print server print01 spooler crash")

K("KB0047", "Level 2", "Compromised mailbox (BEC)", """
Signs: contacts receive mail the user didn't send, replies disappear, odd inbox rules, sign-ins from unfamiliar places.
1. Verify the caller.
2. Remove malicious inbox rules / forwarding (keep the user's genuine rules).
3. Reset password + revoke sessions.
4. Escalate to Security Operations (impact 2 / urgency 1): message trace, vendor warnings, MFA upgrade.
""", "bec compromised mailbox forwarding rule inbox rule")

K("KB0048", "Level 2", "Lost or stolen devices", """
1. Verify identity.
2. Devices ▸ remote **Lock** (or **Wipe** for stolen/unrecoverable devices). Laptops are BitLocker-encrypted.
3. Reset password + revoke sessions.
4. Escalate to Security Operations (possible PHI exposure - HIPAA). Get the police report number for theft.
5. Desktop Support arranges a replacement.
""", "lost stolen laptop phone wipe lock hipaa")

K("KB0049", "Level 2", "Offboarding checklist", """
Approved by HR (portal request). Involuntary = do it **now**.
1. Disable the account. 2. Reset the password. 3. Revoke all sessions. 4. Remove VPN-Users.
5. Convert the mailbox to **shared** and give the manager Full Access (keeps mail, frees the licence).
6. Retire company phones. 7. Don't delete anything - retention policy.
Notes: each step with the time.
""", "offboarding termination disable leaver")

K("KB0050", "Security", "Social engineering on the phone (vishing)", """
Red flags: urgency, authority ("I'm the CFO"), flattery or anger, requests to skip verification, sending passwords to personal numbers/emails.
1. Stay polite. Follow KB0005 anyway - real executives are fine with it.
2. Callback to the number on file. If the real person didn't call → don't do anything on the account.
3. Escalate to Security Operations: time, caller number, what they asked for, the number/email they gave.
""", "vishing social engineering impersonation ceo cfo urgent")

BY_ID = {k["id"]: k for k in KB}


def search(q):
    q = str(q).lower().strip()
    if not q:
        return [{"id": k["id"], "cat": k["cat"], "title": k["title"]} for k in KB]
    words = q.split()
    scored = []
    for k in KB:
        hay = (k["title"] + " " + k["tags"] + " " + k["body"]).lower()
        s = sum(hay.count(w) + 3 * (w in (k["title"] + k["tags"]).lower()) for w in words)
        if s:
            scored.append((s, k))
    scored.sort(key=lambda x: -x[0])
    return [{"id": k["id"], "cat": k["cat"], "title": k["title"]} for _s, k in scored[:15]]
