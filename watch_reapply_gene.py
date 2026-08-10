#!/usr/bin/env python3
"""Watch for DC34 badge and re-apply BadgeMu crazy gene after every attach/boot."""
from __future__ import annotations
import subprocess, sys, time
from pathlib import Path
import serial.tools.list_ports as lp

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "apply_max_gene.py"
VID, PID = 0x1D50, 0x6198

def present() -> bool:
    return any((p.vid, p.pid) == (VID, PID) for p in lp.comports())

def main() -> int:
    print("watching for DC34 badge; will run apply_max_gene.py --crazy on each attach")
    was = False
    while True:
        now = present()
        if now and not was:
            print("badge attached — applying gene...")
            time.sleep(1.5)  # let console come up
            r = subprocess.run([sys.executable, "-u", str(SCRIPT), "--crazy"], cwd=str(HERE))
            print("apply exit", r.returncode)
        was = now
        time.sleep(1.0)

if __name__ == "__main__":
    raise SystemExit(main())
