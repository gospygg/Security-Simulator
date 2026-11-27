"""Find out which programs open the command-prompt windows that flash up while the game runs (Windows only).

Run it, then use the game normally - ask the mentor, press 'Load it now', close the game. Every program that starts or stops is written
to save/process-watch.txt with the program that started it. Standard library only (ctypes); it only reads the process list.
Usage: python tools/watch_processes.py [seconds]   (default 60; press any key to stop early)
"""
import ctypes
import ctypes.wintypes as wt
import os
import sys
import time

TH32CS_SNAPPROCESS = 0x2


class PROCESSENTRY32W(ctypes.Structure):
    _fields_ = [("dwSize", wt.DWORD), ("cntUsage", wt.DWORD), ("th32ProcessID", wt.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wt.DWORD), ("cntThreads", wt.DWORD), ("th32ParentProcessID", wt.DWORD), ("pcPriClassBase", ctypes.c_long),
                ("dwFlags", wt.DWORD), ("szExeFile", ctypes.c_wchar * 260)]


k32 = ctypes.windll.kernel32 if os.name == "nt" else None


def snapshot():
    out = {}
    h = k32.CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0)
    e = PROCESSENTRY32W()
    e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
    ok = k32.Process32FirstW(h, ctypes.byref(e))
    while ok:
        out[e.th32ProcessID] = (e.szExeFile, e.th32ParentProcessID)
        ok = k32.Process32NextW(h, ctypes.byref(e))
    k32.CloseHandle(h)
    return out


def main():
    if os.name != "nt":
        print("This tool only works on Windows.")
        return
    secs = float(sys.argv[1]) if len(sys.argv) > 1 else 60
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    os.makedirs(os.path.join(here, "save"), exist_ok=True)
    path = os.path.join(here, "save", "process-watch.txt")
    names = {}
    prev = snapshot()
    for pid, (n, pp) in prev.items():
        names[pid] = n
    t0 = time.time()
    with open(path, "w", encoding="utf-8") as f:
        def log(s):
            line = f"{time.time() - t0:7.2f}s  {s}"
            print(line)
            f.write(line + "\n")
            f.flush()
        log(f"Watching for up to {secs:.0f} seconds - press any key in this window to stop early. Use the game now.")
        import msvcrt
        while time.time() - t0 < secs:
            if msvcrt.kbhit():
                msvcrt.getwch()
                break
            time.sleep(0.03)
            cur = snapshot()
            for pid, (n, pp) in cur.items():
                if pid not in prev:
                    names[pid] = n
                    log(f"START {n} (pid {pid})  started by {names.get(pp, '?')} (pid {pp})")
            for pid, (n, pp) in prev.items():
                if pid not in cur:
                    log(f"STOP  {n} (pid {pid})")
            prev = cur
        log("Done.")
    print(f"\nSaved to {path}. Tell Claude it's there.")


if __name__ == "__main__":
    main()
