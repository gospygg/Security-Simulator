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
