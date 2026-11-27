"""The campaign's world: Kestrel Logistics' people, places and systems, and BRACKISH TIDE's infrastructure. Shared by every beat so the
story stays consistent. All fictional: .example domains, documentation IP ranges (192.0.2.0/24, 198.51.100.0/24, 203.0.113.0/24),
555 phone numbers, and made-up CVEs and vendors."""
import calendar


def day(y, m, d):
    return calendar.timegm((y, m, d, 0, 0, 0))


def cdt(day_epoch, hhmm, sec=0):
    """UTC epoch for a Houston clock time (CDT = UTC-5 in October)."""
    h, m = map(int, hhmm.split(":"))
    return day_epoch + (h + 5) * 3600 + m * 60 + sec


MON, TUE, WED, THU, FRI_BEFORE = day(2026, 10, 5), day(2026, 10, 6), day(2026, 10, 7), day(2026, 10, 8), day(2026, 10, 2)

# ---- Kestrel
DOMAIN = "kestrel.example"
HQ_IP = "198.51.100.14"          # Houston HQ egress
WH_IP = "198.51.100.77"          # Galveston warehouse
VPN_IP = "198.51.100.20"         # the SSL VPN appliance
PEOPLE = {   # user: (name, department, title, workstation)
    "rdelgado": ("Rosa Delgado", "Dispatch", "Dispatch Coordinator", "KST-DSP-114"),
    "mtorres": ("Miguel Torres", "Dispatch", "Dispatcher", "KST-DSP-109"),
    "dwashington": ("Darius Washington", "Fleet Maintenance", "Fleet Supervisor", "KST-FLT-031"),
    "kpham": ("Kim Pham", "Finance", "Accounts Payable Specialist", "KST-FIN-022"),
    "jnguyen": ("Jenny Nguyen", "Customer Service", "Customer Service Rep", "KST-CSR-047"),
    "lortega": ("Luis Ortega", "Dispatch", "Dispatch Manager", "KST-DSP-101"),
    "sbrooks": ("Sam Brooks", "IT Service Desk", "Service Desk Analyst", "KST-IT-005"),
    "aharris": ("Andre Harris", "Warehouse", "Warehouse Lead", "KST-WH-012"),
    "cmills": ("Carla Mills", "HR", "HR Generalist", "KST-HR-008"),
    "bfoster": ("Ben Foster", "Sales", "Account Executive", "KST-SAL-019"),
    "ghollis": ("Greg Hollis", "Operations", "Regional Operations Manager (Beaumont)", "KST-BMT-003"),
    "tweller": ("Tom Weller", "Finance", "CFO", "KST-EXE-002"),
    "pshah": ("Priya Shah", "Legal", "General Counsel", "KST-LEG-001"),
    "nbrennan": ("Nadia Brennan", "Security", "Security Operations Manager", "KST-SEC-001"),
}

# ---- BRACKISH TIDE
MFA_IP = "203.0.113.47"                     # prologue: MFA fatigue
PHISH_DOMAIN = "kestrel-logistic.example"   # look-alike sender domain (no 's')
PHISH_FROM = f"accounts@{PHISH_DOMAIN}"
PHISH_SRC_IP = "192.0.2.211"                # the sending mail server
HARVEST_DOMAIN = "kestrel-docs.example"     # credential-harvest page
HARVEST_IP = "203.0.113.61"
C2_DOMAIN = "cdn-sync.example"
C2_IP = "203.0.113.88"
REMIT = "ap-remittance@kestrel-remit.example"
VISH_PHONE = "(409) 555-0173"
VPN_SPRAY_NET = "203.0.113."                # password spray sources .100-.140
VPN_WIN_IP = "203.0.113.122"
ISAC = "Gulf Coast Maritime & Logistics ISAC"

# ---- Act 2 (Mon 12 - Fri 16 Oct)
MON2, TUE2, WED2, THU2, FRI2, SAT1 = day(2026, 10, 12), day(2026, 10, 13), day(2026, 10, 14), day(2026, 10, 15), day(2026, 10, 16), day(2026, 10, 10)
DC = ("DC01", "10.10.1.5")
FS = ("FS01", "10.10.1.20")
BKP = ("BKP01", "10.10.1.30")
FIN022 = ("KST-FIN-022", "10.10.30.22")
FLT031 = ("KST-FLT-031", "10.10.60.31")
C2B_DOMAIN = "telemetry-cdn.example"        # the loader's second C2, used by the scheduled tasks
C2B_IP = "203.0.113.91"
ROGUE = "svc_print2"
ROASTED = ["svc_routemaster", "svc_backup", "svc_sqlrpt"]
PORTAL = "track.kestrel.example"
SCRAPER_IP = "203.0.113.140"
SCRAPER_ACCT = "freightdeals-llc"
GHOLLIS_IP = "203.0.113.129"

# ---- Act 3 (Mon 19 - Sat 24 Oct): the insider
MON3, TUE3, WED3, THU3, FRI3, SAT3 = day(2026, 10, 19), day(2026, 10, 20), day(2026, 10, 21), day(2026, 10, 22), day(2026, 10, 23), day(2026, 10, 24)
INSIDER = "tkeller"                           # not in PEOPLE on purpose: Act 1's generated logs draw on PEOPLE
INSIDER_NAME = "Travis Keller"
INSIDER_TITLE = "Dispatch Lead (night shift)"
INSIDER_HOST = ("KST-DSP-101", "10.10.20.1")
INSIDER_MGR = "Carla Ruiz, Dispatch Manager"
INSIDER_APP_ACCT = "rm_tkeller"               # RouteMaster's own login - not tied to Active Directory
INSIDER_EXT_MAIL = "loadboard.tk@mailbox.example"
USB_SERIAL = "4C530001230915112553"            # SanDisk Ultra USB 3.0
FILEDROP = "filedrop.example"
FILEDROP_IP = "203.0.113.170"
TMS = "routemaster.kestrel.example"           # Kestrel's transport management system
BUYER = "brine_broker"                        # the handle buying the manifests
CHANNEL = "Gulf Freight Leads"                # the paid channel selling them
WALLET = "bc1q8tide0x4brackish7salt9m2k3"      # made-up wallet address

# ---- Act 4 (Mon 2 - Sat 7 Nov): ransomware in hurricane season
MON4, TUE4, WED4, THU4, FRI4, SAT4 = day(2026, 11, 2), day(2026, 11, 3), day(2026, 11, 4), day(2026, 11, 5), day(2026, 11, 6), day(2026, 11, 7)
STORM = "Hurricane Odette"
FAMILY = "TideLock"                          # BRACKISH TIDE's ransomware
NOTE = "TIDELOCK_README.txt"
EXT = ".tidelock"
LEAKSITE = "tidelock-blog.example"          # the group's leak site (a made-up name, as everything here)
CONTRACTOR = "ctr_bayline"                  # an IT contractor account added for the storm, no MFA
CONTRACTOR_IP = "203.0.113.205"
ADMIN = "adm_mtran"                         # Mike Tran's admin account


def cst(day_epoch, hhmm, sec=0):
    """UTC epoch for a Houston clock time after 1 November (CST = UTC-6)."""
    h, m = map(int, hhmm.split(":"))
    return day_epoch + (h + 6) * 3600 + m * 60 + sec


def entry(F):
    """How the ransomware crew gets in, from everything the player did before. Returns (kind, host_or_account, text)."""
    from .beats.b8 import residuals
    R = residuals(F)
    if R["beaconing"]:
        h = R["beaconing"][0]
        return "residual", h, f"{h} - left with BRACKISH TIDE's loader after the October eviction"
    if R["webshell"]:
        return "webshell", "SG-HOU-01", "the VPN appliance SG-HOU-01 - its web shell from October was never rebuilt away"
    if R["rogue"]:
        return "rogue", ROGUE, f"{ROGUE} - the attacker's own account from October, never disabled"
    if R["ghollis"]:
        return "ghollis", "ghollis", "Greg Hollis's account - still with the attacker's Authenticator from October"
    return "contractor", CONTRACTOR, f"{CONTRACTOR} - a storm-cover IT contractor account, created without MFA, phished on Sunday"
