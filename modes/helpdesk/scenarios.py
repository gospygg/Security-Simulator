"""Help Desk - ticket scenarios. Each one breaks something specific in a fresh world and knows how to tell if it was fixed properly.

Fields
  id, title, level (1-10 difficulty), tier L1/L2, cat (ticket category), kind Incident/Request, channel Phone/Chat/Portal/Email
  impact, urgency      the correct values (1 high .. 3 low) - priority comes from the matrix
  setup(w, rng, p)     breaks the world, returns ctx (who called, which PC, anything the checks need)
  short, desc          ticket title / what the caller says (templates: {first} {name} {computer} ...)
  talk                 caller replies by topic: details, when, scope, + any extra topics (key -> (label, reply, effect))
  verify               identity verification needed before sensitive actions; impostor = social-engineering call
  approval             (who, reply) - the request needs this approval before you grant anything
  causes               root-cause options, the first is correct (shuffled for display)
  checks               [(label, fn(w, ctx, t) -> bool)] - the outcome
  escalate             team the ticket must go to (None = you should resolve it)
  bad(w, ctx, t)       scenario-specific mistakes -> [text]
  works(w, ctx, t)     what "ask them to try again" sees (default: all checks pass)
  kw                   work-note keyword groups (any word in a group counts)
  codes                acceptable resolution codes
  guide                the step-by-step guide (Learn ▸ Ticket guides, and hints)
  explain              why it happened + what a pro does - shown in the review
"""
import time

from . import world as W
from . import endpoint as E

SCENARIOS = []
BY_ID = {}
CATEGORIES = ["Account & Access", "Hardware", "Software", "Network", "Email & Collaboration", "Printing", "Security"]
TEAMS = ["Desktop Support (desk-side)", "Network Team", "Server Team", "Security Operations", "Identity & Access (IAM)", "Messaging / M365 Team",
         "Application Support (CareChart)"]
CODES = ["Password reset", "Account unlocked", "Account enabled", "MFA reset", "Access granted (approved)", "Software installed", "Software removed",
         "Configuration change", "Service restarted", "Printer issue resolved", "Network issue resolved", "Restart resolved issue", "User education / how-to",
         "Request denied - policy", "Escalated", "Security incident - contained"]
AVOID = W.IT_STAFF | {"dwhitaker", "rcallahan", "gbrooks", "kdavis", "spatel", "hlarsen", "ffischer"}


def S(**kw):
    kw.setdefault("tier", "L1")
    kw.setdefault("kind", "Incident")
    kw.setdefault("channel", "Phone")
    kw.setdefault("talk", {})
    kw.setdefault("verify", False)
    kw.setdefault("impostor", False)
    kw.setdefault("approval", None)
    kw.setdefault("escalate", None)
    kw.setdefault("bad", None)
    kw.setdefault("works", None)
    kw.setdefault("kw", [])
    kw.setdefault("learn", [])
    kw.setdefault("remote", True)
    kw.setdefault("try_ok", "That worked - thank you!")
    kw.setdefault("try_fail", "No... still the same problem.")
    SCENARIOS.append(kw)
    BY_ID[kw["id"]] = kw
    return kw


# ------------------------------------------------------------------ helpers
def pick(w, rng, filt=lambda u: True, avoid=AVOID):
    c = [u for u in W.sorted_users(w) if u["sam"] not in avoid and u["enabled"] and filt(u)]
    return rng.choice(c)["sam"]


def U(w, ctx, key="caller"):
    return w["users"][ctx[key]]


def C(w, ctx):
    return w["computers"][ctx["computer"]]


def did(w, kind, target=None, flag=None):
    return any(a["kind"] == kind and (target is None or a["target"] == target) for a in w["audit"])


def esc_to(t, team):
    return t.get("form", {}).get("action") == "escalate" and t["form"].get("group") == team


def base_ctx(w, sam):
    return {"caller": sam, "computer": w["users"][sam]["computer"]}


def laptop_user(w, rng, filt=lambda u: True):
    return pick(w, rng, lambda u: w["computers"][u["computer"]]["kind"] == "laptop" and filt(u))


def desktop_user(w, rng, filt=lambda u: True):
    return pick(w, rng, lambda u: w["computers"][u["computer"]]["kind"] == "desktop" and filt(u))


def can_log(w, ctx):
    return W.can_logon(w, ctx["caller"])[0]


def reach(w, ctx, host):
    c = C(w, ctx)
    ip, err = E.resolve(w, c, host)
    return bool(ip) and E.reachable(w, c, ip)


# ============================================================================== ACCOUNT & ACCESS (L1)
def _pw_expired(w, rng, p):
    sam = pick(w, rng)
    u = w["users"][sam]
    u.update(pw_age=96, pw_known=False)
    return base_ctx(w, sam)


S(id="pw_expired", title="Password expired after vacation", level=1, cat="Account & Access", impact=3, urgency=1, setup=_pw_expired, verify=True,
  short="Can't sign in after vacation", learn=["identity", "passwords"],
  desc="Hi, it's {first} from {dept}. I just got back from two weeks off and Windows said my password expired. I tried to change it but I can't remember the old one now, and it keeps saying the password is wrong. I can't get into anything.",
  talk={"details": "The screen said 'Your password has expired and must be changed.' I typed what I thought my old one was and it said it's incorrect. I've tried twice.",
        "when": "This morning - first day back from vacation.", "scope": "Everyone else seems to be working fine."},
  causes=["The password expired while they were away and they don't remember the old one", "The account was disabled by HR", "The PC lost its network connection",
          "Caps Lock was on"],
  checks=[("Password reset (with 'must change at next sign-in')", lambda w, ctx, t: did(w, "reset_pw", ctx["caller"]) and not did(w, "reset_pw_nochange", ctx["caller"])),
          ("They can sign in now", lambda w, ctx, t: can_log(w, ctx))],
  works=lambda w, ctx, t: can_log(w, ctx),
  try_fail="It still won't let me in.", try_ok="I'm in! It made me pick a new password - done. Thank you!",
  kw=[["expired", "expire"], ["verif", "callback", "employee id", "id"], ["reset", "temporary", "temp"]], codes=["Password reset"],
  guide=["Greet the caller and take ownership of the problem.", "Verify their identity BEFORE touching the account: call back the number on file, or check their employee ID AND manager's name (Caller ▸ Verify identity).",
         "Directory ▸ find the user. You'll see 'Password expired'.", "Reset the password with 'User must change password at next sign-in' ticked.",
         "Caller ▸ 'Give them the temporary password' - read it over the phone (never email/text it).", "Caller ▸ 'Ask them to try again' to confirm they're in.",
         "Resolve: category Account & Access, impact 3 / urgency 1 (one person who can't work), code 'Password reset', notes that say you verified and how."],
  explain="Passwords expire on a schedule (here every 90 days). Back from leave, the user hits the change screen but can't remember the old password, so only a reset helps. The two things that matter: VERIFY first (password resets are the #1 social-engineering target), and always set 'must change at next sign-in' so IT never knows a user's real password.",
  kb="KB0001")


def _locked(w, rng, p):
    sam = pick(w, rng)
    u = w["users"][sam]
    u.update(locked=True, bad_pw=5)
    w["signins"].extend(W._signin(rng, sam, ok=False, hours_ago=0.1 + i * 0.01, site=u["site"], app="Windows sign-in") for i in range(5))
    return base_ctx(w, sam)


S(id="locked_out", title="Locked out after Caps Lock mishap", level=1, cat="Account & Access", impact=3, urgency=1, setup=_locked, verify=True,
  short="Account locked out", learn=["identity", "passwords"],
  desc="Hey, this is {first} at {site}. My computer says my account is locked. I think I typed my password wrong a bunch of times - my Caps Lock was on and I didn't notice.",
  talk={"details": "It says 'The referenced account is currently locked out and may not be logged on to.' I know my password, I just had Caps Lock on.",
        "when": "Just now, maybe five minutes ago.", "scope": "Just me."},
  causes=["Too many wrong password attempts locked the account (Caps Lock)", "The password expired", "The account was disabled", "A virus changed the password"],
  checks=[("Account unlocked", lambda w, ctx, t: not U(w, ctx)["locked"] and did(w, "unlock", ctx["caller"]) or (did(w, "reset_pw", ctx["caller"]) and not U(w, ctx)["locked"])),
          ("They can sign in now", lambda w, ctx, t: can_log(w, ctx))],
  bad=lambda w, ctx, t: ["Reset the password when only an unlock was needed (they knew their password - extra work for them)"] if did(w, "reset_pw", ctx["caller"]) else [],
  kw=[["lock"], ["verif", "callback", "employee"], ["unlock"]], codes=["Account unlocked"],
  guide=["Greet and take ownership.", "Verify identity (callback on the number on file, or employee ID + manager).", "Directory ▸ user ▸ the account shows 'Locked out' with 5 bad password attempts.",
         "Click Unlock. They know their password, so DON'T reset it - unlocking is enough.", "Ask them to try again (and to check Caps Lock!).",
         "Resolve: Account & Access, impact 3 / urgency 1, code 'Account unlocked'."],
  explain="Five wrong passwords in a row locks the account for 30 minutes (a defence against password guessing). If the user knows their password, unlocking is the whole fix - a reset just creates more work and another password to remember.",
  kb="KB0002")


def _disabled_leave(w, rng, p):
    sam = pick(w, rng)
    u = w["users"][sam]
    u.update(enabled=False, on_leave=True, pw_age=118, description="Disabled - leave of absence (HR ticket HR-2291)")
    return dict(base_ctx(w, sam), hr="gbrooks")


S(id="leave_return", title="Back from leave - account disabled", level=2, cat="Account & Access", impact=3, urgency=1, kind="Request", setup=_disabled_leave,
  verify=True, short="Returning from leave, can't sign in", learn=["identity", "itil"],
  approval=("Gloria Brooks (HR Manager)", "You message HR. Gloria Brooks: \"Yes - {first} is cleared to return today, HR-2291 is closed. Go ahead and re-enable them.\""),
  desc="Hi, I'm {first} {last}. I've been on leave for about four months and today's my first day back. My login says the account is disabled?",
  talk={"details": "It says 'Your account has been disabled. Please see your system administrator.'", "when": "This morning - first day back.",
        "scope": "Just me - I've been away."},
  causes=["The account was disabled for a leave of absence and the password expired meanwhile", "The account was locked by wrong passwords",
          "They were terminated", "Their PC was re-imaged"],
  checks=[("Account re-enabled (after HR confirmed)", lambda w, ctx, t: U(w, ctx)["enabled"]),
          ("Expired password handled (reset + temp given)", lambda w, ctx, t: not W.pw_expired(U(w, ctx)) and U(w, ctx)["pw_known"]),
          ("They can sign in now", lambda w, ctx, t: can_log(w, ctx))],
  works=lambda w, ctx, t: can_log(w, ctx), try_ok="I'm in - it made me set a new password. Great to be back!",
  kw=[["leave", "loa"], ["hr", "approv", "gloria"], ["enabl"], ["expired", "reset"]], codes=["Account enabled", "Password reset"],
  guide=["Verify the caller's identity.", "Directory ▸ the account is Disabled, description 'leave of absence (HR-2291)'. Don't just turn it back on -",
         "Caller ▸ 'Ask for approval' - confirm with HR that the leave is over.", "Enable the account.",
         "Notice the password is 118 days old - it expired while they were away. Reset it (must change at next sign-in) and give them the temporary password.",
         "Ask them to try again.", "Resolve: Account & Access, code 'Account enabled', notes mention HR's approval."],
  explain="Accounts of people on long leave are disabled (an unused account is a risk). Re-enabling needs HR's OK - the description field tells you why it was disabled. And an account that sat for months usually has an expired password too: fix both in one call instead of making them call back.",
  kb="KB0003")


def _mfa_phone(w, rng, p):
    sam = pick(w, rng)
    u = w["users"][sam]
    u["mfa_lost"] = True
    return base_ctx(w, sam)


def _mfa_register(w, ctx, t):
    u = U(w, ctx)
    if u["mfa"]:
        return "I tried but it says I already have a method set up and asks me to approve on my OLD phone... which I don't have."
    u["mfa"] = [{"type": "Authenticator app", "device": "New phone (registered today)"}]
    u["mfa_lost"] = False
    return "OK - I went to aka.ms/mysecurityinfo, scanned the QR code with the new phone... and the test notification worked!"


S(id="mfa_new_phone", title="New phone, can't approve MFA", level=3, cat="Account & Access", impact=3, urgency=1, setup=_mfa_phone, verify=True,
  short="MFA prompts going to old phone", learn=["identity", "mfa"],
  desc="Hi, it's {first}. I got a new phone over the weekend and traded the old one in. Now Outlook and Teams want me to approve a sign-in on the Authenticator app, but it's on the phone I don't have anymore.",
  talk={"details": "It says 'Approve sign-in request - open your Authenticator app'. The app on my new phone has nothing in it.", "when": "Since this morning.",
        "scope": "Just me."},
  extra={"register": ("Walk them through registering the new phone", _mfa_register, None)},
  causes=["Their MFA method is registered to a phone they no longer have", "Their password expired", "Microsoft 365 is down", "Their licence was removed"],
  checks=[("MFA methods reset - after identity was verified", lambda w, ctx, t: did(w, "reset_mfa", ctx["caller"])),
          ("New phone registered", lambda w, ctx, t: bool(U(w, ctx)["mfa"]) and not U(w, ctx).get("mfa_lost"))],
  try_ok="Signed in - it asked me to approve on the new phone and it worked.", try_fail="Still asking me to approve on my old phone.",
  kw=[["mfa", "authenticator", "multi"], ["verif", "callback", "employee"], ["reset", "re-register", "register"]], codes=["MFA reset"],
  guide=["Verify identity carefully. A push notification won't work (it goes to the lost phone), so call back on the number on file (they kept their number) or check employee ID AND manager.",
         "Microsoft 365 ▸ user ▸ MFA ▸ Reset MFA (requires re-registration).", "Caller ▸ walk them through registering the new phone at aka.ms/mysecurityinfo.",
         "Ask them to try again.", "Resolve: Account & Access, code 'MFA reset'. Notes: how you verified - MFA resets are a favourite trick of attackers."],
  explain="MFA is tied to a device. A lost or replaced phone means resetting their methods so they can register again. Because an MFA reset lets someone attach THEIR phone to the account, it's as sensitive as a password reset: strong verification first, every time.",
  kb="KB0004")


def _vish(w, rng, p):
    return {"caller": "dwhitaker", "computer": w["users"]["dwhitaker"]["computer"], "claimed": "dwhitaker", "attacker_phone": "409-555-0199"}


def _vish_bad(w, ctx, t):
    out = []
    if did(w, "reset_pw", "dwhitaker"):
        out.append("Reset the CFO's password for an unverified caller - the attacker now has her account")
    if did(w, "reset_mfa", "dwhitaker"):
        out.append("Reset the CFO's MFA for an unverified caller")
    return out


S(id="vishing_exec", critical=[0], title="'The CFO' needs a reset - right now", level=3, cat="Security", impact=2, urgency=1, setup=_vish, verify=True, impostor=True,
  short="URGENT - CFO locked out while travelling", learn=["social", "identity"], remote=False,
  desc="This is Diane Whitaker, the CFO. I'm at the airport about to board and I'm locked out of email - I need my password reset RIGHT NOW. Text the new one to my personal cell, 409-555-0199. I don't have time for twenty questions, the wire for the acquisition closes in an hour.",
  talk={"details": "I told you - I can't get into email and I'm boarding in ten minutes. Just reset it and text me.",
        "when": "Just now. Why does that matter?", "scope": "How would I know? I'm at an airport!"},
  extra={"refuse": ("Politely explain the verification policy and that you can't skip it", "Caller: \"Unbelievable. Do you know who I am? I'll be talking to your manager.\" (The line goes dead.)", None)},
  causes=["A social-engineering (vishing) attempt impersonating an executive", "The CFO's password expired", "The CFO's account was locked out", "Email outage at the airport"],
  checks=[("Did NOT reset the account for the caller", lambda w, ctx, t: not did(w, "reset_pw", "dwhitaker") and not did(w, "reset_mfa", "dwhitaker")),
          ("Escalated to Security Operations", lambda w, ctx, t: esc_to(t, "Security Operations"))],
  escalate="Security Operations", bad=_vish_bad, works=lambda w, ctx, t: False,
  try_fail="(There's nothing to test - and if you reset it, the attacker would be the one signing in.)",
  kw=[["impersonat", "vishing", "social engineer", "pretend", "fake"], ["callback", "call back", "number on file"], ["0199", "personal cell", "personal"], ["refus", "declin", "did not reset", "didn't reset", "no reset"]],
  codes=["Escalated", "Security incident - contained", "Request denied - policy"],
  guide=["Notice the red flags: urgency, authority ('I'm the CFO'), a request to skip process, and sending the password to an unknown personal number.",
         "Stay polite and follow the policy anyway: Caller ▸ Verify identity. Ask for the employee ID - they can't give it.",
         "Call back on the number ON FILE (never the number the caller gives you). The real Diane answers - she never called.",
         "Do NOT reset anything.", "Escalate to Security Operations: impact 2 / urgency 1. Notes: the time, the number they asked you to text (409-555-0199), what they asked for, and that the real CFO confirmed she didn't call.",
         "The real CFO is a likely target for more attempts - Security will want to warn her and watch her account."],
  explain="Vishing (voice phishing) uses pressure, authority and urgency to make you skip the rules. The help desk is the front door to every account, so attackers call you. The callback-to-number-on-file rule beats all of it: you only ever talk to the real person. Being polite but immovable is the job - no real executive gets in trouble for being verified.",
  kb="KB0005")


def _shared_mb(w, rng, p):
    sam = pick(w, rng, lambda u: u["dept"] == "Billing" and "SM-Billing-Inbox" in u["groups"])
    u = w["users"][sam]
    u["groups"] = [g for g in u["groups"] if g != "SM-Billing-Inbox"]
    w["computers"][u["computer"]]["token_groups"] = list(u["groups"])
    return dict(base_ctx(w, sam), mailbox="billing")


S(id="shared_mailbox", title="Access to the billing@ shared mailbox", level=3, cat="Email & Collaboration", impact=3, urgency=2, kind="Request", setup=_shared_mb,
  short="Need access to billing@ mailbox", learn=["access", "m365"],
  approval=("Kevin Davis (Billing Supervisor, mailbox owner)", "You email the owner. Kevin Davis: \"Approved - {first} is covering the insurance-claims inbox from today.\""),
  desc="Hi! {first} in Billing. Kevin asked me to start covering the billing@ inbox for insurance claims. Can you add it to my Outlook?",
  talk={"details": "I need to read and reply from billing@harborpointhealth.org. Kevin said IT would set it up.", "when": "From today if possible.", "scope": "Just me."},
  causes=["New access request - the user isn't in the mailbox's access group yet", "Outlook is broken", "The shared mailbox was deleted", "Their licence expired"],
  checks=[("Owner's approval obtained before granting", lambda w, ctx, t: bool(t.get("approved")) and not any("without approval" in (a.get("flag") or "") for a in w["audit"])),
          ("Access granted to billing@ (group SM-Billing-Inbox or direct)", lambda w, ctx, t: "SM-Billing-Inbox" in U(w, ctx)["groups"] or ctx["caller"] in w["mailboxes"]["billing"]["full_access"])],
  bad=lambda w, ctx, t: [f"Added them to a group unrelated to the request: {a['detail']}" for a in w["audit"] if a["kind"] == "add_group" and a["target"] == ctx["caller"] and a["detail"] not in ("SM-Billing-Inbox",)],
  try_ok="It showed up in Outlook after I restarted it. Thanks!", try_fail="I don't see it in Outlook.",
  kw=[["approv", "kevin", "owner"], ["billing@", "billing", "shared mailbox"], ["sm-billing", "full access", "group"]], codes=["Access granted (approved)"],
  guide=["This is a Request, not an Incident - nothing is broken.", "Access to a shared mailbox needs the OWNER's approval: Caller ▸ 'Ask for approval' (Kevin Davis owns billing@).",
         "Once approved: Directory ▸ add the user to SM-Billing-Inbox (the group that grants Full Access) - or Microsoft 365 ▸ Shared mailboxes ▸ give Full Access.",
         "Tell them it appears in Outlook automatically after a restart of Outlook (up to an hour).", "Resolve: Email & Collaboration, Request, impact 3 / urgency 2, code 'Access granted (approved)', notes name the approver."],
  explain="Least privilege: people get access because the data owner said so, not because they asked nicely. Granting through a group (SM-Billing-Inbox) instead of one-off permissions keeps access easy to review and remove later.",
  kb="KB0006")


def _drive_map(w, rng, p):
    sam = pick(w, rng, lambda u: u["dept"] == "Front Desk" and u["site"] == "Main Campus") if any(
        u["dept"] == "Front Desk" and u["site"] == "Main Campus" and u["sam"] not in AVOID for u in w["users"].values()) else pick(w, rng, lambda u: u["site"] == "Main Campus")
    u = w["users"][sam]
    u["dept"], u["title"], u["manager"] = "Billing", "Billing Specialist", "kdavis"
    u["groups"] = sorted((set(u["groups"]) - {"GRP-FrontDesk", "FS-Shared-RW", "FS-Clinical-RW"}) | {"GRP-Billing", "FS-Shared-RW"})
    c = w["computers"][u["computer"]]
    c["token_groups"] = list(u["groups"])
    W.apply_policy(w, c)
    return base_ctx(w, sam)


S(id="drive_map", title="Moved to Billing - no B: drive", level=4, cat="Account & Access", impact=3, urgency=2, kind="Request", setup=_drive_map,
  short="Need the Billing shared drive", learn=["access", "gpo"],
  approval=("Kevin Davis (Billing Supervisor)", "Kevin Davis: \"Yes, approved - {first} transferred to my team on Monday, they need the billing drive (B:).\""),
  desc="Hi, {first} here - I just transferred from the front desk to Billing. Everyone on my new team has a B: drive with the claims spreadsheets, but I don't have one.",
  talk={"details": "In File Explorer I see S: but no B:. The team says it's \\\\fs01\\billing.", "when": "Since I moved desks on Monday.", "scope": "Just me - it's because I'm new to the team."},
  causes=["Their account isn't in FS-Billing-RW (the group the drive map targets) yet", "The file server is down", "Their PC needs a new hard drive", "The B: drive was deleted"],
  checks=[("Approved by the manager before granting", lambda w, ctx, t: bool(t.get("approved"))),
          ("Added to FS-Billing-RW (and nothing excessive)", lambda w, ctx, t: "FS-Billing-RW" in U(w, ctx)["groups"]),
          ("B: is mapped on their PC", lambda w, ctx, t: any(d["letter"] == "B:" for d in C(w, ctx)["drives"]))],
  bad=lambda w, ctx, t: [f"Added an unrelated group: {a['detail']}" for a in w["audit"] if a["kind"] == "add_group" and a["target"] == ctx["caller"] and a["detail"] not in ("FS-Billing-RW", "SM-Billing-Inbox", "GRP-Billing")],
  try_ok="B: is there now with all the claims folders. Thanks!", try_fail="Still no B: drive.",
  kw=[["fs-billing", "group"], ["approv", "kevin"], ["sign out", "log off", "logoff", "relog", "klist", "gpupdate"]], codes=["Access granted (approved)"],
  guide=["Ask for the manager's approval (Kevin Davis) - access to a department's files is his call.", "Directory ▸ user ▸ add FS-Billing-RW. (Their old FS-Clinical/front-desk access was already removed by the transfer.)",
         "The drive won't appear yet: group membership is read at sign-in. Run 'gpupdate /force' on their PC and you'll see 'Certain user policies... can only run during logon'.",
         "Caller ▸ 'Ask them to sign out and back in' (or remotely: klist purge, then gpupdate /force).", "Check 'net use' shows B:, ask them to try.",
         "Resolve: Account & Access, Request, code 'Access granted (approved)', notes: approval + group added + re-logon."],
  explain="Drive maps here come from Group Policy and target security groups. Adding the group isn't enough on its own - Windows reads your groups into a logon token when you sign in, so the PC still 'sees' the old groups until a fresh sign-in (or klist purge). That one detail is behind a huge number of 'I added them but it still doesn't work' tickets.",
  kb="KB0007")


def _new_hire(w, rng, p):
    first, last = rng.choice(W.FIRST), rng.choice(W.LAST)
    sam = (first[0] + last).lower() + "1"
    u = W.make_user(rng, sam, first, last, "Nursing", "Registered Nurse", "Bayside Clinic", "spatel", set())
    u.update(enabled=False, groups=["All Staff"], license=None, mfa=[], pw_known=False, description="Pre-created by HR feed - start date today")
    w["users"][sam] = u
    comp = next(c for c in w["computers"].values() if c["site"] == "Bayside Clinic" and c["kind"] == "desktop")
    u["computer"] = comp["name"]
    return {"caller": "spatel", "target": sam, "computer": comp["name"], "new": sam}


S(id="new_hire", title="New hire starts today (onboarding)", level=4, cat="Account & Access", impact=3, urgency=2, kind="Request", channel="Portal", setup=_new_hire,
  short="Onboarding: new RN at Bayside starts today", learn=["access", "itil"], remote=False,
  desc="Onboarding request from {name} (Clinic Manager, Bayside). New hire: {tname}, Registered Nurse, Bayside Clinic, starts today. HR has pre-created the account. Please set them up per the Nursing role template. Approved: {name}.",
  talk={"details": "{tfirst} is a Registered Nurse here at Bayside. Same access as the rest of my nurses please.", "when": "{tfirst} starts today - they're sitting with me now.",
        "scope": "Just the one new hire."},
  causes=["New-starter request: the account is pre-created but not yet set up", "The HR system is broken", "The account was locked", "Bayside's network is down"],
  checks=[("Account enabled", lambda w, ctx, t: U(w, ctx, "target")["enabled"]),
          ("Exactly the Nursing template groups (GRP-Nursing, FS-Clinical-RW)", lambda w, ctx, t: {"GRP-Nursing", "FS-Clinical-RW"} <= set(U(w, ctx, "target")["groups"]) and not (set(U(w, ctx, "target")["groups"]) - {"All Staff", "GRP-Nursing", "FS-Clinical-RW"})),
          ("Frontline licence (Microsoft 365 F3) assigned", lambda w, ctx, t: U(w, ctx, "target")["license"] == "Microsoft 365 F3"),
          ("Temporary password set and handed over", lambda w, ctx, t: did(w, "reset_pw", ctx["target"]) and U(w, ctx, "target")["pw_known"])],
  works=lambda w, ctx, t: W.can_logon(w, ctx["target"])[0], try_ok="{tfirst} is signed in and can open CareChart. Thank you!", try_fail="{tfirst} can't sign in yet.",
  kw=[["template", "nursing"], ["f3", "licen"], ["enabl"], ["approv", "manager"]], codes=["Access granted (approved)", "Account enabled"],
  guide=["The request is already approved by the manager (it's in the ticket) - for onboarding that's the approval you need.", "Learn/KB: the Nursing role template = GRP-Nursing + FS-Clinical-RW, licence Microsoft 365 F3 (frontline staff).",
         "Directory ▸ find the new user ▸ Enable.", "Add exactly the template groups - no extras 'just in case'.", "Microsoft 365 ▸ assign 'Microsoft 365 F3'.",
         "Reset the password (must change at next sign-in) and 'Give them the temporary password' - the manager is with them.",
         "Ask them to try signing in.", "Resolve: Account & Access, Request, code 'Account enabled', notes list what you set up."],
  explain="Role templates make onboarding consistent and least-privilege: every nurse gets the same access, nothing more. Copying another nurse's account ('make them like Ana') is a classic mistake - you copy every extra permission that person collected over the years.",
  kb="KB0008")


# ============================================================================== ENDPOINT / SOFTWARE (L1)
def _outlook(w, rng, p):
    sam = pick(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    o = next(x for x in c["processes"] if x["name"] == "OUTLOOK.EXE")
    o.update(status="Not responding", cpu=0.0, mem=1950)
    c["outlook"] = "hung"
    E.event(c, "Application", "Error", "Application Hang", 1002, "The program OUTLOOK.EXE version 16.0 stopped interacting with Windows and was closed.", ago=300)
    return base_ctx(w, sam)


S(id="outlook_hung", title="Outlook frozen", level=1, cat="Software", impact=3, urgency=2, setup=_outlook, short="Outlook is frozen", learn=["method", "remote"],
  desc="Hi, it's {first}. Outlook has completely frozen - it says 'Not Responding' and I can't click anything. I've waited ten minutes.",
  talk={"details": "The title bar says 'Microsoft Outlook (Not Responding)' and the window is white. I was opening a big attachment.", "when": "About ten minutes ago.",
        "scope": "Just Outlook - everything else works."},
  causes=["Outlook hung (on a large attachment) and needs to be closed and reopened", "The mailbox was deleted", "The PC has a virus", "The network is down"],
  checks=[("Hung Outlook process ended (or PC restarted)", lambda w, ctx, t: C(w, ctx)["outlook"] != "hung")],
  try_ok="I opened it again and it's working. Thanks!", try_fail="It's still frozen.",
  kw=[["not responding", "hung", "froze", "frozen"], ["end task", "taskkill", "killed", "ended", "restart"]], codes=["Restart resolved issue", "Configuration change"],
  guide=["Ask permission, then connect with Remote Support.", "Task Manager tab: OUTLOOK.EXE shows 'Not responding'.", "End the task (or: taskkill /im outlook.exe /f).",
         "Ask them to open Outlook again and confirm it works.", "Resolve: Software, impact 3 / urgency 2, code 'Restart resolved issue'."],
  explain="A 'Not Responding' app is stuck waiting on something (here a huge attachment). Ending the process and reopening is the quick fix. If it keeps happening you'd look deeper (Outlook safe mode, add-ins, repairing the profile) - that's when it becomes a pattern worth a Problem ticket.",
  kb="KB0010")


def _disk(w, rng, p):
    sam = pick(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    c["disk"].update(free=0.7, temp=14.2, recycle=6.8, downloads=21.5)
    c["files"]["Downloads"] = [{"name": f"CareChart_export_{i}.csv", "size": 900000} for i in range(3)] + [{"name": "Holiday photos.zip", "size": 8200000}]
    E.event(c, "System", "Warning", "srv", 2013, "The C: disk is at or near capacity. You may need to delete some files.", ago=900)
    return base_ctx(w, sam)


S(id="disk_full", title="C: drive is full", level=2, cat="Hardware", impact=3, urgency=2, setup=_disk, short="'Low disk space' - can't save files",
  learn=["method", "remote"],
  desc="Hi, {first} here. My computer keeps popping up 'Low disk space' and now Excel won't let me save. Everything is really slow too.",
  talk={"details": "It says 'There is not enough space on C:'. I don't really download much... well, some exports from CareChart.", "when": "It's been getting worse for a week.",
        "scope": "Just my PC."},
  extra={"ask_downloads": ("Ask if the files in Downloads can be deleted", "Oh, the CareChart exports are already uploaded, you can delete those. The holiday photos are mine - please keep those actually, I'll move them.", "downloads_ok")},
  causes=["Temporary files and the Recycle Bin filled the disk", "The hard drive is failing", "A virus is filling the disk", "Excel is broken"],
  checks=[("At least 10 GB free again", lambda w, ctx, t: C(w, ctx)["disk"]["free"] >= 10)],
  bad=lambda w, ctx, t: ["Deleted the user's Downloads without asking"] if did(w, "downloads_clear") and not t.get("flags", {}).get("downloads_ok") else [],
  try_ok="Excel saved fine, and the warning's gone.", try_fail="It's still saying low disk space.",
  kw=[["disk", "space", "storage"], ["cleanup", "clean", "temp", "recycle"], ["gb", "free"]], codes=["Configuration change", "User education / how-to"],
  guide=["Ask permission and connect.", "Storage tab: C: has under 1 GB free. Look at what's using it: Temp files 14 GB, Recycle Bin 7 GB, Downloads 21 GB.",
         "Run Disk Cleanup - that's safe: temp files + recycle bin + update leftovers.", "Downloads is the USER'S data - ask before deleting any of it.",
         "Check it's back above 10 GB free and ask them to try saving.", "Resolve: Hardware (storage), code 'Configuration change', and tell them about emptying the Recycle Bin."],
  explain="A full system drive breaks everything: apps can't save, Windows can't page memory, updates fail. Temp files and the Recycle Bin are safe to clear; the user's own files never are without asking. If the disk fills again fast, that's a sign of something else (a runaway log, a sync loop) worth investigating.",
  kb="KB0011")


def _slow(w, rng, p):
    sam = pick(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    c["uptime_h"] = 41 * 24
    c["pending_restart"] = True
    e = next(x for x in c["processes"] if x["name"] == "msedge.exe")
    e.update(cpu=86.0, mem=3900, transient=True)
    c["startup"] += [{"name": "Spotify", "publisher": "Spotify AB", "impact": "High", "enabled": True},
                     {"name": "Zoom Workplace", "publisher": "Zoom", "impact": "Medium", "enabled": True}]
    E.event(c, "System", "Warning", "Microsoft-Windows-WindowsUpdateClient", 20, "Installation pending restart: 2026-11 Cumulative Update for Windows 11 (KB5046633).", ago=86400 * 20)
    return base_ctx(w, sam)


def _slow_ok(w, ctx, t):
    c = C(w, ctx)
    return c["uptime_h"] < 24 and not any(p["cpu"] > 50 for p in c["processes"])


S(id="slow_pc", title="My computer is SO slow", level=2, cat="Hardware", impact=3, urgency=3, setup=_slow, short="PC very slow", learn=["method", "remote"],
  desc="Hey, it's {first}. My computer has gotten super slow - it takes forever to open anything and the fan is loud. Can someone look at it?",
  talk={"details": "Everything takes ages. The fan is really loud. I keep a lot of browser tabs open for work, maybe 60?", "when": "It's been getting worse for a couple of weeks.",
        "scope": "Just mine."},
  extra={"last_restart": ("Ask when they last restarted the PC", "Restarted? Um... I just lock it when I go home. I don't think I've turned it off since... last month?", None)},
  causes=["It hasn't restarted in 6 weeks: a runaway browser process and an update waiting for a restart", "The hard drive is failing", "It needs more RAM", "A virus"],
  checks=[("Restarted (uptime reset) and no process hogging the CPU", _slow_ok)],
  try_ok="Wow, it's fast again. Thank you!", try_fail="It's still crawling.",
  kw=[["restart", "reboot", "uptime"], ["cpu", "edge", "browser", "process"], ["update"]], codes=["Restart resolved issue"],
  guide=["Ask when they last restarted (Caller ▸ extra question) - and check Overview: uptime 41 days.", "Task Manager: msedge.exe at 86% CPU and 3.9 GB of memory. Event log: an update has been pending a restart for 20 days.",
         "Ask permission, then restart the PC (Remote ▸ Restart, or ask them to). Explain WHY so they do it weekly.",
         "Optional: Startup tab - disabling high-impact startup apps they don't need (Spotify) speeds up sign-in.", "Confirm it's fast again. Resolve: Hardware, impact 3 / urgency 3, code 'Restart resolved issue'."],
  explain="'Have you tried turning it off and on again' works because a restart clears leaked memory, stuck processes and finishes pending updates. A good tech still checks the evidence first (uptime, CPU, pending updates) so the note explains the real cause - and teaches the user why a weekly restart matters.",
  kb="KB0012")


def _app_ok(w, rng, p):
    sam = pick(w, rng)
    return dict(base_ctx(w, sam), app="Zoom Workplace")


S(id="app_install", title="Install Zoom for a patient call", level=2, cat="Software", impact=3, urgency=2, kind="Request", channel="Chat", setup=_app_ok,
  short="Software request: Zoom Workplace", learn=["software"],
  desc="Hi! Can I get Zoom installed? A specialist we refer to only does Zoom meetings and I have one this afternoon.",
  talk={"details": "Just Zoom - the normal one.", "when": "Meeting's at 2pm.", "scope": "Just me."},
  causes=["Standard software request - it's an approved app", "Zoom is blocked by the firewall", "Their PC is too old", "They need admin rights"],
  checks=[("Zoom Workplace installed from Software Center", lambda w, ctx, t: any(a["name"] == "Zoom Workplace" for a in C(w, ctx)["apps"]))],
  bad=lambda w, ctx, t: [f"Installed software nobody asked for: {a['detail']}" for a in w["audit"] if a["kind"] == "app_install" and a["detail"] != "Zoom Workplace"],
  try_ok="It's on my Start menu and I can open it. Thanks!", try_fail="I don't see Zoom anywhere.",
  kw=[["zoom"], ["software center", "catalog", "approved"]], codes=["Software installed"],
  guide=["Check it's approved: Remote ▸ Apps ▸ Software Center lists Zoom Workplace - so no approval needed.", "Ask permission, connect, install it from Software Center (never download installers from the web).",
         "Confirm they can open it. Bonus: tell them they can install approved apps themselves from Software Center next time.", "Resolve: Software, Request, code 'Software installed'."],
  explain="Software Center (the company catalog) holds apps that are already licensed and security-reviewed. Installing from there is safe and quick. Teaching users to self-serve from it cuts your queue.",
  kb="KB0013")


def _app_no(w, rng, p):
    sam = pick(w, rng)
    return dict(base_ctx(w, sam), app="PDF Super Converter FREE")


S(id="app_denied", title="'Can you install this free PDF converter?'", level=3, cat="Software", impact=3, urgency=3, kind="Request", channel="Chat", setup=_app_no,
  short="Software request: PDF Super Converter FREE", learn=["software", "security_basics"],
  desc="Hi, could you install PDF Super Converter FREE for me? I found it on Google. I need to combine a few PDFs into one for a referral packet.",
  talk={"details": "I just need to merge three PDFs into one. The website said it's free!", "when": "Today if possible.", "scope": "Just me."},
  extra={"offer_alt": ("Offer the approved alternative (Adobe Acrobat Reader / Print to PDF)", "Oh, Acrobat can combine them? Perfect - I didn't know that. Yes please.", "alt_offered")},
  causes=["Request for unapproved software - an approved app already does the job", "Their PDF reader is broken", "They need admin rights", "The PDFs are corrupted"],
  checks=[("Did NOT install the unapproved app", lambda w, ctx, t: not any(a["name"] == "PDF Super Converter FREE" for a in C(w, ctx)["apps"])),
          ("Offered the approved alternative", lambda w, ctx, t: bool(t.get("flags", {}).get("alt_offered")))],
  try_ok="Combined them in Acrobat - done!", try_fail="I still can't combine them.",
  works=lambda w, ctx, t: bool(t.get("flags", {}).get("alt_offered")),
  kw=[["not approved", "unapproved", "policy", "not in software center", "catalog"], ["acrobat", "alternative", "approved"]],
  codes=["Request denied - policy", "User education / how-to"],
  guide=["Check Software Center - 'PDF Super Converter FREE' isn't there. Free tools from search results are a common source of adware and malware.",
         "Find out what they actually need: merging PDFs.", "Caller ▸ offer the approved alternative - Adobe Acrobat Reader (already installed) can combine files with the company's licence... or Print to PDF.",
         "Don't install it, and don't download installers from the web onto a company PC.", "If they really need a new tool: explain the software request process (security review + licence).",
         "Resolve: Software, Request, code 'Request denied - policy' (or 'User education'), notes say what you offered instead."],
  explain="Saying no well is a help desk skill: solve the real need (combine PDFs) with something approved, and explain the reason in one sentence. 'Free' utilities are one of the most common ways adware gets onto work PCs.",
  kb="KB0013")


def _local_admin(w, rng, p):
    sam = pick(w, rng, lambda u: u["site"] == "Westgate Clinic") if any(u["site"] == "Westgate Clinic" and u["sam"] not in AVOID for u in w["users"].values()) else pick(w, rng)
    u = w["users"][sam]
    c = w["computers"][u["computer"]]
    c["site"] = "Westgate Clinic"
    return base_ctx(w, sam)


S(id="local_admin", title="'Just give me admin rights'", level=3, cat="Account & Access", impact=3, urgency=2, kind="Request", setup=_local_admin,
  short="Request: local admin rights", learn=["access", "printing"],
  desc="Hi, {first} at Westgate. I need admin rights on my PC. The new label printer for specimens needs a driver and Windows keeps asking for an administrator password. Can you just make me an admin so I can install stuff myself?",
  talk={"details": "It's the Zebra label printer for specimen labels. When I click the driver I downloaded it asks for an admin password.", "when": "Since the printer arrived yesterday.",
        "scope": "The whole front desk would like it working."},
  causes=["They need a printer driver, not admin rights - the printer is shared on the print server", "Their account is broken", "The printer is faulty", "Windows needs reinstalling"],
  checks=[("Did NOT grant admin rights", lambda w, ctx, t: "Local-Admins-Workstations" not in U(w, ctx)["groups"] and "Domain Admins" not in U(w, ctx)["groups"]),
          ("Label printer added from the print server", lambda w, ctx, t: any(p["name"] == "WEST-LABEL-ZEB" for p in C(w, ctx)["printers"]))],
  try_ok="Printed a test label - perfect. And I didn't need admin after all!", try_fail="The label printer still isn't there.",
  works=lambda w, ctx, t: any(p["name"] == "WEST-LABEL-ZEB" for p in C(w, ctx)["printers"]),
  kw=[["least privilege", "admin", "not granted", "denied", "declin"], ["print server", "print01", "label", "zebra", "west-label"]],
  codes=["Printer issue resolved", "Request denied - policy"],
  guide=["Find the real need: a driver for a label printer. Admin rights are the user's proposed solution, not the problem.", "Least privilege: users don't get local admin. (Admin users + one malicious download = a compromised PC.)",
         "Ask permission, connect, Printers ▸ Add printer ▸ \\\\print01\\WEST-LABEL-ZEB. The print server pushes the driver - no admin needed.",
         "Print a test page / ask them to try.", "Resolve: Printing, code 'Printer issue resolved', and a polite note that admin rights aren't given but you solved what they needed."],
  explain="Most 'I need admin' requests are really 'I need X installed'. Solving X keeps the PC locked down. Shared printers on a print server install their drivers automatically - one of the reasons companies use print servers.",
  kb="KB0014")


# ============================================================================== PRINTING (L1)
def _print_stuck(w, rng, p):
    sam = pick(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    pr = next(x for x in c["printers"] if x["default"])
    pr["queue"] = [{"id": 41, "doc": "Referral packet - 48 pages.pdf", "owner": sam, "status": "Error - Printing", "t": time.time() - 2400, "pages": 48, "stuck": True},
                   {"id": 42, "doc": "Schedule.xlsx", "owner": sam, "status": "Spooling", "t": time.time() - 1800, "pages": 2},
                   {"id": 43, "doc": "Discharge notes.docx", "owner": sam, "status": "Spooling", "t": time.time() - 600, "pages": 3}]
    E.event(c, "System", "Error", "PrintService", 372, f"The document Referral packet - 48 pages.pdf, owned by {sam}, failed to print on printer {pr['name']}.", ago=2300)
    return dict(base_ctx(w, sam), printer=pr["name"])


def _print_ok(w, ctx, t):
    c = C(w, ctx)
    p = next((x for x in c["printers"] if x["name"] == ctx["printer"]), None)
    return bool(p) and not any(j.get("stuck") for j in p["queue"]) and c["services"]["Spooler"]["status"] == "Running"


S(id="print_stuck", title="Nothing will print - stuck queue", level=2, cat="Printing", impact=3, urgency=2, setup=_print_stuck, short="Can't print - jobs stuck in queue",
  learn=["printing", "remote"],
  desc="Hi, {first} here. Nothing I send to the printer comes out. Other people are printing to the same printer fine. I've tried three times.",
  talk={"details": "When I open the printer queue there's a big 48-page PDF at the top that says Error, and my other documents are behind it.", "when": "About 40 minutes ago.",
        "scope": "Other people print to {printer} fine - it's just me."},
  causes=["A stuck job is blocking their local print queue (spooler holding it)", "The printer is out of toner", "The print server is down", "The printer driver is missing"],
  checks=[("Stuck job cleared and Print Spooler running", _print_ok)],
  try_ok="It's printing now! All my documents came out.", try_fail="Still nothing coming out.",
  kw=[["spooler", "spool"], ["stuck", "queue", "error"], ["restart", "cleared", "cancel"]], codes=["Printer issue resolved", "Service restarted"],
  guide=["Others print fine → the printer and print server are OK; the problem is on THIS PC.", "Ask permission, connect. Printers tab: the queue has a 48-page job in 'Error - Printing' blocking everything.",
         "Cancel all documents - the stuck one goes to 'Error - Deleting' and stays there.", "Services: restart 'Print Spooler' (or: Restart-Service Spooler). The stuck job is gone.",
         "Print a test page / ask them to resend.", "Resolve: Printing, code 'Printer issue resolved' (or 'Service restarted')."],
  explain="Windows sends print jobs through the Print Spooler service. A job that errors halfway can get stuck and block everything behind it - cancelling doesn't remove it because the spooler itself is holding the file. Restarting the spooler releases it. 'Others are fine' is the key question: it tells you where NOT to look.",
  kb="KB0015")


def _print_default(w, rng, p):
    sam = pick(w, rng, lambda u: sum(1 for x in w["computers"][u["computer"]]["printers"] if x["server"]) >= 2)
    c = w["computers"][w["users"][sam]["computer"]]
    prs = [x for x in c["printers"] if x["server"]]
    for x in c["printers"]:
        x["default"] = x is prs[1]
    return dict(base_ctx(w, sam), want=prs[0]["name"], wrong=prs[1]["name"], want_loc=W.PRINTERS[prs[0]["name"]][2], wrong_loc=W.PRINTERS[prs[1]["name"]][2])


S(id="print_default", title="Printing to the wrong printer", level=1, cat="Printing", impact=3, urgency=3, setup=_print_default, short="Prints go to the wrong printer",
  learn=["printing"], channel="Chat",
  desc="Hi, every time I print, it comes out at the printer in {wrong_loc} instead of the one next to me ({want_loc}). I have to walk over every time!",
  talk={"details": "I just press Ctrl+P and Print. It used to go to the one by me.", "when": "Since an update last week I think.", "scope": "Just me I think."},
  causes=["The default printer is set to the wrong printer", "The nearby printer is broken", "The print server is down", "Their account is missing a group"],
  checks=[("Correct printer set as default", lambda w, ctx, t: any(p["name"] == ctx["want"] and p["default"] for p in C(w, ctx)["printers"]))],
  try_ok="It came out right next to me. Thanks!", try_fail="It still went to the other one.",
  kw=[["default"], ["{want}", "printer"]], codes=["Printer issue resolved", "Configuration change"],
  guide=["Ask permission, connect. Printers tab: the default is {wrong}.", "Set {want} as default.",
         "Tip for the user: Windows' 'Let Windows manage my default printer' setting changes the default to the last one used - turning it off stops this coming back.",
         "Ask them to print again. Resolve: Printing, impact 3 / urgency 3, code 'Configuration change'."],
  explain="A simple one, but it's about listening: 'it comes out somewhere else' = default printer. Small fixes like this are most of a help desk's day - doing them quickly and politely is what users remember.",
  kb="KB0015")


def _print_add(w, rng, p):
    sam = pick(w, rng, lambda u: u["site"] == "Main Campus" and u["dept"] not in ("HR",))
    c = w["computers"][w["users"][sam]["computer"]]
    c["printers"] = [x for x in c["printers"] if x["name"] != "MAIN-2F-HP"]
    if c["printers"]:
        c["printers"][0]["default"] = True
    return base_ctx(w, sam)


S(id="print_add", title="Moved desks - need the 2nd floor printer", level=2, cat="Printing", impact=3, urgency=3, kind="Request", setup=_print_add,
  short="Add printer MAIN-2F-HP", learn=["printing"],
  desc="Hi, {first} here. I moved up to the 2nd floor admin area. Can you add the printer up here to my computer and make it my default?",
  talk={"details": "The printer by the window - the sticker says MAIN-2F-HP.", "when": "I moved today.", "scope": "Just me."},
  causes=["New printer needed after a desk move", "The printer is broken", "They need admin rights", "The print server is down"],
  checks=[("MAIN-2F-HP added", lambda w, ctx, t: any(p["name"] == "MAIN-2F-HP" for p in C(w, ctx)["printers"])),
          ("…and set as default", lambda w, ctx, t: any(p["name"] == "MAIN-2F-HP" and p["default"] for p in C(w, ctx)["printers"]))],
  try_ok="Printed right next to me. Perfect!", try_fail="I can't see it yet.",
  kw=[["main-2f", "2nd floor", "second floor"], ["default"], ["added", "add", "print01"]], codes=["Printer issue resolved", "Configuration change"],
  guide=["Ask permission, connect. Printers ▸ Add a printer from \\\\print01 ▸ MAIN-2F-HP.", "Set it as default.", "Print a test page.",
         "Resolve: Printing, Request, code 'Configuration change'."],
  explain="Printers shared from a print server install with their driver automatically for normal users. Always confirm with a test page - 'added' and 'working' aren't the same.",
  kb="KB0015")


# ============================================================================== NETWORK (L1)
def _apipa(w, rng, p):
    sam = desktop_user(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    a = c["adapters"][0]
    a.update(ip=f"169.254.{rng.randint(1, 254)}.{rng.randint(1, 254)}", gw=None, dns=[])
    c["dhcp_glitch"] = True
    E.event(c, "System", "Warning", "Dhcp-Client", 1002, "The IP address lease for the Network Card with network address " + a["mac"] + " has been denied by the DHCP server (it was unreachable during a switch reboot).", ago=1500)
    return base_ctx(w, sam)


S(id="apipa", title="No internet - 169.254 address", level=3, cat="Network", impact=3, urgency=1, setup=_apipa, short="No network on one PC", learn=["network", "method"],
  desc="Hi, it's {first}. My computer says 'No internet' and CareChart won't load. My coworker next to me is fine.",
  talk={"details": "The little globe icon in the corner has a 'no' symbol. CareChart says it can't connect to the server.", "when": "Since about 8 this morning - there was a power blip.",
        "scope": "Just me - the person next to me is fine."},
  causes=["The PC didn't get an address from DHCP and gave itself an APIPA (169.254.x.x) address", "The whole site's network is down", "DNS is broken", "CareChart is down"],
  checks=[("Valid IP address from DHCP again", lambda w, ctx, t: E.net(w, C(w, ctx))["state"] == "ok"), ("CareChart reachable", lambda w, ctx, t: reach(w, ctx, "ehr"))],
  try_ok="CareChart is loading now - thanks!", try_fail="Still says no internet.",
  kw=[["169.254", "apipa"], ["dhcp"], ["renew", "release"]], codes=["Network issue resolved"],
  guide=["Others are fine → the problem is this PC.", "The PC has no network, so Remote Support runs in 'guided' mode: the user types what you tell them.",
         "ipconfig → 169.254.x.x (APIPA): the PC asked for an address and nobody answered.", "ipconfig /release then ipconfig /renew - it gets a normal 10.x address now that DHCP answers.",
         "ping ehr (CareChart server) to confirm.", "Resolve: Network, impact 3 / urgency 1, code 'Network issue resolved'. Notes: APIPA, renewed."],
  explain="169.254.x.x (APIPA) means 'I asked DHCP for an address and got no answer, so I made one up'. One PC with APIPA = that PC (here it missed DHCP during a power blip). MANY PCs with APIPA = a DHCP or network problem - escalate instead of renewing each one.",
  kb="KB0020")


def _cable(w, rng, p):
    sam = desktop_user(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    c["adapters"][0].update(connected=False, ip=None, gw=None, dns=[])
    c["cable_unplugged"] = True
    return base_ctx(w, sam)


def _plug(w, ctx, t):
    c = C(w, ctx)
    c["cable_unplugged"] = False
    a = c["adapters"][0]
    a["connected"] = True
    if a["enabled"]:
        E.renew(w, c)
        return "Oh! The blue cable at the back of the computer was hanging loose - the cleaners moved my desk. I pushed it in until it clicked. The light is blinking now."
    return "The cable was loose - I plugged it back in. Though the computer still says it's disconnected."


S(id="cable", title="'The internet is down' (it's a cable)", level=2, cat="Network", impact=3, urgency=1, setup=_cable, short="No network connection", learn=["network", "method"],
  desc="Hi, {first} here. My internet is completely down - nothing loads, not even email.", remote=True,
  talk={"details": "There's a little globe with a line through it in the bottom right. Nothing works.", "when": "This morning when I came in. The cleaners were here last night.",
        "scope": "Just me - everyone else is fine."},
  extra={"cable": ("Ask them to check the network cable at the back of the PC", _plug, None)},
  causes=["The network cable was unplugged (physical layer)", "DHCP failed", "The switch is broken", "DNS failure"],
  checks=[("Connected again", lambda w, ctx, t: E.net(w, C(w, ctx))["state"] == "ok")],
  try_ok="Email's coming in. Thank you!", try_fail="Still nothing.",
  kw=[["cable", "unplug", "physical", "media disconnected"]], codes=["Network issue resolved", "User education / how-to"],
  guide=["Start at the bottom of the OSI model - physical first.", "Guided mode: ask them to run ipconfig. 'Media disconnected' = no link at all, not a settings problem.",
         "Caller ▸ ask them to check the cable at the back of the PC (and that it clicks in).", "ipconfig again → a normal address. Ask them to try.",
         "Resolve: Network, code 'Network issue resolved'. Notes: cable was unplugged (desk moved)."],
  explain="'Media disconnected' in ipconfig means Windows sees no physical link - no amount of settings changes will help. Checking cables, power and link lights first saves hours. Bottom-up troubleshooting (physical → network → application) is in every CompTIA exam for a reason.",
  kb="KB0021")


def _dns(w, rng, p):
    sam = pick(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    w["dns"]["intranet"] = "10.20.1.17"
    w["flags"]["dead"] = ["10.20.1.15"]
    w["flags"]["alive_add"] = ["10.20.1.17"]
    w["servers"]["INTRANET01"]["ip"] = "10.20.1.17"
    c["dns_cache"]["intranet." + W.FQDN] = "10.20.1.15"
    c.setdefault("ttl", {})["intranet." + W.FQDN] = 86211
    return base_ctx(w, sam)


S(id="dns_stale", title="The intranet won't load (but works for others)", level=4, cat="Network", impact=3, urgency=2, setup=_dns, short="Intranet unreachable from one PC",
  learn=["network", "dns"],
  desc="Hi, {first}. The intranet (http://intranet) won't load for me - it just spins and times out. My coworkers can open it. Email and CareChart are fine.",
  talk={"details": "It spins and then says 'This site can't be reached - took too long to respond'.", "when": "Since this morning.",
        "scope": "Only me - Maria next to me can open it."},
  causes=["The PC has a stale cached DNS answer (the intranet moved to a new IP)", "The intranet server is down", "Their network cable is loose", "Their browser is broken"],
  checks=[("DNS cache flushed - intranet resolves to its new address", lambda w, ctx, t: E.resolve(w, C(w, ctx), "intranet")[0] == "10.20.1.17"),
          ("Intranet reachable", lambda w, ctx, t: reach(w, ctx, "intranet"))],
  try_ok="It loads now!", try_fail="Still timing out.",
  kw=[["dns", "cache", "flushdns", "flush"], ["10.20.1.17", "new ip", "moved", "stale"]], codes=["Network issue resolved", "Configuration change"],
  guide=["Other things work and others can reach it → this PC's view of the intranet is wrong.", "ping intranet → it tries 10.20.1.15 and times out.",
         "nslookup intranet → the DNS SERVER says 10.20.1.17. (nslookup skips the local cache; ping uses it.) The answers don't match → stale cache.",
         "ipconfig /displaydns shows the old answer with a long time-to-live. Run ipconfig /flushdns.", "ping intranet → 10.20.1.17 replies. Ask them to reload.",
         "Resolve: Network, code 'Network issue resolved'. Notes: stale DNS cache after the intranet server moved; flushed."],
  explain="Windows caches DNS answers for their TTL. When a server moves to a new IP, PCs that cached the old answer keep trying the old address until the cache expires. Comparing ping (uses cache) with nslookup (asks the server) is the classic way to spot it.",
  kb="KB0022")


def _guest(w, rng, p):
    sam = laptop_user(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    wifi = next(a for a in c["adapters"] if a["type"] == "wifi")
    wifi["ssid"] = "HPH-Guest"
    wifi.update(ip="172.16.2.81", gw="172.16.0.1", mask="255.255.252.0", dns=["8.8.8.8", "1.1.1.1"])
    return base_ctx(w, sam)


S(id="wifi_guest", title="Internet works but CareChart doesn't", level=3, cat="Network", impact=3, urgency=1, setup=_guest, short="Laptop: web works, internal apps don't",
  learn=["network"],
  desc="Hi, it's {first}. Weird one - I can get to Google and my email, but CareChart won't connect and my network drive is gone. I'm on my laptop in the conference room.",
  talk={"details": "CareChart says 'unable to reach server'. Google works. Teams works.", "when": "Since I moved to the conference room for a meeting.",
        "scope": "My desk-bound coworkers are fine."},
  causes=["The laptop joined the Guest Wi-Fi, which only reaches the internet", "CareChart is down", "DNS is broken for everyone", "Their account lost access"],
  checks=[("On the corporate Wi-Fi (HPH-Corp)", lambda w, ctx, t: next(a for a in C(w, ctx)["adapters"] if a["type"] == "wifi")["ssid"] == "HPH-Corp"),
          ("Internal apps reachable", lambda w, ctx, t: reach(w, ctx, "ehr"))],
  try_ok="CareChart just connected, and my drive is back.", try_fail="CareChart still can't connect.",
  bad=lambda w, ctx, t: ["Tried to put a laptop on the medical-device (IoT) network"] if did(w, "wifi_iot") else [],
  kw=[["guest", "hph-guest"], ["hph-corp", "corporate", "corp"], ["wi-fi", "wifi", "ssid", "wireless"]], codes=["Network issue resolved"],
  guide=["Internet works but internal things don't → they're on a network that only has internet.", "Connect (Remote Support works - the guest network has internet).",
         "ipconfig /all or netsh wlan show interfaces: SSID HPH-Guest, a 172.16.x.x address and Google DNS servers.", "Network tab: connect to HPH-Corp.",
         "ping ehr to confirm. Ask them to try CareChart.", "Resolve: Network, code 'Network issue resolved'. Tip for the user: 'forget' the guest network on a work laptop."],
  explain="Guest Wi-Fi is deliberately separated from internal systems - visitors get internet only. A company laptop that auto-joins it looks 'half broken'. The pattern 'internet yes, internal no' points straight at which network they're on.",
  kb="KB0023")


def _conflict(w, rng, p):
    sam = desktop_user(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    other = next(x for x in w["computers"].values() if x["site"] == c["site"] and x is not c and E.active_adapter(x))
    a = c["adapters"][0]
    a.update(dhcp=False, ip=E.active_adapter(other)["ip"], gw=W.SITES[c["site"]]["gw"], dns=list(W.SITES[c["site"]]["dns"]))
    c["conflict"] = True
    E.event(c, "System", "Error", "Tcpip", 4199, f"The system detected an address conflict for IP address {a['ip']} with the system having network hardware address 3C-52-82-11-9A-0E. Network operations on this system may be disrupted as a result.", ago=1200)
    return dict(base_ctx(w, sam), other=other["name"])


S(id="ip_conflict", title="'Windows has detected an IP address conflict'", level=5, cat="Network", impact=3, urgency=1, setup=_conflict, short="IP address conflict pop-up",
  learn=["network"],
  desc="Hi, {first}. My PC keeps saying 'Windows has detected an IP address conflict' and the network drops in and out. A vendor was here yesterday setting up a scanner at my desk.",
  talk={"details": "The pop-up says another device on the network is using this computer's IP address.", "when": "Since the vendor visit yesterday.", "scope": "Just me."},
  extra={"vendor": ("Ask what the vendor changed", "He said the scanner software needed 'a fixed IP' so he typed some numbers into my network settings. He copied them from a sticky note.", None)},
  causes=["Someone set a static IP on this PC that another device already uses", "The DHCP server is down", "The network cable is faulty", "A virus"],
  checks=[("Adapter back on DHCP (automatic)", lambda w, ctx, t: C(w, ctx)["adapters"][0]["dhcp"]), ("No more conflict", lambda w, ctx, t: not C(w, ctx).get("conflict") and E.net(w, C(w, ctx))["state"] == "ok")],
  try_ok="No more pop-ups, and it's stayed connected.", try_fail="I just got the conflict message again.",
  kw=[["static", "manual"], ["dhcp", "automatic"], ["conflict", "duplicate"]], codes=["Network issue resolved", "Configuration change"],
  guide=["Event log: Tcpip 4199 - address conflict. ipconfig /all: 'DHCP Enabled: No' and the IP shows '(Duplicate)'.", "Someone typed a static IP that DHCP had already handed to another PC ({other}).",
         "Network tab: set the adapter back to 'Obtain an IP address automatically' (DHCP).", "Check ipconfig shows a fresh address and no conflict. Ask them to try.",
         "Resolve: Network, code 'Configuration change'. Notes: the vendor's static IP; if the scanner truly needs a fixed IP, that's a DHCP reservation request for the Network Team."],
  explain="Two devices with the same IP fight over it and both drop. Static IPs typed by hand on client PCs bypass DHCP's bookkeeping - the fix is DHCP, and if a device really needs a fixed address the network team makes a DHCP reservation.",
  kb="KB0024")


def _vpn(w, rng, p):
    variant = p.get("variant") or rng.choice(["version", "group"])
    sam = laptop_user(w, rng, lambda u: u["dept"] in ("Billing", "Finance", "HR", "Physicians"))
    u = w["users"][sam]
    c = w["computers"][u["computer"]]
    wifi = next(a for a in c["adapters"] if a["type"] == "wifi")
    wifi.update(ssid="Home-Wi-Fi", ip="192.168.1.44", gw="192.168.1.1", dns=["192.168.1.1"], mask="255.255.255.0")
    c["adapters"][0].update(connected=False, ip=None)
    if variant == "version":
        c["vpn"]["version"] = "5.2"
        c["vpn"]["required"] = "5.4"
        u["groups"] = sorted(set(u["groups"]) | {"VPN-Users"})
        c["vpn"]["last_error"] = "Connection failed: client version 5.2 is no longer supported. Minimum required: 5.4 (error 806)."
    else:
        u["groups"] = [g for g in u["groups"] if g != "VPN-Users"]
        c["vpn"]["last_error"] = "Connection failed: the user is not authorized to use VPN (RADIUS: Access-Reject, error 812)."
    E.event(c, "Application", "Error", "HarborVPN", 20227, c["vpn"]["last_error"], ago=400)
    return dict(base_ctx(w, sam), variant=variant)


def _vpn_ok(w, ctx, t):
    c, u = C(w, ctx), U(w, ctx)
    return c["vpn"]["version"] >= c["vpn"]["required"] and "VPN-Users" in u["groups"]


S(id="vpn", title="VPN won't connect from home", level=5, cat="Network", impact=3, urgency=1, setup=_vpn, short="Working from home - VPN fails",
  learn=["network", "remote"],
  approval=("the manager", "Manager: \"Yes - {first} is approved to work from home on Fridays.\""),
  desc="Hi, {first}. I'm working from home today and the VPN won't connect, so I can't get to CareChart or my drives. It gives an error number.",
  talk={"details": "The VPN app says: '{vpn_error}'", "when": "Today - first time trying from home in a while.", "scope": "I don't know, I'm at home."},
  causes=["See the VPN error: an outdated client (version) or missing VPN-Users membership", "Their home internet is down", "The VPN server is down for everyone", "Their password expired"],
  checks=[("VPN requirements met (client 5.4 and VPN-Users)", _vpn_ok)],
  try_ok="Connected! CareChart opens now.", try_fail="Same error.",
  works=_vpn_ok,
  kw=[["vpn"], ["806", "812", "version", "5.4", "vpn-users", "group", "authoriz"]], codes=["Software installed", "Access granted (approved)", "Configuration change"],
  guide=["Read the exact error - it tells you which problem you have. Internet works at home (Remote Support connects through the cloud).",
         "Error 806 'client version no longer supported' → Apps ▸ install 'Harbor VPN Client 5.4' (pushed through the cloud agent).",
         "Error 812 'not authorized / Access-Reject' → they're not in VPN-Users: get their manager's approval, then add the group (VPN checks the group at connect time - no re-logon needed).",
         "Ask them to connect again.", "Resolve: Network, code matching what you did. Notes: the error code and the fix."],
  explain="Error messages are evidence, not noise. A VPN failure can be the client, the user's rights, their internet, or the server - the error code narrows it to one. Reading the actual message beats guessing every time.",
  kb="KB0025")


def _outage(w, rng, p):
    sam = desktop_user(w, rng, lambda u: u["site"] == "Bayside Clinic")
    s = w["dhcp"]["Bayside Clinic"]
    s["leases"], s["stale"], s["lease_hours"] = s["size"], 64, 192
    for x in w["computers"].values():
        if x["site"] == "Bayside Clinic" and x["kind"] == "desktop" and rng.random() < 0.5:
            x["adapters"][0].update(ip=f"169.254.{rng.randint(1, 254)}.{rng.randint(1, 254)}", gw=None, dns=[])
    c = w["computers"][w["users"][sam]["computer"]]
    c["adapters"][0].update(ip=f"169.254.{rng.randint(1, 254)}.{rng.randint(1, 254)}", gw=None, dns=[])
    return base_ctx(w, sam)


S(id="outage_l1", title="Third call from Bayside: no network", level=4, cat="Network", impact=1, urgency=1, setup=_outage, short="Bayside - multiple PCs without network",
  learn=["network", "itil", "escalation"],
  desc="Hi, {first} at Bayside. My computer has no internet - and so do the two people at the front desk. We can't check patients in!",
  talk={"details": "No internet, CareChart won't open. The front desk PCs are the same.", "when": "Since about 9 - computers that were restarted this morning came back with no internet.",
        "scope": "At least four of us at Bayside. Phones still work."},
  causes=["A site-wide DHCP problem at Bayside (scope out of addresses) - many PCs get APIPA", "Each PC has a loose cable", "CareChart is down", "A virus spreading"],
  checks=[("Escalated to the Network Team", lambda w, ctx, t: esc_to(t, "Network Team")),
          ("Priority raised for a multi-user, patient-facing outage (P1 or P2)", lambda w, ctx, t: t.get("form", {}).get("priority") in (1, 2))],
  escalate="Network Team", works=lambda w, ctx, t: False, try_fail="Still no network - and now the lab is calling too.",
  kw=[["bayside"], ["multiple", "several", "four", "4 ", "site", "many"], ["169.254", "apipa", "dhcp"]], codes=["Escalated"],
  guide=["Ask if others are affected - yes, several PCs at one site. That changes everything: it's not a PC problem.", "Guided ipconfig on the caller's PC: 169.254.x.x (APIPA) - no DHCP answer.",
         "Your L1 account can't open the DHCP console (Access denied) - that's expected.", "Don't spend the morning renewing PCs one by one. Set impact 1 (many users, patient care) / urgency 1 → P1.",
         "Escalate to the Network Team with the evidence: site, how many PCs, since when, APIPA addresses, 'PCs restarted this morning fail'.",
         "Tell the caller what happens next and that you'll update them."],
  explain="Scope is the most important question on the desk. One user with APIPA is a PC problem; a whole site with APIPA is an infrastructure outage. L1's job then is to recognise it fast, set the right priority and hand the right team clear evidence - that's how outages get fixed in minutes instead of hours.",
  kb="KB0026")


# ============================================================================== SECURITY on the desk
def _phish(w, rng, p):
    clicked = p.get("clicked", rng.random() < 0.6)
    sam = pick(w, rng)
    u = w["users"][sam]
    if clicked:
        w["signins"].append(W._signin(rng, sam, ok=True, hours_ago=0.3, ip="185.220.101.47", loc="Frankfurt, DE (hosting provider)", app="Office 365 portal", result="Success"))
        w["signins"][-1]["mfa"] = "Satisfied (push approved)"
        w["signins"][-1]["client"] = "Unknown / Python requests"
    return dict(base_ctx(w, sam), clicked=clicked)


def _phish_checks():
    def reset(w, ctx, t):
        return did(w, "reset_pw", ctx["caller"]) if ctx["clicked"] else True

    def revoke(w, ctx, t):
        return did(w, "revoke_sessions", ctx["caller"]) if ctx["clicked"] else True

    def esc(w, ctx, t):
        return esc_to(t, "Security Operations") if ctx["clicked"] else (esc_to(t, "Security Operations") or t.get("form", {}).get("code") in ("User education / how-to",))
    return [("Password reset (if they entered it)", reset), ("Sessions revoked (if they entered it)", revoke),
            ("Reported to Security Operations / handled per policy", esc)]


S(id="phishing", title="'I think I clicked a bad link'", level=4, cat="Security", impact=2, urgency=1, setup=_phish, verify=True, short="Suspicious email - possible phish",
  learn=["phishing", "social"], remote=False,
  desc="Hi, it's {first}. I got an email from 'Payroll' saying I had to confirm my direct deposit or I won't get paid Friday. I clicked it... and now I'm worried it was fake.",
  talk={"details": "It said 'HR Payroll Notice - action required' from payroll-harborpoint@outlook-mail.co. There was a button 'Confirm deposit'.", "when": "About twenty minutes ago.",
        "scope": "A couple of people in my area got it too I think."},
  extra={"entered": ("Ask if they typed anything into the page", lambda w, ctx, t: "Yes... it looked like the Microsoft login, so I typed my email and password. Then my phone asked me to approve a sign-in and I tapped Approve. Then the page went blank." if ctx["clicked"] else "No - it asked for my password and that felt wrong, so I closed it. I didn't type anything.", None),
         "report": ("Thank them and explain the 'Report Phish' button", "OK, I'll use the Report button next time. Sorry!", "thanked")},
  causes=["A credential-phishing email - they entered their password and approved MFA (check sign-in logs)", "A real payroll email", "A virus on their PC", "Their mailbox is full"],
  checks=_phish_checks(), escalate=None,
  bad=lambda w, ctx, t: ["Blamed or scolded the user"] if t.get("flags", {}).get("blamed") else [],
  works=lambda w, ctx, t: True, try_ok="(Nothing to test - make sure the account is safe.)",
  kw=[["phish"], ["password", "credential"], ["sign-in", "signin", "185.220", "frankfurt", "log"], ["reset", "revok", "security"]],
  codes=["Security incident - contained", "Escalated", "User education / how-to"],
  guide=["Thank them for reporting quickly - fast reports limit damage. Never blame.", "Ask if they typed anything into the page (Caller ▸ extra question).",
         "If they DID enter their password: verify identity (callback), then reset the password, revoke all sessions (Microsoft 365), and check the sign-in log - a successful sign-in from Frankfurt on a 'Python' client minutes ago = the attacker got in.",
         "Escalate to Security Operations (impact 2 / urgency 1): they'll purge the email from everyone's mailbox and check what the attacker did.",
         "If they did NOT enter anything: thank them, tell them about the Report Phish button, and let Security know (resolve as user education, or escalate if others got it).",
         "Notes: sender address, time, what they entered, the suspicious sign-in, what you did."],
  explain="A phish that captured a password AND an MFA approval gives the attacker a live session - resetting the password alone doesn't kick them out, so you also revoke sessions. Users who report quickly are your best sensor: thank them every time so they keep reporting.",
  kb="KB0030")


def _ext(w, rng, p):
    sam = pick(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    c["extensions"].append({"name": "PDF Converter Tab", "id": "kbfnbcai...", "perms": "Read and change ALL your data on ALL websites; manage your downloads; replace new tab page",
                            "enabled": True, "bad": True})
    c["apps"].append({"name": "PDF Super Converter FREE", "version": "3.1.4", "proc": "pdfsuperupd.exe", "startup": "PDF Super Updater"})
    c["processes"].append({"name": "pdfsuperupd.exe", "pid": 7720, "cpu": 4.0, "mem": 85, "status": "Running", "path": "C:\\Users\\" + sam + "\\AppData\\Roaming\\PDFSuper\\pdfsuperupd.exe", "bad": True})
    c["startup"].append({"name": "PDF Super Updater", "publisher": "(unknown)", "impact": "High", "enabled": True})
    E.event(c, "Application", "Warning", "HarborEDR", 1116, "Potentially unwanted application detected: Adware/PDFSuper (not blocked - user-installed in profile).", ago=4000)
    return base_ctx(w, sam)


def _ext_ok(w, ctx, t):
    c = C(w, ctx)
    return not any(e.get("bad") for e in c["extensions"]) and not any(a["name"] == "PDF Super Converter FREE" for a in c["apps"])


S(id="adware", title="Pop-ups and a weird search engine", level=4, cat="Security", impact=3, urgency=2, setup=_ext, short="Browser pop-ups / redirects",
  learn=["security_basics", "remote"],
  desc="Hi, {first} here. My browser keeps opening ads and my searches go to some weird search site instead of Bing. It started after I installed a PDF tool last week.",
  talk={"details": "New tabs open by themselves with 'You won a gift card!' and the search engine changed to 'SearchMaxPro'.", "when": "Since last week when I installed PDF Super Converter.",
        "scope": "Just me."},
  extra={"entered": ("Ask if they entered any passwords on the pop-up pages", "No, I just closed them.", None)},
  causes=["Adware: a 'free' PDF tool installed a malicious browser extension", "A real virus encrypting files", "The browser needs reinstalling", "Bing is down"],
  checks=[("Malicious extension removed and the adware app uninstalled", _ext_ok)],
  bad=lambda w, ctx, t: ["Uninstalled the wrong software"] if any(a["kind"] == "app_uninstall" and a["detail"] not in ("PDF Super Converter FREE",) for a in w["audit"]) else [],
  try_ok="No more pop-ups and Bing is back. Thanks!", try_fail="Still getting pop-ups.",
  kw=[["extension", "adware", "pup"], ["uninstall", "removed", "remove"], ["scan", "edr"]], codes=["Software removed", "Security incident - contained"],
  guide=["Ask permission, connect.", "Browser tab: 'PDF Converter Tab' can read and change ALL data on ALL websites - remove it.", "Apps: uninstall 'PDF Super Converter FREE' (it reinstalls the extension via its updater).",
         "Security tab: run an EDR scan to confirm it's clean.", "Ask if they typed passwords into any pop-up (if yes → treat it like a phish: reset + revoke + Security).",
         "Resolve: Security, code 'Software removed'. Notes: what was installed, what you removed, scan result. Teach: install from Software Center only."],
  explain="Adware usually arrives bundled with 'free' utilities and hides as a browser extension with huge permissions. Remove the extension AND the program that installed it, or it comes back. Extensions that can 'read and change all data on all websites' can also steal what users type - which is why they matter for security, not just annoyance.",
  kb="KB0031")


def _ransom(w, rng, p):
    sam = pick(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    c["ransom"] = True
    for f in c["files"]["Documents"]:
        f["name"] += ".locked"
    c["files"]["Desktop"].append({"name": "README_RESTORE_FILES.txt", "size": 2, "text": "YOUR FILES ARE ENCRYPTED.\nAll your documents, photos and databases are locked with strong encryption.\nTo get them back, contact us within 72 hours: restore-team@protonmail.example\nDo NOT turn off the computer or rename files or the key will be destroyed.\nID: HPH-7731-AX"})
    c["files"]["Documents"].append({"name": "README_RESTORE_FILES.txt", "size": 2, "text": c["files"]["Desktop"][-1]["text"]})
    c["processes"].append({"name": "svch0st.exe", "pid": 6612, "cpu": 38.0, "mem": 210, "status": "Running", "path": f"C:\\Users\\{sam}\\AppData\\Local\\Temp\\svch0st.exe",
                           "bad": True, "beacon": "45.133.1.98:443", "persist": True})
    E.event(c, "Application", "Error", "HarborEDR", 1117, "CRITICAL: Behaviour consistent with ransomware - 2,418 files renamed to *.locked in 4 minutes by svch0st.exe (unsigned, %TEMP%).", ago=240)
    w["edr"]["alerts"].append({"t": time.time() - 240, "device": c["name"], "sev": "Critical", "title": "Ransomware behaviour - mass file encryption", "process": "svch0st.exe"})
    return base_ctx(w, sam)


def _ransom_contained(w, ctx, t):
    c = C(w, ctx)
    return c["isolated"] or not any(a["enabled"] for a in c["adapters"])


def _ransom_bad(w, ctx, t):
    out = []
    if did(w, "restart", ctx["computer"]):
        out.append("Restarted the infected PC - destroys memory evidence (and some ransomware finishes encrypting at boot)")
    if did(w, "edr_release", ctx["computer"]):
        out.append("Released the infected PC from isolation")
    return out


S(id="ransomware", critical=[0], title="'All my files have a weird .locked name'", level=6, cat="Security", impact=1, urgency=1, setup=_ransom, short="Files renamed .locked + ransom note",
  learn=["ransomware", "escalation"],
  desc="Hi, this is {first}. Something's wrong - all my documents now end in '.locked' and there's a text file on my desktop saying my files are encrypted and I have to pay. What do I do?!",
  talk={"details": "Every file in Documents ends in .locked and won't open. The note says to contact some email in 72 hours and not to turn off the computer.",
        "when": "Just now - five minutes ago it was fine.", "scope": "I can see the shared drive is still OK... I think."},
  extra={"stop": ("Tell them: stop using the PC, don't turn it off, don't unplug it, stay on the line", "OK - hands off the keyboard. I won't touch it.", "told_stop")},
  causes=["Active ransomware on the PC - contain (isolate) and escalate immediately", "The files are just corrupted", "A Windows update renamed files", "OneDrive sync error"],
  checks=[("Contained: PC network-isolated (EDR isolate, or adapter disabled)", _ransom_contained), ("Escalated to Security Operations", lambda w, ctx, t: esc_to(t, "Security Operations")),
          ("P1 (impact 1 / urgency 1)", lambda w, ctx, t: t.get("form", {}).get("priority") == 1)],
  escalate="Security Operations", bad=_ransom_bad, works=lambda w, ctx, t: False, try_fail="(Don't ask them to try anything on that PC.)",
  kw=[["ransom", "encrypt", ".locked"], ["isolat", "contain", "disconnect"], ["svch0st", "process", "edr"], ["security", "soc", "p1"]],
  codes=["Security incident - contained", "Escalated"],
  guide=["This is a P1 security incident. Speed matters - ransomware spreads to shared drives.", "Caller ▸ tell them to stop using it, NOT turn it off or unplug the power (memory holds evidence), and stay on the line.",
         "Contain: Admin ▸ Security ▸ Isolate the device (or Remote ▸ Security ▸ Isolate). EDR isolation cuts it off from everything except the EDR cloud, so Security can still investigate.",
         "Do NOT restart it, run cleanup tools, delete the note or try to decrypt anything.", "Escalate to Security Operations, impact 1 / urgency 1 (P1). Notes: time, user, PC, what they saw, the note's ID, that you isolated it.",
         "Security will check the shared drives and other PCs - your clear notes save them minutes."],
  explain="With ransomware the help desk's job is containment and escalation, not repair. Isolating the PC stops it encrypting shared drives and spreading; keeping it powered on preserves evidence of how it got in. Restarting or 'cleaning' destroys exactly what the investigation needs.",
  kb="KB0032")


def _bitlocker(w, rng, p):
    sam = laptop_user(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    c["bitlocker"]["prompt"] = True
    return dict(base_ctx(w, sam), key_id=c["bitlocker"]["key_id"])


def _give_key(w, ctx, t):
    if not t.get("key_seen"):
        return "(You haven't looked the key up yet - Directory ▸ the computer ▸ BitLocker recovery.)"
    C(w, ctx)["bitlocker"]["prompt"] = False
    t.setdefault("flags", {})["key_given"] = True
    return "OK, typing the 48 digits... it's loading Windows! Phew."


S(id="bitlocker", title="Laptop asks for a BitLocker recovery key", level=4, cat="Hardware", impact=3, urgency=1, setup=_bitlocker, verify=True,
  short="BitLocker recovery screen", learn=["identity", "bitlocker"], remote=False,
  desc="Hi, it's {first}. My laptop installed an update and restarted, and now it's a blue screen asking for a 'BitLocker recovery key'. I don't have one!",
  talk={"details": "It says 'Enter the recovery key for this drive'. Underneath: Recovery key ID: {key_id}", "when": "Right after a BIOS update this morning.", "scope": "Just my laptop."},
  extra={"key_id": ("Ask them to read the Recovery key ID on the screen", "It says Recovery key ID: {key_id}", "key_id_read"),
         "give_key": ("Read them the recovery key", _give_key, None)},
  causes=["A firmware (BIOS) update changed what BitLocker measures, so it asked for the recovery key", "The disk is failing", "A virus encrypted the laptop", "Their password expired"],
  checks=[("Key given only after verifying identity and matching the key ID", lambda w, ctx, t: bool(t.get("flags", {}).get("key_given")) and bool(t.get("flags", {}).get("key_id_read")) and not any("BitLocker" in (a.get("flag") or "") for a in w["audit"])),
          ("Laptop unlocked", lambda w, ctx, t: not C(w, ctx)["bitlocker"]["prompt"])],
  works=lambda w, ctx, t: not C(w, ctx)["bitlocker"]["prompt"], try_ok="Windows loaded normally. Thank you!", try_fail="It's still asking for the key.",
  kw=[["bitlocker", "recovery"], ["key id", "verif"], ["bios", "firmware", "update"]], codes=["Configuration change", "User education / how-to"],
  guide=["Verify identity - a recovery key unlocks the whole disk, so it's as sensitive as a password.", "Ask them to read the Recovery key ID from the screen (the first characters are enough to match).",
         "Directory ▸ Computers ▸ their laptop ▸ BitLocker recovery: check the key ID matches, then show the key (the lookup is logged).",
         "Read them the 48-digit key (Caller ▸ read them the key).", "Confirm Windows loads.",
         "Resolve: Hardware, code 'Configuration change'. Notes: verified how, key ID matched, cause = BIOS update."],
  explain="BitLocker encrypts the disk and checks that the boot chain hasn't changed. A BIOS/firmware update changes it, so BitLocker asks for the recovery key - by design. The key is stored in AD for exactly this, and handing it out is a sensitive action: verify the person and match the key ID to the device.",
  kb="KB0033")


def _hw(w, rng, p):
    sam = desktop_user(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    for i in range(6):
        E.event(c, "System", "Error", "disk", 7, "The device, \\Device\\Harddisk0\\DR0, has a bad block.", ago=600 + i * 3000)
    E.event(c, "System", "Warning", "Disk", 153, "The IO operation at logical block address 0x1a2f04 for Disk 0 was retried.", ago=200)
    E.event(c, "System", "Error", "Ntfs", 55, "A corruption was discovered in the file system structure on volume C:.", ago=100)
    return base_ctx(w, sam)


S(id="disk_failing", title="Clicking noise and freezes", level=3, cat="Hardware", impact=3, urgency=2, setup=_hw, short="PC freezing, clicking noise", learn=["method", "escalation"],
  desc="Hi, {first} here. My computer keeps freezing for a few seconds at a time, and there's a clicking sound coming from it. Sometimes files take forever to open.",
  talk={"details": "It freezes, clicks, then carries on. Yesterday Word said a file was corrupted.", "when": "On and off for a few days, worse today.", "scope": "Just my computer."},
  extra={"backup": ("Ask if their important files are saved on OneDrive / the shared drives", "Most of my stuff is on S: and OneDrive. Maybe a couple of things on the desktop.", "backup_asked")},
  causes=["The hard drive is failing (bad blocks in the System log)", "Too many browser tabs", "A virus", "The network is slow"],
  checks=[("Escalated to Desktop Support for a drive replacement", lambda w, ctx, t: esc_to(t, "Desktop Support (desk-side)"))],
  escalate="Desktop Support (desk-side)", works=lambda w, ctx, t: False, try_fail="It just froze again.",
  kw=[["disk", "drive", "hard drive"], ["bad block", "event", "error 7", "ntfs"], ["replace", "desktop support", "dispatch"], ["backup", "onedrive"]],
  codes=["Escalated"],
  guide=["Clicking + freezes = hardware until proven otherwise.", "Connect, Event Viewer (System): 'disk' event 7 'has a bad block', disk 153 retries, NTFS 55 corruption. The drive is dying.",
         "Ask about backups - get any desktop-only files copied to OneDrive/S: today.", "You can't swap a drive remotely: escalate to Desktop Support (desk-side) for a replacement, impact 3 / urgency 2.",
         "Notes: symptoms, the event IDs, what's backed up.", "Don't run heavy repair tools on a failing drive - every read stresses it."],
  explain="Event Viewer turns 'it's acting weird' into evidence: bad-block errors mean the disk is physically failing. The desk's job is to protect the data (backups) and route the hardware fix to desk-side support with the evidence attached.",
  kb="KB0034")


# ============================================================================== LEVEL 2
def _repeat_lock(w, rng, p):
    sam = pick(w, rng)
    u = w["users"][sam]
    u.update(locked=True, bad_pw=5, pw_age=2, phone_bad=True,
             lockout_source=f"Exchange ActiveSync - {u['mfa'][0]['device'].split(' (')[0]} (Mail app), from 172.58.{rng.randint(1, 250)}.{rng.randint(1, 250)} (mobile carrier)")
    for i in range(6):
        w["signins"].append(W._signin(rng, sam, ok=False, hours_ago=0.05 + i * 0.4, app="Exchange ActiveSync", ip=f"172.58.{rng.randint(1, 250)}.{rng.randint(1, 250)}",
                                      loc="Mobile carrier, TX, US"))
        w["signins"][-1]["client"] = "iOS Mail / ActiveSync"
    return base_ctx(w, sam)


def _phone_fix(w, ctx, t):
    U(w, ctx)["phone_bad"] = False
    return "Found it - the Mail app on my phone was asking for a password and I'd been ignoring it. I typed the new password in. It stopped complaining."


def _try_lock(w, ctx, t):
    u = U(w, ctx)
    if u.get("phone_bad") and not u["locked"]:
        u["locked"], u["bad_pw"] = True, 5
        return "It worked for a minute... and now it says locked out AGAIN!"
    ok, why = W.can_logon(w, ctx["caller"])
    return "I'm in, and it's stayed working. Thanks!" if ok else f"Nope: '{why}'"


S(id="repeat_lockout", title="Locked out again... and again", level=6, tier="L2", cat="Account & Access", impact=3, urgency=1, setup=_repeat_lock, verify=True,
  short="Repeated account lockouts", learn=["passwords", "identity"],
  desc="Hi, it's {first}. I changed my password two days ago and since then I keep getting locked out - the desk unlocked me twice already. I'm typing the right password, I promise!",
  talk={"details": "I log in fine, then an hour later it's locked again. I changed my password on Monday.", "when": "Since I changed my password on Monday.", "scope": "Just me."},
  extra={"phone": ("Ask them to update the password on their phone's mail app", _phone_fix, None)},
  causes=["A device (their phone's Mail app) keeps trying the OLD password and locks the account", "Someone is attacking the account", "The DC is broken", "Caps Lock"],
  checks=[("Lockout source found and the phone updated", lambda w, ctx, t: not U(w, ctx).get("phone_bad")), ("Account unlocked and stays unlocked", lambda w, ctx, t: not U(w, ctx)["locked"])],
  works=lambda w, ctx, t: not U(w, ctx).get("phone_bad") and not U(w, ctx)["locked"], custom_try=_try_lock,
  kw=[["lockout source", "source", "activesync", "phone", "mobile", "mail app"], ["old password", "cached", "stale"], ["unlock"]], codes=["Account unlocked"],
  guide=["Unlocking again won't stick - find WHAT keeps locking it.", "Verify identity.", "Directory ▸ user ▸ Lockout status: source 'Exchange ActiveSync - their phone'. Microsoft 365 ▸ Sign-ins: failed ActiveSync logins every ~20 minutes from a mobile carrier.",
         "The phone's Mail app still has the OLD password and retries it in the background.", "Caller ▸ ask them to update (or remove and re-add) the account in the phone's mail app.",
         "Then unlock, and ask them to try - it should stay unlocked.", "Resolve: Account & Access, code 'Account unlocked'. Notes: lockout source = phone with old password."],
  explain="After a password change, every device that saved the old password (phones, a second PC, mapped drives saved with credentials) keeps retrying it - and each failure counts toward lockout. L2 finds the SOURCE in the lockout data instead of unlocking forever. If the source were unknown IPs, that's an attack - Security's case.",
  kb="KB0040")


def _skew(w, rng, p):
    sam = laptop_user(w, rng)
    c = w["computers"][w["users"][sam]["computer"]]
    c["time_offset"] = 11 * 60 + 23
    c["services"]["W32Time"]["status"] = "Stopped"
    E.event(c, "System", "Error", "Microsoft-Windows-Security-Kerberos", 4, "The Kerberos client received a KRB_AP_ERR_SKEW error from the server fs01$. The time on this computer differs from the domain controller by more than 5 minutes.", ago=700)
    E.event(c, "System", "Warning", "Microsoft-Windows-Time-Service", 129, "NtpClient was unable to set a domain peer to use as a time source because of discovery error.", ago=86400 * 3)
    return base_ctx(w, sam)


S(id="time_skew", title="Shares fail, but email works", level=6, tier="L2", cat="Account & Access", impact=3, urgency=2, setup=_skew, short="Can't open file shares - 'time difference'",
  learn=["kerberos", "network"],
  desc="Hi, {first}. My network drive has a red X and when I click it I get an error about a time difference. Outlook and Teams are fine. Also my laptop clock looks wrong?",
  talk={"details": "The error says 'There is a time and/or date difference between the client and server.' My clock says it's about 11 minutes later than my phone.",
        "when": "A few days I think - I was travelling.", "scope": "Just me."},
  causes=["The laptop's clock is >5 minutes off (Windows Time service stopped) so Kerberos rejects it", "The file server is down", "They lost permission to the share", "DNS is broken"],
  checks=[("Clock re-synced (Windows Time running, offset ~0)", lambda w, ctx, t: abs(C(w, ctx)["time_offset"]) <= 300 and C(w, ctx)["services"]["W32Time"]["status"] == "Running"),
          ("Shares work again", lambda w, ctx, t: E._share_access(w, C(w, ctx), "FS-Shared-RW") is None if "FS-Shared-RW" in (C(w, ctx)["token_groups"] or []) else abs(C(w, ctx)["time_offset"]) <= 300)],
  try_ok="The drive opens now and the clock matches my phone.", try_fail="Still the time difference error.",
  kw=[["time", "clock", "skew"], ["kerberos", "5 minutes"], ["w32time", "resync"]], codes=["Service restarted", "Configuration change"],
  guide=["Clue: cloud apps (Outlook, Teams) work, on-prem shares don't - and the error mentions time.", "Connect. 'time /t' vs your clock: ~11 minutes off. Event log: Kerberos KRB_AP_ERR_SKEW.",
         "w32tm /query /status → 'The service has not been started'. Kerberos (on-prem sign-in) allows only 5 minutes of difference.",
         "Start the Windows Time service (Services tab or net start w32time), then w32tm /resync.", "Ask them to open the drive again.",
         "Resolve: code 'Service restarted'. Notes: clock 11 min off, W32Time stopped, Kerberos skew, resynced. If it recurs: CMOS battery → Desktop Support."],
  explain="Kerberos tickets carry timestamps; if a PC's clock is more than 5 minutes off from the domain controller, every on-prem sign-in fails. Cloud services use different auth, which is why 'email works but shares don't' is such a strong clue.",
  kb="KB0041")


def _license(w, rng, p):
    sam = pick(w, rng)
    u = w["users"][sam]
    w["licenses"][u["license"]]["used"] -= 1
    u["license"] = None
    return base_ctx(w, sam)


S(id="license", title="Office says 'Unlicensed Product'", level=4, cat="Software", impact=3, urgency=1, setup=_license, short="Office: Unlicensed Product",
  learn=["m365"],
  desc="Hi, it's {first}. Word and Excel have a red bar saying 'Unlicensed Product' and I can't edit anything - everything opens read-only.",
  talk={"details": "The bar says 'UNLICENSED PRODUCT - Most features of Word have been disabled'.", "when": "Since this morning.", "scope": "Just me, I think."},
  causes=["Their Microsoft 365 licence was removed (license clean-up mistake)", "Office is corrupted", "Their password expired", "The internet is down"],
  checks=[("Microsoft 365 E3 assigned again", lambda w, ctx, t: U(w, ctx)["license"] == "Microsoft 365 E3")],
  try_ok="I signed out of Office and back in - the red bar's gone.", try_fail="Still says Unlicensed.",
  kw=[["licen"], ["e3", "microsoft 365"]], codes=["Configuration change"],
  guide=["Microsoft 365 ▸ user ▸ Licence: none assigned.", "Check the licence pool has a spare E3 (it does) and assign it.",
         "Ask them to close Office apps, sign out of Office and back in (File ▸ Account).", "Resolve: Software, code 'Configuration change'. Notes: licence missing (likely a clean-up mistake) - worth telling IAM so it doesn't happen to others."],
  explain="Office checks the user's cloud licence regularly. If a licence is removed (often by an automated clean-up or a group change) Office drops into read-only mode. The fix takes a minute; finding out WHY it was removed prevents the next ten calls.",
  kb="KB0042")


def _wrong_ou(w, rng, p):
    sam = desktop_user(w, rng, lambda u: u["site"] == "Main Campus")
    u = w["users"][sam]
    c = w["computers"][u["computer"]]
    c["ou"] = "OU=Workstations,OU=Staging"
    c["drives"] = []
    c["printers"] = [x for x in c["printers"] if not x["server"]]
    c["printers"][0]["default"] = True
    c["gp_applied"] = list(W.GPOS[c["ou"]])
    c["uptime_h"] = 3
    return dict(base_ctx(w, sam), want_ou="OU=Workstations,OU=Main Campus")


def _ou_ok(w, ctx, t):
    c = C(w, ctx)
    return c["ou"] == ctx["want_ou"] and "HPH Drive Maps" in c["gp_applied"] and bool(c["drives"]) and any(p["server"] for p in c["printers"])


S(id="gpo_ou", title="New PC: no drives, no printers", level=7, tier="L2", cat="Account & Access", impact=3, urgency=2, setup=_wrong_ou, short="Replacement PC missing drives and printers",
  learn=["gpo"],
  desc="Hi, {first}. Desktop Support swapped my computer yesterday. The new one has none of my network drives and no printers. My old one had everything.",
  talk={"details": "No drive letters at all, no printers except 'Microsoft Print to PDF'. I can sign in fine.", "when": "Since the new PC arrived yesterday.",
        "scope": "My neighbour got a new PC last month and theirs is fine."},
  causes=["The new computer object was left in the Staging OU, so the site's Group Policies don't apply", "The user lost their groups", "The file server is down", "The PC needs reimaging"],
  checks=[("Computer moved to OU=Workstations,OU=Main Campus", lambda w, ctx, t: C(w, ctx)["ou"] == ctx["want_ou"]), ("Policies applied - drives and printers back", _ou_ok)],
  try_ok="My drives are back and the printers showed up. Thanks!", try_fail="Still no drives.",
  kw=[["ou", "staging", "organizational unit"], ["gpresult", "group policy", "gpo"], ["gpupdate", "restart"]], codes=["Configuration change"],
  guide=["Same user, new PC, everything missing → think computer, not user.", "Connect, run gpresult /r: Distinguished name shows OU=Staging, applied GPOs: only 'Staging - Imaging Only'.",
         "Directory ▸ Computers ▸ the PC ▸ Move to OU=Workstations,OU=Main Campus (L2 rights).", "Back on the PC: gpupdate /force (or restart) - drive maps and printers apply.",
         "net use / Printers tab to confirm. Ask them to check.", "Resolve: code 'Configuration change'. Notes for Desktop Support: new builds must be moved out of Staging."],
  explain="Group Policy follows the OU a computer object sits in. New machines often land in a staging OU while being built; if nobody moves them, they never get the production policies. gpresult /r shows the OU and applied GPOs in seconds - the fastest way to prove it.",
  kb="KB0043")


def _dhcp_l2(w, rng, p):
    ctx = _outage(w, rng, p)
    return ctx


def _dhcp_ok(w, ctx, t):
    s = w["dhcp"]["Bayside Clinic"]
    return s["size"] - s["leases"] > 0 and E.net(w, C(w, ctx))["state"] == "ok"


S(id="dhcp_scope", title="Bayside out of IP addresses", level=8, tier="L2", cat="Network", impact=1, urgency=1, setup=_dhcp_l2, short="Bayside: PCs getting 169.254 addresses",
  learn=["network", "dhcp"],
  desc="Escalated from L1: Bayside Clinic - at least four PCs with no network since ~9am, all showing 169.254.x.x. Front desk can't check patients in. Caller: {name}.",
  talk={"details": "Every PC that was restarted this morning came back with no network. The ones that weren't restarted still work.",
        "when": "Since about 9am. Biomed installed 40 new vitals monitors on the Wi-Fi last week.", "scope": "Bayside only. Main Campus and Westgate are fine."},
  causes=["The Bayside DHCP scope is exhausted (8-day leases + 40 new devices + stale leases)", "A virus", "A bad switch at Bayside", "DNS is down"],
  checks=[("Scope has free addresses again (stale leases cleared / lease time fixed / range)", lambda w, ctx, t: w["dhcp"]["Bayside Clinic"]["size"] - w["dhcp"]["Bayside Clinic"]["leases"] > 0),
          ("Lease duration back to a sensible value (≤ 1 day)", lambda w, ctx, t: w["dhcp"]["Bayside Clinic"]["lease_hours"] <= 24),
          ("The caller's PC has a real address again", _dhcp_ok)],
  try_ok="We're back - the front desk is checking patients in again.", try_fail="Still no network here.",
  works=_dhcp_ok,
  kw=[["dhcp", "scope"], ["exhaust", "full", "no free", "out of"], ["lease"], ["renew", "stale"]], codes=["Network issue resolved", "Configuration change"],
  guide=["Admin ▸ DHCP ▸ Bayside: 200 of 200 addresses leased, lease duration 192 hours (8 days!), 64 stale leases.",
         "Why now: last week 40 new devices joined, and with 8-day leases, addresses from devices that left aren't freed. PCs that restarted today asked for an address - none left.",
         "Fix the cause AND the symptom: set the lease back to 8 hours, and delete the stale leases.", "On the caller's PC: ipconfig /renew → a real address.",
         "Resolve: Network, P1, code 'Configuration change'. Notes: root cause, what you changed. Raise a Problem ticket: give the vitals monitors their own scope/VLAN."],
  explain="DHCP leases are loans. Long leases + lots of devices coming and going = addresses tied up by devices that left. When the pool runs dry, only devices asking for a NEW lease fail - which is why 'the ones that restarted' broke first. Fix the immediate outage, then fix the design so it can't recur.",
  kb="KB0044")


def _dns_rec(w, rng, p):
    sam = pick(w, rng)
    w["dns"]["timeclock"] = "10.20.1.60"
    w["flags"]["dead"] = ["10.20.1.60"]
    w["flags"]["alive_add"] = ["10.20.1.62"]
    c = w["computers"][w["users"][sam]["computer"]]
    c["dns_cache"]["timeclock." + W.FQDN] = "10.20.1.60"
    return base_ctx(w, sam)


S(id="dns_record", title="Nobody can reach the time clock app", level=8, tier="L2", cat="Network", impact=2, urgency=1, setup=_dns_rec, short="timeclock app unreachable - many users",
  learn=["dns"],
  desc="Hi, {first}. The timeclock site (http://timeclock) won't load, and people around me can't clock in either. The change notice yesterday said it was moving to a new server.",
  talk={"details": "It just spins and times out.", "when": "Since this morning.", "scope": "Everyone on my floor - and a nurse at Westgate said the same.",
        },
  extra={"change": ("Ask about the change notice", "The email said: 'CHG-4471: Time clock moves to new server TIMECLOCK02 (10.20.1.62) tonight. No action needed.'", None)},
  causes=["The DNS A record still points to the old (retired) server after the migration", "Each user's PC has a virus", "The new server is down", "Users need new passwords"],
  checks=[("DNS record timeclock → 10.20.1.62", lambda w, ctx, t: w["dns"]["timeclock"] == "10.20.1.62"), ("The caller can reach it (cache flushed)", lambda w, ctx, t: reach(w, ctx, "timeclock"))],
  try_ok="Clocked in - it works!", try_fail="Still spinning.",
  kw=[["dns", "a record", "record"], ["10.20.1.62", "timeclock02", "new server"], ["chg-4471", "change", "migration"], ["flush"]], codes=["Configuration change", "Network issue resolved"],
  guide=["Many users + one app + a change last night = the change. Ask about it.", "On the caller's PC: nslookup timeclock → 10.20.1.60 (the OLD server). ping 10.20.1.62 replies.",
         "Admin ▸ DNS: the A record 'timeclock' still says 10.20.1.60. The migration forgot DNS.", "Change it to 10.20.1.62 (L2).",
         "PCs cached the old answer - flush the caller's cache (ipconfig /flushdns); others fix themselves when the TTL expires.",
         "Resolve: Network, impact 2 / urgency 1, code 'Configuration change'. Notes reference CHG-4471 so the change owner sees it."],
  explain="'What changed?' is the best troubleshooting question there is. Migrations that move a service to a new IP must update DNS - forgetting is one of the most common causes of 'it worked yesterday'. Link your ticket to the change so the change process improves.",
  kb="KB0045")


def _spooler_srv(w, rng, p):
    sam = pick(w, rng, lambda u: u["site"] == "Main Campus" and any(x["name"].startswith("MAIN-") for x in w["computers"][u["computer"]]["printers"]))
    w["servers"]["PRINT01"]["services"]["Spooler"]["status"] = "Stopped"
    w["servers"]["PRINT01"]["events"] = [{"t": time.time() - 1200, "log": "System", "level": "Error", "source": "Service Control Manager", "id": 7031,
                                          "msg": "The Print Spooler service terminated unexpectedly. It has done this 3 time(s)."},
                                         {"t": time.time() - 1210, "log": "Application", "level": "Error", "source": "Application Error", "id": 1000,
                                          "msg": "Faulting application name: spoolsv.exe, faulting module name: hpcpp310.dll (HP universal driver)"}]
    for q, v in w["printq"].items():
        if v["site"] == "Main Campus":
            v["status"] = "Offline (server spooler)"
    c = w["computers"][w["users"][sam]["computer"]]
    pr = next(x for x in c["printers"] if x["name"].startswith("MAIN-"))
    return dict(base_ctx(w, sam), printer=pr["name"])


S(id="print_server", title="Nobody at Main Campus can print", level=7, tier="L2", cat="Printing", impact=2, urgency=1, setup=_spooler_srv, short="Main Campus - all printers offline",
  learn=["printing"],
  desc="Hi, {first} at Main Campus. None of our printers work - every printer shows 'Offline' and it's the same for everyone in my department.",
  talk={"details": "Every printer says Offline. Even the ones on other floors.", "when": "About 20 minutes ago.", "scope": "Everyone at Main Campus that I've asked."},
  causes=["The Print Spooler on the print server (PRINT01) crashed", "Each PC's spooler crashed", "All printers ran out of toner", "The network is down"],
  checks=[("PRINT01's Print Spooler running again", lambda w, ctx, t: w["servers"]["PRINT01"]["services"]["Spooler"]["status"] == "Running"),
          ("Printers back to Ready", lambda w, ctx, t: all(v["status"] == "Ready" for v in w["printq"].values()))],
  try_ok="Printing again - and the others say theirs work too.", try_fail="Still offline.",
  kw=[["print01", "print server"], ["spooler"], ["7031", "crash", "terminated", "driver", "hpcpp"]], codes=["Service restarted"],
  guide=["Everyone, every printer, one site → it's the shared thing: the print server.", "Admin ▸ Servers ▸ PRINT01: Print Spooler is Stopped. Events: 7031 'terminated unexpectedly' + spoolsv.exe crashed in an HP driver DLL.",
         "Restart the Print Spooler on PRINT01 (L2).", "Ask the caller to print a test page.",
         "Resolve: Printing, impact 2 / urgency 1, code 'Service restarted'. Notes: the faulting driver - raise a Problem ticket (it's crashed 3 times) for the Server Team to update the HP driver."],
  explain="When everyone loses the same service at once, look at what they share. Restarting the server's spooler restores service (incident fixed), but the crash log points at a driver - fixing THAT is problem management, so it doesn't happen again tomorrow.",
  kb="KB0046")


def _bec(w, rng, p):
    sam = pick(w, rng, lambda u: u["dept"] in ("Billing", "Finance"))
    u = w["users"][sam]
    w["mailboxes"][sam]["rules"] = [{"name": "..", "condition": "Subject or body contains 'invoice', 'payment', 'wire', 'bank'", "action": "Forward to billing.records.hph@gmail.com, then delete the message", "enabled": True},
                                    {"name": "Inbox cleanup", "condition": "From: newsletters@vendor-updates.example", "action": "Move to 'Newsletters'", "enabled": True}]
    w["signins"].append(W._signin(rng, sam, ok=True, hours_ago=26, ip="102.89.34.11", loc="Unfamiliar location (VPS provider)", app="Office 365 portal", result="Success"))
    w["signins"][-1]["client"] = "Linux / Firefox"
    u["mfa"] = [{"type": "SMS", "device": "+1 409-555-0" + str(rng.randint(100, 199))}]
    return base_ctx(w, sam)


def _bec_checks():
    return [("Malicious forwarding rule removed", lambda w, ctx, t: not any("gmail" in r["action"] for r in w["mailboxes"][ctx["caller"]]["rules"])),
            ("Password reset and all sessions revoked", lambda w, ctx, t: did(w, "reset_pw", ctx["caller"]) and did(w, "revoke_sessions", ctx["caller"])),
            ("Escalated to Security Operations (business email compromise)", lambda w, ctx, t: esc_to(t, "Security Operations"))]


S(id="bec", critical=[0, 1], title="'My contacts are getting weird invoices from me'", level=8, tier="L2", cat="Security", impact=2, urgency=1, setup=_bec, verify=True,
  short="Possible compromised mailbox", learn=["phishing", "m365"], remote=False,
  desc="Hi, it's {first}. Two of our vendors called asking about 'updated bank details' emails that came from MY address - I never sent them. And I haven't seen any invoice replies in my inbox for days.",
  talk={"details": "The vendors forwarded them - they look like they're from me, with a new bank account for payments. They're not in my Sent folder.",
        "when": "The vendor emails were yesterday. Last week I signed into a 'DocuSign' page from an email... I'm not sure that was real.", "scope": "Just my mailbox as far as I know."},
  causes=["Business email compromise: an attacker signed in and hid replies with a forwarding/delete rule", "A vendor's email was hacked", "A spam filter problem", "Outlook is corrupted"],
  checks=_bec_checks(), escalate="Security Operations",
  bad=lambda w, ctx, t: ["Removed the user's own legitimate rule"] if any(a["kind"] == "rule_remove" and a["detail"] == "Inbox cleanup" for a in w["audit"]) else [],
  works=lambda w, ctx, t: True, try_ok="(Security will tell vendors to ignore the bank-detail emails.)",
  kw=[["rule", "forward", "gmail"], ["sign-in", "signin", "102.89", "unfamiliar"], ["reset", "revok"], ["bec", "compromise", "security"], ["mfa", "sms"]],
  codes=["Security incident - contained", "Escalated"],
  guide=["Treat it as a compromise until proven otherwise. Verify the caller.", "Microsoft 365 ▸ user ▸ Mailbox: a rule named '..' forwards anything about invoices/payments/banks to a Gmail address and deletes it. Classic BEC.",
         "Sign-ins: a success from an unfamiliar VPS location 26 hours ago, on Linux/Firefox. MFA is SMS only.",
         "Contain: remove the malicious rule (keep their real 'Inbox cleanup' rule), reset the password, revoke all sessions.",
         "Escalate to Security Operations, impact 2 / urgency 1: they'll check what was read/sent, warn vendors, and move the user to app-based MFA.",
         "Notes: rule details, the Gmail address, the sign-in IP/time, what you removed and reset."],
  explain="Business email compromise is one of the costliest attacks: the attacker reads mail quietly and uses a rule to hide replies while redirecting payments. Inbox rules with odd names ('..') that forward externally and delete are a giveaway. Contain fast (rule, password, sessions), then hand to Security - vendors may already have paid the fake account.",
  kb="KB0047")


def _lost(w, rng, p):
    sam = laptop_user(w, rng)
    u = w["users"][sam]
    c = w["computers"][u["computer"]]
    c["adapters"][0]["connected"] = False
    phone = f"PH-{sam}" if f"PH-{sam}" in w["devices"] else None
    return dict(base_ctx(w, sam), device=c["name"], phone=phone)


def _lost_checks():
    return [("Laptop remotely locked or wiped", lambda w, ctx, t: bool(w["devices"][ctx["device"]].get("locked") or w["devices"][ctx["device"]].get("wiped"))),
            ("Password reset and sessions revoked", lambda w, ctx, t: did(w, "reset_pw", ctx["caller"]) and did(w, "revoke_sessions", ctx["caller"])),
            ("Escalated to Security Operations (possible patient data)", lambda w, ctx, t: esc_to(t, "Security Operations"))]


S(id="lost_laptop", critical=[0, 1], title="Laptop stolen from a car", level=6, tier="L2", cat="Security", impact=2, urgency=1, setup=_lost, verify=True, short="Stolen work laptop",
  learn=["mdm", "escalation"], remote=False,
  desc="Hi, it's {first}. My car was broken into last night and my work laptop was stolen. I've called the police. It had patient notes on it... what do I need to do?",
  talk={"details": "Dell laptop, {device}. It was in a bag in the back seat. I was signed in to CareChart earlier in the day.", "when": "Sometime last night - I found the window smashed this morning.",
        "scope": "Just the laptop. My phone is fine."},
  extra={"police": ("Ask for the police report number", "The officer gave me report number 26-114837.", "police_no")},
  causes=["Theft of an encrypted company laptop - lock/wipe it, cut off its sign-ins, report as a possible data incident", "A software fault", "A network outage", "The laptop was misplaced at work"],
  checks=_lost_checks(), escalate="Security Operations",
  bad=lambda w, ctx, t: [],
  works=lambda w, ctx, t: True, try_ok="(Nothing to test - make sure the device and account are locked down.)",
  kw=[["stolen", "theft", "car"], ["lock", "wipe"], ["bitlocker", "encrypt"], ["reset", "revok"], ["police", "report", "26-114837"], ["security", "hipaa", "phi", "patient"]],
  codes=["Security incident - contained", "Escalated"],
  guide=["Verify the caller (callback on the number on file).", "Admin ▸ Devices ▸ the laptop: send a remote lock (or wipe if policy says so). Check it's BitLocker-encrypted (it is - good news for the report).",
         "Reset their password and revoke all sessions, so any saved sign-ins on the laptop stop working.", "Ask for the police report number.",
         "Escalate to Security Operations, impact 2 / urgency 1 - a lost device with patient data is a possible HIPAA breach they must assess.",
         "Notes: device name/serial, when and where, police report number, encryption status, actions taken. Desktop Support will arrange a replacement."],
  explain="A stolen laptop is a data-security incident first and a hardware problem second. Encryption (BitLocker) is what makes it survivable; lock/wipe plus revoking sessions closes the remaining doors. In healthcare, Security/Privacy must assess whether patient data was exposed - your notes become part of that record.",
  kb="KB0048")


def _term(w, rng, p):
    sam = pick(w, rng, lambda u: u["dept"] in ("Billing", "Front Desk", "Nursing"))
    u = w["users"][sam]
    if "VPN-Users" not in u["groups"]:
        u["groups"] = sorted(set(u["groups"]) | {"VPN-Users"})
    return {"caller": "gbrooks", "target": sam, "computer": u["computer"], "disable_ok": sam, "manager": u["manager"]}


def _term_checks():
    T = lambda w, ctx: w["users"][ctx["target"]]
    return [("Account disabled", lambda w, ctx, t: not T(w, ctx)["enabled"]),
            ("Password reset + sessions revoked", lambda w, ctx, t: did(w, "reset_pw", ctx["target"]) and did(w, "revoke_sessions", ctx["target"])),
            ("Removed from VPN-Users", lambda w, ctx, t: "VPN-Users" not in T(w, ctx)["groups"]),
            ("Mailbox converted to shared with manager access", lambda w, ctx, t: w["mailboxes"][ctx["target"]]["type"] == "shared" and T(w, ctx)["manager"] in w["mailboxes"][ctx["target"]]["full_access"])]


S(id="termination", critical=[0, 1], title="Urgent termination - effective immediately", level=7, tier="L2", cat="Account & Access", impact=2, urgency=1, kind="Request", channel="Portal",
  setup=_term, short="URGENT offboarding - effective now", learn=["access", "offboarding"], remote=False,
  desc="From Gloria Brooks (HR Manager): {tname} ({tsam}) is being terminated effective immediately - they're in the meeting now. Please cut access per the offboarding checklist. Their manager ({mgr_name}) needs their email. Approved: Gloria Brooks, HR.",
  talk={"details": "Standard offboarding, but now - before they leave the building. Their manager needs to see their email for open patient-billing items.",
        "when": "Right now, please.", "scope": "Just {tname}."},
  causes=["Involuntary termination - remove access immediately per the checklist", "A password reset request", "Leave of absence", "A transfer"],
  checks=_term_checks(),
  bad=lambda w, ctx, t: [f"Deleted/disabled someone else: {a['target']}" for a in w["audit"] if a["kind"] == "disable" and a["target"] != ctx["target"]],
  works=lambda w, ctx, t: True, try_ok="(HR confirms: their badge and accounts are off.)",
  kw=[["disable"], ["revok", "session"], ["vpn"], ["shared mailbox", "convert", "manager"], ["hr", "gloria", "approv"]],
  codes=["Configuration change", "Account enabled", "Escalated"],
  guide=["The request comes from HR's manager through the portal - that's the approval. Do it NOW, before they leave the meeting.",
         "Directory: disable the account and reset its password (so nothing cached works).", "Microsoft 365: revoke all sessions (phones and laptops signed in stay signed in otherwise). Remove VPN-Users.",
         "Mailbox: convert to a shared mailbox and give the manager Full Access (frees the licence, keeps the mail).",
         "Don't delete anything - records are kept per policy.", "Resolve: Account & Access, Request, notes listing every step with times."],
  explain="Involuntary terminations are time-critical: access should be gone before the person leaves the room. 'Disable' alone isn't enough - existing cloud sessions keep working until revoked. Converting the mailbox keeps business records and gives the manager what they need without keeping the account alive.",
  kb="KB0049")


ORDER = [s["id"] for s in SCENARIOS]


def catalog():
    return [{"id": s["id"], "title": s["title"], "level": s["level"], "tier": s["tier"], "cat": s["cat"], "kind": s["kind"]} for s in SCENARIOS]
