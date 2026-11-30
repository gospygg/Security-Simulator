"""Which Python Academy lessons teach the idea behind each Script Lab task.

Only lesson ids live here: the link opens the lesson in Python Academy. Nothing about either section's
progress is shared - the Academy decides for itself whether the lesson is open or shown as a preview.
The first lesson in each list is the main one.
"""

LINKS = {
    # chapter 1 - read a log, print what matters, count it
    "head_n": ["8.2", "4.4"],             # line by line; stop with break
    "tail_n": ["5.4", "8.1"],             # the last N with a slice; readlines()
    "filter_level": ["4.5", "2.6"],       # loop over log lines; "x in line"
    "count_level": ["4.3", "4.5"],        # counting in a loop
    "column": ["2.4", "4.5"],             # split() a line into fields
    "keyword_ci": ["2.3", "2.6"],         # .lower() then in
    # chapter 2 - the brute-force morning
    "count_failed_ssh": ["4.3", "2.6"],
    "unique_ips": ["6.5", "11.3"],        # a set of seen values; a regex group pulls the IP
    "top_offender": ["6.2", "10.5", "11.3"],
    "brute_threshold": ["6.3", "4.3", "11.3"],
    "failed_by_user": ["6.3", "11.3"],
    # chapter 3 - tallies and tables
    "tally_level": ["6.2", "6.3"],
    "port_names": ["6.1", "1.5"],         # a lookup dict; int() the port
    "http_status": ["10.5", "6.3"],       # Counter, then sorted keys
    "error_classes": ["3.3", "2.3"],      # elif; startswith()
    # chapter 4 - phish day
    "emails": ["11.2"],
    "defang": ["2.3", "11.4"],            # replace(); re.sub() for the general case
    "b64_decode": ["10.5"],
    "sha256_file": ["10.2", "8.1"],
    "scanner_hunt": ["2.6", "6.5", "2.4"],
    # chapter 5 - data on the move
    "csv_totals": ["12.1", "6.2"],
    "csv_big": ["12.1", "3.1"],
    "json_sev": ["12.3", "12.4", "5.6"],
    "hourly": ["10.5", "2.2"],            # Counter; slice the hour out of the time
    "multi_files": ["8.4"],
    # chapter 6 - web under attack
    "sqli_hunt": ["2.6", "2.3", "2.4"],
    "dns_long": ["2.4", "2.1"],           # split on "."; len()
    "fim": ["10.2", "8.4", "6.6"],        # hash files, walk folders, compare
    "ioc_sweep": ["6.2", "8.2"],
    "spray_detect": ["12.1", "6.4", "6.5"],
    # chapter 7 - hunting
    "enc_powershell": ["10.5", "11.3"],
    "new_admin": ["12.4", "3.4"],         # JSON Lines; and
    "user_tool": ["14.2", "2.5"],         # sys.argv; f-strings
    "burst_window": ["6.4", "4.4"],       # times grouped per IP; a sliding window with while
    "impossible_travel": ["12.1", "6.1", "5.5"],
    # chapter 8 - senior automation
    "proc_tree": ["6.1", "4.4"],          # pid -> parent dict; walk up with while
    "baseline": ["6.1", "12.1"],
    "normalize": ["11.3", "11.1"],
    "sig_scan": ["8.4", "8.1"],
    "report": ["11.3", "6.2", "2.5"],
    "beacon": ["6.4", "5.5", "5.3"],      # group times; gaps with zip(); min/max
}


def lessons(tid):
    """[{id, title, unit}] for a task, or [] - read from the Academy's course (static content only)."""
    try:
        from modes.academy import LESSON_BY
    except Exception:
        return []
    out = []
    for lid in LINKS.get(tid, []):
        les = LESSON_BY.get(lid)
        if les:
            out.append({"id": lid, "title": les.title, "unit": int(lid.split(".")[0])})
    return out


def check():
    """Selftest: every task has a link and every link is a real lesson."""
    from modes.academy import LESSON_BY
    from . import tasks_core as T
    probs = [f"task {t} has no Python Academy lesson" for t in T.TASKS if not LINKS.get(t)]
    probs += [f"task {t} links to unknown lesson {l}" for t, ls in LINKS.items() for l in ls if l not in LESSON_BY]
    probs += [f"link for unknown task {t}" for t in LINKS if t not in T.TASKS]
    return probs
