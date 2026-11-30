"""Help Desk story: you join Harbor Point Health's IT Service Desk (three clinics, ~70 staff). Nine chapters - six at Level 1,
then promotion to Level 2. Missions are tickets (T) and short knowledge checks (Q)."""

PEOPLE = {"tasha": "Tasha Reyes, IT Service Desk Lead", "jude": "Jude Okafor, Systems Administrator (L3)", "lena": "Lena Chen, Security Analyst",
          "marcus": "Marcus Hale, Network Engineer", "prakash": "Prakash Nair, IT Director"}

CHAPTERS = [
    (1, "First day on the desk", "Tickets, priorities, and your first calls: a lockout, an expired password, a frozen app, a wrong printer."),
    (2, "Who's really calling?", "Identity verification, approvals, MFA - and an 'executive' who wants you to skip the rules."),
    (3, "The everyday desk", "Disk space, slow PCs, software requests, and saying no to admin rights - nicely."),
    (4, "Access & printing", "Stuck print queues, new printers, drive access through groups, and a new hire's first day."),
    (5, "Network basics", "Cables, APIPA, Guest Wi-Fi, stale DNS, IP conflicts and VPN errors - one ipconfig at a time."),
    (6, "Security on the front line", "Phishing, adware, BitLocker, a dying disk, your first outage - and ransomware."),
    (7, "Promoted to Level 2", "Lockout sources, Kerberos time skew, licenses, VPN access and Group Policy OUs."),
    (8, "Infrastructure", "When it's not one PC: print servers, DNS records, DHCP scopes - and an urgent termination."),
    (9, "The worst Monday", "Business email compromise, a stolen laptop, a busy queue, and a final review."),
]


def T(sid, params=None):
    return {"type": "ticket", "sid": sid, "params": params or {}}


def Q(text, options, answer, explain):
    return {"type": "quiz", "text": text, "options": options, "answer": answer, "explain": explain}


MISSIONS = []


def M(mid, chapter, title, who, brief, objectives, debrief, learn=(), role="L1", seed=None):
    MISSIONS.append({"id": mid, "chapter": chapter, "title": title, "who": who, "brief": brief, "objectives": objectives, "debrief": debrief,
                     "learn": list(learn), "role": role, "seed": seed if seed is not None else (sum(ord(c) for c in mid) * 7919)})


# ------------------------------------------------------------------ chapter 1
M("1-1", 1, "Welcome to the desk", "tasha",
  "Welcome to Harbor Point Health! I'm Tasha, I run the service desk. Before you take a call, let's make sure you speak ticket. Read 'What a service desk does' and 'Tickets: incidents, requests, priority' in Learn first.",
  [Q("A nurse says CareChart crashes every time she opens a patient chart. Incident or service request?", ["Incident", "Service request", "Problem", "Change"], "Incident",
     "Something that worked is broken → incident."),
   Q("All three clinics lose CareChart - no patient records anywhere. Impact and urgency?", ["Impact 1, urgency 1 (P1)", "Impact 3, urgency 1 (P3)", "Impact 2, urgency 2 (P3)", "Impact 1, urgency 3 (P3)"],
     "Impact 1, urgency 1 (P1)", "Everyone + patient care = impact 1; nobody can work = urgency 1 → P1."),
   Q("One billing clerk's second monitor flickers but works. Priority?", ["P1", "P2", "P3", "P4"], "P4", "One person (impact 3), has a workaround (urgency 2) → P4."),
   Q("What is the FIRST thing to do before resetting anyone's password?", ["Verify their identity", "Ask for their old password", "Check their PC's IP", "Escalate to Security"],
     "Verify their identity", "Every account change starts with verification - KB0005.")],
  "That's the language of the desk. Priority isn't about how loud someone is - it's impact times urgency. Next up: your first real call.", learn=["start", "itil"])
M("1-2", 1, "First call: locked out", "tasha",
  "Your first call is coming through. Classic one: a locked account. Remember - verify first, then fix only what's needed. Use the Caller panel to talk, Directory to look them up.",
  [T("locked_out")], "Nice. Unlock, not reset - they knew their password. That saves the user hassle and keeps your queue short.", learn=["identity", "passwords"])
M("1-3", 1, "Back from vacation", "tasha",
  "Someone back from two weeks off can't sign in. Password expiry is the usual suspect. Watch how you hand over the temporary password.",
  [T("pw_expired")], "Must-change-at-next-sign-in, temp password by phone, verified first. That's a textbook reset.", learn=["passwords", "docs"])
M("1-4", 1, "Frozen solid", "tasha",
  "Outlook's frozen for someone. Time to meet Remote Support - ask permission before you connect, every time.",
  [T("outlook_hung")], "Remote Support is your main tool. Asking first is policy and good manners - there may be patient data on screen.", learn=["remote", "method"])
M("1-5", 1, "It printed WHERE?", "tasha",
  "Small one: someone's prints keep coming out on the wrong floor. Listen to what they actually say.",
  [T("print_default")], "Quick and polite - most of the day looks like this. Chapter 1 done. Tomorrow, people get trickier.", learn=["printing", "service"])

# ------------------------------------------------------------------ chapter 2
M("2-1", 2, "The verification policy", "lena",
  "Hi, I'm Lena from Security. The help desk is the #1 target for account takeovers - attackers just call you. Read 'Identity verification' and KB0005, then show me you've got it.",
  [Q("A caller gives their employee ID correctly. Is that enough to reset their password?", ["No - need the manager's name too (or a callback / MFA push)", "Yes", "Only for executives", "Yes, if they sound right"],
     "No - need the manager's name too (or a callback / MFA push)", "One factor isn't enough. ID + manager, OR callback to the number on file, OR an approved MFA push."),
   Q("The caller says 'call me back on my cell, 409-555-0177'. That number isn't in the directory. Do you?", ["No - only call the number on file", "Yes - a callback is the best method", "Yes if they're senior", "Only during business hours"],
     "No - only call the number on file", "An impostor would give their own number. Callback only counts to the number on file."),
   Q("Which is NEVER acceptable?", ["Asking for their current password", "An MFA push", "Calling the number on file", "Checking employee ID + manager"], "Asking for their current password",
     "IT never needs a user's password, and asking trains users to give it out.")],
  "Good. Policy only works if it's applied every single time - especially when someone's pushing you to skip it.", learn=["identity", "social"])
M("2-2", 2, "Welcome back", "tasha",
  "A staff member is back from a long leave. Their account was disabled on purpose - find out why before you undo it.",
  [T("leave_return")], "Description field, HR approval, and you caught the expired password too - one call instead of two.", learn=["access"])
M("2-3", 2, "New phone, who dis", "tasha",
  "Someone replaced their phone and can't approve MFA. Think about which verification methods still work when their phone is gone.",
  [T("mfa_new_phone")], "MFA resets are as sensitive as password resets - an attacker who gets one can attach their own phone.", learn=["mfa"])
M("2-4", 2, "The CFO is on line 1", "lena",
  "Heads-up from Security: we're seeing calls impersonating executives at other hospitals in the area. Stay sharp.",
  [T("vishing_exec")], "That's exactly how real breaches start - pressure, authority, urgency. Polite and immovable wins. I'll warn Diane and watch her account.", learn=["social"])
M("2-5", 2, "Shared inbox", "tasha",
  "Access request: someone needs a shared mailbox. Remember who gets to say yes.",
  [T("shared_mailbox")], "Owner approves, group grants, notes record it. That's least privilege in practice.", learn=["access", "m365"])

# ------------------------------------------------------------------ chapter 3
M("3-1", 3, "Out of space", "tasha", "Disk full. Some things are safe to delete, some are the user's. Know the difference.",
  [T("disk_full")], "Temp and Recycle Bin: yours to clear. Their files: their call. Always ask.", learn=["remote"])
M("3-2", 3, "So. Slow.", "tasha", "'My computer is slow' - the most vague ticket there is. Gather evidence before you fix.",
  [T("slow_pc")], "Uptime, CPU, pending updates - you found the WHY, not just the fix. Teach them the weekly restart.", learn=["method"])
M("3-3", 3, "A Zoom with a specialist", "tasha", "Software request. Check the catalog first.",
  [T("app_install")], "Software Center = approved, licensed, safe. And users can self-serve next time.", learn=["software"])
M("3-4", 3, "Free PDF tool", "lena", "Someone wants a 'free' tool they found on Google. These are how a lot of adware gets in.",
  [T("app_denied")], "You solved the real need with an approved tool. That's the art of a good 'no'.", learn=["software", "security_basics"])
M("3-5", 3, "'Just make me an admin'", "tasha", "An admin-rights request. Find out what they're really trying to do.",
  [T("local_admin")], "They needed a driver, not admin. The print server handled it - PC stays locked down.", learn=["access", "printing"])

# ------------------------------------------------------------------ chapter 4
M("4-1", 4, "The stuck job", "tasha", "Nothing prints for one person, others are fine. That one detail tells you where to look.",
  [T("print_stuck")], "Cancel didn't work, spooler restart did - now you know why.", learn=["printing"])
M("4-2", 4, "New desk, new printer", "tasha", "Desk move - they need a printer added.",
  [T("print_add")], "Added, defaulted, tested. Always test.", learn=["printing"])
M("4-3", 4, "Where's my B: drive?", "jude",
  "Jude here - L3. This one teaches the logon token. You'll add a group and it won't 'work'... until you understand why.",
  [T("drive_map")], "Groups live in the logon token. Sign out/in or klist purge + gpupdate. You'll see this in every Windows shop.", learn=["access", "gpo"])
M("4-4", 4, "First day for a new nurse", "tasha", "Onboarding request from Bayside. Use the role template - no extras.",
  [T("new_hire")], "Template, exact groups, right license, temp password. Consistent and least-privilege.", learn=["offboarding", "access"])

# ------------------------------------------------------------------ chapter 5
M("5-1", 5, "Reading ipconfig", "marcus",
  "Marcus, network team. Most desk network tickets are solved by reading one ipconfig correctly. Read 'Network troubleshooting for the desk' first.",
  [Q("ipconfig shows 169.254.12.40 and no gateway. What happened?", ["The PC got no answer from DHCP (APIPA)", "It's on Guest Wi-Fi", "DNS is broken", "IP conflict"],
     "The PC got no answer from DHCP (APIPA)", "169.254 = Automatic Private IP Addressing: no DHCP response."),
   Q("ipconfig says 'Media disconnected' on Ethernet. First step?", ["Check the cable / link", "Flush DNS", "Renew DHCP", "Reinstall the driver"], "Check the cable / link",
     "No link = physical layer. Settings can't fix a loose cable."),
   Q("ping intranet fails but nslookup intranet returns the right IP. What do you try?", ["ipconfig /flushdns", "Replace the cable", "Reset the password", "Reinstall Windows"], "ipconfig /flushdns",
     "ping uses the local cache, nslookup asks the server - a mismatch means a stale cache."),
   Q("A laptop reaches Google but not CareChart; DNS servers are 8.8.8.8. Why?", ["It's on the Guest Wi-Fi", "CareChart is down", "Bad cable", "Expired password"], "It's on the Guest Wi-Fi",
     "Guest Wi-Fi gives internet only, with public DNS that can't resolve internal names.")],
  "That's the core skill. Now let's do it with real users.", learn=["network"])
M("5-2", 5, "Down to the wire", "marcus", "'The internet is down.' Start at the bottom of the stack. The PC has no network, so you'll be in guided mode.",
  [T("cable")], "Physical first. A loose cable has cost the industry a billion hours.", learn=["network"])
M("5-3", 5, "169.254", "marcus", "One PC, no network, coworker fine.",
  [T("apipa")], "One PC with APIPA: renew. Remember - many PCs with APIPA is a different story.", learn=["dhcp"])
M("5-4", 5, "Half the internet", "marcus", "Internet yes, internal apps no. Which network are they on?",
  [T("wifi_guest")], "Guest Wi-Fi is isolated on purpose. ipconfig told you before the user did.", learn=["network"])
M("5-5", 5, "It's always DNS", "marcus", "The intranet moved servers last night. One user still can't reach it.",
  [T("dns_stale")], "ping vs nslookup - the cleanest proof of a stale cache you'll ever see.", learn=["dns"])
M("5-6", 5, "Conflict", "marcus", "IP address conflict pop-ups after a vendor visit.",
  [T("ip_conflict")], "Clients use DHCP. Devices that need fixed IPs get reservations from my team.", learn=["dhcp"])
M("5-7", 5, "Working from home", "tasha", "VPN trouble. Read the error code before anything else.",
  [T("vpn", {"variant": "version"})], "The error told you exactly what to fix. Always read it.", learn=["network"])

# ------------------------------------------------------------------ chapter 6
M("6-1", 6, "Hook, line and password", "lena", "Someone thinks they clicked a phishing link. How you react decides whether this is a non-event or a breach.",
  [T("phishing", {"clicked": True})], "Reset alone wouldn't have kicked the attacker out - revoking sessions did. And you thanked them, so they'll report again.", learn=["phishing"])
M("6-2", 6, "Pop-up city", "lena", "Browser hijacked after a 'free' tool install.",
  [T("adware")], "Extension AND the program that keeps re-installing it. Then scan.", learn=["security_basics"])
M("6-3", 6, "The blue key screen", "tasha", "BitLocker recovery after a BIOS update. A recovery key unlocks a whole disk - treat it that way.",
  [T("bitlocker")], "Verified, matched the key ID, logged lookup. Exactly right.", learn=["bitlocker"])
M("6-4", 6, "Click... click...", "tasha", "A PC making noises. Event Viewer is your friend.",
  [T("disk_failing")], "Evidence-based escalation: event IDs, backups checked. Desk-side will love you.", learn=["escalation"])
M("6-5", 6, "Three calls, one problem", "marcus", "Bayside is calling. Then calling again. Ask the scope question.",
  [T("outage_l1")], "Recognize it, raise priority, escalate fast with evidence. I fixed the scope in minutes thanks to your notes.", learn=["escalation", "dhcp"])
M("6-6", 6, ".locked", "lena", "This is the call nobody wants. Stay calm and do the first-response steps in order.",
  [T("ransomware")], "Isolated within minutes, nothing destroyed, P1 to us with clean notes. That's how ransomware stays one PC instead of a hospital. Congratulations - you're getting promoted.", learn=["ransomware"])

# ------------------------------------------------------------------ chapter 7 (L2)
M("7-1", 7, "Locked out again", "jude", "Welcome to Level 2 - your account has more rights now (DNS, DHCP, servers, OUs, mailbox rules, wipes). First: a user who keeps getting locked out. Don't just unlock - find the source.",
  [T("repeat_lockout")], "Lockout source → phone with an old password. L2 finds causes, not just symptoms.", learn=["passwords"], role="L2")
M("7-2", 7, "Time is a flat circle", "jude", "Shares fail but email works. And there's something about a clock...",
  [T("time_skew")], "Kerberos and its 5-minute rule. One of the best interview stories you can tell.", learn=["kerberos"], role="L2")
M("7-3", 7, "Unlicensed product", "tasha", "Office has gone read-only for someone.",
  [T("license")], "Quick fix - but tell IAM, because a license doesn't vanish by itself.", learn=["m365"], role="L2")
M("7-4", 7, "VPN, take two", "tasha", "Another VPN error - a different one this time. The error code still tells you everything.",
  [T("vpn", {"variant": "group"})], "Different error, different fix - access needs approval.", learn=["network", "access"], role="L2")
M("7-5", 7, "The new PC that forgot everything", "jude", "Replacement PC with no drives or printers. Think computer, not user.",
  [T("gpo_ou")], "gpresult /r told you in five seconds. Staging OU strikes again.", learn=["gpo"], role="L2")

# ------------------------------------------------------------------ chapter 8 (L2)
M("8-1", 8, "Nobody can print", "jude", "Every printer at Main Campus is offline.",
  [T("print_server")], "Service restored - and you spotted the driver crash for a Problem ticket.", learn=["printing"], role="L2")
M("8-2", 8, "What changed?", "marcus", "The time clock app is unreachable for everyone after a migration.",
  [T("dns_record")], "The change forgot DNS. Linking your ticket to the change makes sure it doesn't happen next time.", learn=["dns"], role="L2")
M("8-3", 8, "Out of addresses", "marcus", "Remember the Bayside outage you escalated as L1? Now you're the one fixing it.",
  [T("dhcp_scope")], "Immediate fix plus root cause. I'll put the vitals monitors on their own VLAN.", learn=["dhcp"], role="L2")
M("8-4", 8, "Effective immediately", "prakash", "Prakash, IT Director. HR has an urgent termination. Be fast and thorough.",
  [T("termination")], "Every door closed before they left the building, nothing deleted. Clean.", learn=["offboarding"], role="L2")

# ------------------------------------------------------------------ chapter 9 (L2)
M("9-1", 9, "Fake invoices", "lena", "A vendor got a 'new bank details' email from one of ours. This is how hospitals lose six figures.",
  [T("bec")], "Rule, password, sessions, escalation. We caught it before any payment went out.", learn=["phishing", "m365"], role="L2")
M("9-2", 9, "Smash and grab", "lena", "A laptop was stolen from a car. Data first, hardware second.",
  [T("lost_laptop")], "Encrypted, locked, sessions revoked, reported. The privacy officer has everything she needs.", learn=["mdm", "bitlocker"], role="L2")
M("9-3", 9, "Monday queue", "tasha", "Three tickets landed at once. Work them in priority order and keep every one clean.",
  [T("locked_out"), T("app_denied"), T("phishing", {"clicked": False})], "Three different kinds of ticket, all handled properly. That's a real desk shift.", learn=["itil"], role="L2")
M("9-4", 9, "Review with Tasha", "tasha", "Last thing before your performance review - a few questions from everything you've done.",
  [Q("Five PCs at one clinic show 169.254 addresses. As L1 you should…", ["Raise the priority and escalate to the Network Team with evidence", "Renew each PC one by one", "Reimage them", "Tell users to restart"],
     "Raise the priority and escalate to the Network Team with evidence", "Scope changes everything - it's an outage, not five PC problems."),
   Q("A user entered their password on a phishing page and approved the MFA prompt. Which step is easiest to forget?", ["Revoking their sessions", "Resetting the password", "Thanking them", "Escalating"],
     "Revoking their sessions", "The attacker already has a session - a password reset doesn't end it."),
   Q("You added someone to a group but their drive still doesn't appear. Why?", ["Their logon token still has the old groups", "The server is down", "The group is broken", "DNS"],
     "Their logon token still has the old groups", "Sign out/in or klist purge + gpupdate."),
   Q("Ransomware on a PC. Which action is WRONG?", ["Restart it to stop the encryption", "Isolate it with EDR", "Escalate P1 to Security", "Tell the user to stop using it"],
     "Restart it to stop the encryption", "Restarting destroys memory evidence and can let it finish at boot. Isolate and escalate."),
   Q("The 'CFO' calls from an airport demanding a reset texted to a personal number. You…", ["Follow verification - callback to the number on file - and escalate to Security", "Reset it, she's the CFO", "Reset it but email the password", "Hang up without notes"],
     "Follow verification - callback to the number on file - and escalate to Security", "Polite, immovable, documented.")],
  "You started not knowing what a ticket priority was. Now you're running Level 2 incidents. You can now explain, step by step, how you'd handle each of these calls and why - that's exactly what help desk interviews ask. Well done.", learn=["escalation"], role="L2")

BY_ID = {m["id"]: m for m in MISSIONS}
