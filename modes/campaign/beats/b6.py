"""Act 2, beat 16 - First Contact (digital forensics, timeline desk). The super-timeline of KST-FIN-022's disk image: how the ISO arrived, what
ran, how it persisted, the Kerberoasting, and - if Act 1 let data leave - the staging of AP_Oct.zip. Plus the acquisition record: verify the image.
Reads a3_exfil."""
from .. import world as W
from ..util import F_select, F_checks, F_radio, F_area, g_eq, g_checks, g_keywords
from . import tabs as T

META = {"id": "b6", "n": 16, "title": "First Contact", "desk": "tabs", "where": "Digital forensics", "clock": "Wed 14 Oct · 14:00 CDT",
        "from": "Marcus Bell, Ironbark Response (DFIR retainer)", "role": "Forensic analyst",
        "brief": "Ironbark imaged KST-FIN-022 - Kim Pham's laptop, patient zero for the loader - and built a super-timeline from it: file system, prefetch, "
                 "registry, event logs and browser history, all in one list. Marcus wants the story of that laptop, minute by minute, and he wants you to "
                 "check the image is sound before you trust any of it.",
        "objectives": ["Verify the disk image before you rely on it", "Find when and how the ISO arrived", "Find what ran first", "Find every persistence mechanism",
                       "Find how the service tickets were requested", "Find out whether data was staged to leave"]}
ISO = "Invoice_INV-20417.iso"


def timeline(F):
    ex = F.get("a3_exfil")
    rows = [
        ("2026-10-02 19:06:40", "Outlook", "E-mail received", f"From {W.PHISH_FROM} - 'Missed delivery - invoice INV-20417 overdue' - attachment {ISO} (1.8 MB)"),
        ("2026-10-05 15:12:51", "$MFT", "File created", f"C:\\Users\\kpham\\Downloads\\{ISO} (saved by OUTLOOK.EXE)"),
        ("2026-10-05 15:12:51", "$UsnJrnl", "File created", f"{ISO} - Zone.Identifier stream written (ZoneId=3, internet)"),
        ("2026-10-05 15:14:00", "EVTX", "Microsoft-Windows-VHDMP 1", f"Virtual disk {ISO} surfaced as drive E:"),
        ("2026-10-05 15:14:02", "LNK", "Shortcut opened", "E:\\Invoice_INV-20417.lnk - target: C:\\Windows\\System32\\cmd.exe /c start /min rundll32.exe E:\\data\\tide.dll,Start"),
        ("2026-10-05 15:14:09", "Prefetch", "First run", "CMD.EXE-0BD30981.pf"),
        ("2026-10-05 15:14:10", "Prefetch", "First run", "RUNDLL32.EXE-EF2C0E4C.pf - loaded E:\\DATA\\TIDE.DLL"),
        ("2026-10-05 15:14:14", "EVTX", "Sysmon 3", f"rundll32.exe → {W.C2_IP}:80 ({W.C2_DOMAIN})"),
        ("2026-10-05 15:14:16", "$MFT", "File created", "C:\\Users\\kpham\\AppData\\Roaming\\TideSync\\tide.dll (no Zone.Identifier)"),
        ("2026-10-05 15:14:16", "Registry", "Value set", "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run\\TideSync = rundll32.exe C:\\Users\\kpham\\AppData\\Roaming\\TideSync\\tide.dll,Start"),
        ("2026-10-05 15:20:44", "Browser", "Visit", "https://outlook.office.example/mail/"),
        ("2026-10-05 16:02:19", "Browser", "Visit", "https://kestrel.sharepoint.example/sites/finance/AP"),
        ("2026-10-06 02:41:55", "EVTX", "PowerShell 4104", "Script block: Get-ADUser -Filter {ServicePrincipalName -like '*'} -Properties ServicePrincipalName"),
        ("2026-10-06 02:42:01", "EVTX", "PowerShell 4104", "Script block: Add-Type -AssemblyName System.IdentityModel; New-Object System.IdentityModel.Tokens.KerberosRequestorSecurityToken "
                                                         "-ArgumentList 'HTTP/routemaster.kestrel.example' (repeated for 3 SPNs)"),
        ("2026-10-06 02:42:09", "$MFT", "File created", "C:\\ProgramData\\TideSync\\t.kirbi.txt (6 KB) - deleted 02:44"),
        ("2026-10-06 03:05:12", "$MFT", "File created", "C:\\ProgramData\\TideSync\\tide.dll"),
        ("2026-10-06 03:05:14", "EVTX", "TaskScheduler 106", "Task registered: \\Microsoft\\Windows\\TideSync\\Update (every 4 hours) - rundll32.exe C:\\ProgramData\\TideSync\\tide.dll,Start"),
        ("2026-10-06 08:12:03", "Prefetch", "Run", "OUTLOOK.EXE-1A2B3C4D.pf"),
        ("2026-10-06 13:31:40", "EVTX", "Microsoft-Windows-Security 4624", "Logon type 2 - kpham (Kim arriving at work)" if not ex else "Logon type 2 - kpham"),
    ]
    if ex:
        rows += [("2026-10-06 18:09:12", "$MFT", "File created", "C:\\ProgramData\\TideSync\\stage\\AP_Oct.zip (1.2 MB)"),
                 ("2026-10-06 18:09:10", "$MFT", "File read", "C:\\Users\\kpham\\Documents\\AP\\Vendor bank details Oct.xlsx; Remittances 2026-10.xlsx; +6 more .xlsx"),
                 ("2026-10-06 18:11:33", "EVTX", "Sysmon 3", f"rundll32.exe → {W.C2_IP}:80 - 1.2 MB sent (POST /api/v2/upload)"),
                 ("2026-10-06 18:12:40", "$MFT", "File deleted", "C:\\ProgramData\\TideSync\\stage\\AP_Oct.zip"),
                 ("2026-10-06 18:31:02", "EDR", "Host isolated", "KST-FIN-022 isolated by the SOC")]
    else:
        rows += [("2026-10-06 13:32:00", "EDR", "Host isolated", "KST-FIN-022 isolated by the SOC" if F.get("a1_isolated") else "C2 blocked; host isolated later by the SOC")]
    rows.sort()
    return [{"cells": list(r), "pin": "KST-FIN-022 " + " | ".join(r)} for r in rows]


ACQ = {"title": "Acquisition record - KST-FIN-022 (Ironbark case IB-2026-0412)", "kind": "table", "cols": ["Field", "Value"], "rows": [
    ["Device", "Dell Latitude 5440, service tag 7HQ2LX3, 512 GB NVMe"], ["Collected by", "Marcus Bell (Ironbark), with Mike Tran (Kestrel IT) as witness"],
    ["Collected", "2026-10-08 09:40 CDT - laptop powered off after a memory capture"], ["Method", "Hardware write blocker; FTK Imager 4.7, E01 format"],
    ["SHA-256 at acquisition", "9f2c51e07b0d6a4c1b83e5f2a90d7c3e48b61f0a2d95c8e7b4a1f3d6c0e92b57"],
    ["SHA-256 verified today (working copy)", "9f2c51e07b0d6a4c1b83e5f2a90d7c3e48b61f0a2d95c8e7b4a1f3d6c0e92b57"],
    ["Chain of custody", "Evidence bag KST-EV-0031; transferred to Ironbark lab 2026-10-08 14:00 (signed); stored in safe B"]]}
REPORT = [
    F_radio("hash", "Can you rely on the image?", ["Yes - the working copy's SHA-256 matches the acquisition hash",
                                                    "No - a copy can never be trusted; only the original disk counts",
                                                    "Yes - Ironbark is a reputable firm, so its images are reliable",
                                                    "Only if the laptop is still running, so the image can be compared live"]),
    F_select("arrived", "When was the ISO saved to the laptop's disk? (UTC)", ["2026-10-02 19:06:40", "2026-10-05 15:12:51", "2026-10-05 15:14:00", "2026-10-06 03:05:12"], keep_order=True),
    F_select("saved_by", "Which program saved it?", ["OUTLOOK.EXE", "msedge.exe", "explorer.exe", "rundll32.exe"]),
    F_select("first", "What was the first program the shortcut on the ISO ran?", ["cmd.exe", "rundll32.exe", "powershell.exe", "OUTLOOK.EXE"]),
    F_checks("persist", "Which persistence did the attacker set up on this laptop? (Select all that apply)", [
        ("run", "HKCU Run key 'TideSync'"), ("task", "Scheduled task \\Microsoft\\Windows\\TideSync\\Update"), ("svc", "A new Windows service set to start automatically"),
        ("wmi", "A WMI event subscription that runs at logon"), ("startup", "A shortcut in the Startup folder")]),
    F_radio("roast", "How were the service tickets requested?", ["PowerShell: Get-ADUser for SPNs, then KerberosRequestorSecurityToken",
                                                                  "Mimikatz.exe, run from Kim's Downloads folder with 'kerberos::ask'",
                                                                  "A Python script (Impacket's GetUserSPNs.py) run from the ISO drive",
                                                                  "Through the VPN appliance's LDAP bind account, from SG-HOU-01"]),
    F_radio("staged", "Was data staged on this laptop to be sent out?", ["Yes - AP_Oct.zip (the AP folder's spreadsheets) was created, uploaded and deleted on 6 Oct",
                                                                          "No - nothing was staged or sent"]),
    F_radio("volatile", "The laptop was imaged after a memory capture. Why memory first?", ["Memory is the most volatile evidence - it's lost at power-off",
                                                                                           "Memory is much smaller than the disk, so it's quicker to grab first",
                                                                                           "A disk can't be imaged at all until memory has been captured",
                                                                                           "Ironbark's contract says memory must always be collected first"]),
    F_area("story", "KST-FIN-022's story, in a few sentences, for Marcus", "", 5),
]
KEYS = {f["id"] for f in REPORT}


def view(st, F, d):
    return {"tabs": [T.records("tl", "🕒 Timeline", "Super-timeline - KST-FIN-022 (times in UTC)", ["Time (UTC)", "Source", "Event", "Detail"], timeline(F),
                               note="Houston is UTC-5: 15:12 UTC = 10:12 CDT"),
                     T.docs("acq", "🧾 Acquisition", [ACQ])],
            "report": T.report(st, REPORT, "Submit the analysis") | {"title": "Forensic analysis - KST-FIN-022"}}


def act(st, op, body, F, d):
    if op == "answers":
        return T.answers(st, body, KEYS)
    raise ValueError("Unknown action.")


def grade(st, F):
    a = st.get("answers") or {}
    staged = REPORT[6]["options"][0] if F.get("a3_exfil") else REPORT[6]["options"][1]
    return [g_eq("Image integrity", a.get("hash"), REPORT[0]["options"][0], 10, "Matching hashes at acquisition and now: the evidence is unchanged."),
            g_eq("When the ISO arrived", a.get("arrived"), "2026-10-05 15:12:51", 10, "The e-mail came on Friday - Kim saved the attachment on Monday morning (10:12 CDT)."),
            g_eq("Saved by", a.get("saved_by"), "OUTLOOK.EXE", 6, "$MFT creation by Outlook; Zone.Identifier says it came from the internet."),
            g_eq("First program run", a.get("first"), "cmd.exe", 8, "The LNK targets cmd.exe, which starts rundll32 - one second apart in prefetch."),
            g_checks("Persistence", a.get("persist"), ["run", "task"], ["run", "task", "svc", "wmi", "startup"], 14, "A Run key at 15:14 Monday and a scheduled task at 03:05 Tuesday."),
            g_eq("How the tickets were requested", a.get("roast"), REPORT[5]["options"][0], 12, "PowerShell script-block logging (4104) caught both steps."),
            g_eq("Data staged", a.get("staged"), staged, 14, "AP_Oct.zip at 18:09 UTC, uploaded 18:11, deleted 18:12." if F.get("a3_exfil") else "No staging - the laptop was cut off first."),
            g_eq("Order of volatility", a.get("volatile"), REPORT[7]["options"][0], 8, ""),
            g_keywords("The story", a.get("story"), [["outlook", "e-mail", "attachment"], ["iso", "lnk"], ["run key", "scheduled task", "persist"], ["kerberoast", "ticket", "powershell"]], 18, "")], {}


def consequences(F):
    out = ["Marcus has the laptop's story end to end - and it matches what the SOC saw from the network."]
    if F.get("a3_exfil"):
        out.append("The timeline confirms it: October's AP spreadsheets, vendor bank details included, left on 6 October. That's a notification question for Legal.")
    return out


def story(F):
    return ["KST-FIN-022's disk timeline confirms the whole chain, from Outlook to Kerberoasting."]
