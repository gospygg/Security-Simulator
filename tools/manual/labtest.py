"""End-to-end test of the Exam Prep labs: plays each lab like a person would - runs the tools, reads the answers off what the tools show,
answers, submits - and expects 100%. Proves every question can be answered from the lab itself.

Run with the game server running:  python3 tools/manual/labtest.py [rounds]
"""
import re
import sys

from playwright.sync_api import sync_playwright

sys.path.insert(0, "tools/manual")
from recipes import api  # noqa: E402

BASE = "http://127.0.0.1:8766/"


def open_lab(pg, pid):
    try:
        api(pg, "examprep", "pbq_leave")
    except Exception:                                   # noqa: BLE001
        pass
    api(pg, "examprep", "pbq_start", {"id": pid})
    pg.click("#brand")
    pg.wait_for_timeout(400)
    pg.click("#modetabs .mtab[data-m=examprep]")
    pg.wait_for_selector("#labpane .lab-con, #labpane .lab-ap", timeout=10000)


def run(pg, cmd):
    pg.fill("#con-cmd", cmd)
    pg.press("#con-cmd", "Enter")
    pg.wait_for_timeout(120)
    return pg.locator("#con-out pre.co").last.inner_text()


def pick(pg, fid, text):
    opts = pg.eval_on_selector(f'select[data-f="{fid}"]', "s => [...s.options].map(o => o.text)")
    match = [o for o in opts if text(o)] if callable(text) else [o for o in opts if o == text]
    assert len(match) == 1, (fid, opts, match)
    pg.select_option(f'select[data-f="{fid}"]', label=match[0])


def check(pg, fid, labels):
    boxes = pg.locator(f'input[type=checkbox][data-f="{fid}"]')
    for k in range(boxes.count()):
        b = boxes.nth(k)
        lab = b.locator("xpath=..").inner_text().strip()
        if (lab in labels) != b.is_checked():
            b.click()


def submit(pg):
    pg.click("#rn-submit")
    pg.wait_for_timeout(300)
    if pg.is_visible("#modal:not(.hidden) button.primary"):
        pg.click("#modal:not(.hidden) button.primary")
    pg.wait_for_selector(".run-top .score", timeout=10000)
    return pg.inner_text(".run-top .score")


def recon(pg):
    open_lab(pg, "recon_lab")
    dom = re.search(r"website at www\.(\S+?)\.\s", pg.inner_text(".scen")).group(1)
    w = run(pg, f"whois {dom}")
    ns = [x.lower() for x in re.findall(r"Name Server: (\S+)", w)]
    pick(pg, "q1", f"{ns[0]} and {ns[1]}")
    a = run(pg, f"nslookup www.{dom}")
    web = re.findall(r"Address: (\S+)", a)[-1]
    pg.fill('input[data-f="q2"]', web)
    net = web.rsplit(".", 1)[0]
    out = run(pg, f"nmap --top-ports 50 {net}.0/24")
    assert pg.input_value('input[data-f="rec_nmap"]') == f"nmap --top-ports 50 {net}.0/24", "the scan wasn't recorded"
    open_ports = set(re.findall(r"^(\d+)/tcp\s+open", out, re.M))
    check(pg, "q3", open_ports)
    risky = [p for p in ("21", "23", "445", "3389") if p in open_ports]
    assert len(risky) == 1, risky
    pick(pg, "q4", lambda o: o.startswith(f"TCP {risky[0]} "))
    pick(pg, "q5", lambda o: o.startswith("Rescan that host"))
    pick(pg, "q6", "Active, external, unauthenticated")
    # the tools also behave sensibly off the happy path
    assert "command not found" in run(pg, "foo")
    assert "NXDOMAIN" in run(pg, "nslookup nothere.example")
    assert "nameserver =" in run(pg, f"nslookup -type=ns {dom}")
    full = run(pg, f"nmap -p- {net}.0/24")
    assert "5432/tcp" in full and "5432/tcp" not in out, "the out-of-top-50 ports should only show in a wider scan"
    run(pg, f"nmap --top-ports 50 {net}.0/24")                     # record the right scan again (the last nmap command counts)
    return submit(pg)


def autopsy(pg):
    open_lab(pg, "autopsy_lab")
    ins = pg.inner_text(".instr")
    case = re.search(r"name (\S+) \(no spaces\)", ins).group(1)
    num = re.search(r"case number (\d+)", ins).group(1)
    img = re.search(r"data source (\S+\.vhd)", ins).group(1)
    need = re.search(r"only these ingest modules: (.+?)\. Then", ins).group(1).split(", ")
    L = "#labpane"
    pg.click(f"{L} .ap-welcome button.primary")
    pg.fill(f'{L} input[data-w="name"]', case)
    pg.fill(f'{L} input[data-w="dir"]', "D:\\Cases")
    pg.click(f'{L} [data-a="next"]')
    pg.fill(f'{L} input[data-w="num"]', num)
    pg.fill(f'{L} input[data-w="examiner"]', "Test Examiner")
    pg.click(f'{L} [data-a="next"]')                                 # Finish -> Add Data Source opens
    pg.click(f'{L} [data-a="next"]')                                 # disk image
    pg.click(f'{L} [data-a="browse"]')
    pg.click(f'{L} .ap-bf >> text=wh2-ws04.vhd')
    pg.click(f'{L} [data-a="next"]')
    pg.click(f'{L} [data-a="deselall"]')
    for m in need:
        pg.check(f'{L} input[data-m="{m}"]')
    pg.click(f'{L} [data-a="next"]')
    pg.wait_for_selector(f'{L} [data-a="next"]:not([disabled])', timeout=5000)
    pg.click(f'{L} [data-a="next"]')
    assert pg.input_value('input[data-f="rec_case"]') == case
    assert pg.input_value('input[data-f="rec_img"]') == img

    def node(label):
        pg.click(f'{L} .tn:has-text("{label}") >> nth=0')
        pg.wait_for_timeout(80)

    def table():
        return [[td.inner_text() for td in tr.locator("td").all()] for tr in pg.locator(f"{L} .ap-t tr[data-r]").all()]
    node("Users")
    users = {r[0].replace("📁 ", "") for r in table()} - {"Default", "Public"}
    check(pg, "q1", users)
    pg.click(f'{L} .tn:has-text("File Types") .tw')
    pg.click(f'{L} .tn:has-text("By Extension") .tw')
    node("Images")
    pick(pg, "q2", str(len(table())))
    node("File Size")
    node("1GB+")
    big = [r[0] for r in table() if r[1].endswith("GB") and float(r[1].split()[0]) >= 2.0]
    assert len(big) == 1, big
    pick(pg, "q3", big[0])
    node("Extracted Content")
    node("Web Search")
    terms = [r[0] for r in table()]
    pick(pg, "q4", lambda o: o in terms and any(k in o for k in ("delete", "sell", "hidden", "without an account")))
    node("EXIF Metadata")
    dock = re.search(r"photo (IMG_\d+\.jpg)", pg.inner_text(f'.frow:has(select[data-f="q5"]) .fl')).group(1)
    row = [r for r in table() if r[0] == dock][0]
    pick(pg, "q5", f"{row[1]} {row[2]}")
    node("Keyword Hits")
    node("Email Addresses")
    mails = [r[0] for r in table() if not r[0].endswith("@kestrel.example")]
    pick(pg, "q6", mails[0])
    # the content viewer shows the evidence
    node("Documents")
    pg.click(f'{L} .ap-t tr[data-r]:has-text("notes.txt")')
    pg.click(f'{L} [data-tab="Text"]')
    assert mails[0] in pg.inner_text(f"{L} .ap-vbody")
    return submit(pg)


def main():
    rounds = int(sys.argv[1]) if len(sys.argv) > 1 else 3
    bad = 0
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1600, "height": 940})
        errs = []
        pg.on("pageerror", lambda e: errs.append(str(e)))
        pg.goto(BASE)
        pg.wait_for_selector("#modetabs .mtab")
        for k in range(rounds):
            for name, fn in (("recon", recon), ("autopsy", autopsy)):
                score = fn(pg)
                ok = "(100%)" in score
                bad += not ok
                print(f"  round {k + 1} {name}: {score}" + ("" if ok else "   <-- FAIL"))
        try:
            api(pg, "examprep", "pbq_leave")
        except Exception:                               # noqa: BLE001
            pass
        if errs:
            print("  page errors:", errs[:3])
            bad += 1
        b.close()
    print("LAB TEST", "PASSED" if not bad else f"FAILED ({bad})")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
