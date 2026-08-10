#!/usr/bin/env python3
"""Dump PDDB diploid light genes from a DC34 badge, then restore BadgeMu max force.

`bio clear` is required to surface vault genes in the console log — that also
evicts BadgeMu. After parse we re-run apply_max_gene.py --crazy so lights come back.
"""
from __future__ import annotations

import argparse
import re
import subprocess
import sys
import time
from pathlib import Path

import serial
from serial.tools import list_ports

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

VID, PID = 0x1D50, 0x6198
ROOT = Path(__file__).resolve().parent


def find_port(explicit: str | None) -> str:
    if explicit:
        return explicit
    for p in list_ports.comports():
        if (p.vid, p.pid) == (VID, PID):
            return p.device
    sys.exit("No DC34 badge found (USB 1D50:6198).")


def xch(ser: serial.Serial, cmd: str, wait: float = 0.5) -> str:
    ser.write((cmd + "\r\n").encode())
    time.sleep(wait)
    out = b""
    idle = 0
    while idle < 16:
        if ser.in_waiting:
            out += ser.read(ser.in_waiting)
            idle = 0
        else:
            time.sleep(0.04)
            idle += 1
    t = out.decode("utf-8", "replace")
    print(">>>", cmd)
    for line in t.splitlines():
        print("   ", line)
    return t


def main() -> int:
    ap = argparse.ArgumentParser(description="Dump PDDB genes then restore max force")
    ap.add_argument("--port", help="COM port (auto if omitted)")
    ap.add_argument(
        "--no-restore",
        action="store_true",
        help="Do not re-apply max gene after dump (leaves stock phenotype)",
    )
    args = ap.parse_args()

    port = find_port(args.port)
    print("badge", port)
    ser = serial.Serial(port, 1_000_000, timeout=0.4)
    time.sleep(0.25)
    ser.reset_input_buffer()

    xch(ser, "bio ready", 0.4)
    # Gene structs often print after CLEAR; give the console time to flush.
    r = xch(ser, "bio clear", 1.5)
    # Extra drain for late INFO lines (leds/lightgenes)
    time.sleep(0.4)
    extra = b""
    idle = 0
    while idle < 20:
        if ser.in_waiting:
            extra += ser.read(ser.in_waiting)
            idle = 0
        else:
            time.sleep(0.05)
            idle += 1
    if extra:
        late = extra.decode("utf-8", "replace")
        for line in late.splitlines():
            print("   ", line)
        r = r + "\n" + late
    ser.close()

    pat = re.compile(
        r"Haploid\s*\{\s*"
        r"cd_period:\s*(\d+),\s*"
        r"cd_rate:\s*(\d+),\s*"
        r"cd_dir:\s*(\d+),\s*"
        r"sat:\s*(\d+),\s*"
        r"hue_ratedir:\s*(\d+),\s*"
        r"hue_base:\s*(\d+),\s*"
        r"hue_bound:\s*(\d+),\s*"
        r"chaser:\s*(\d+),\s*"
        r"nonlin:\s*(\d+)\s*\}"
    )
    haploids = pat.findall(r)
    fields = [
        "cd_period",
        "cd_rate",
        "cd_dir",
        "sat",
        "hue_ratedir",
        "hue_base",
        "hue_bound",
        "lin/chaser",
        "nonlin",
    ]
    print("\n======== GENES ON BADGE (from vault after bio clear) ========")
    labels = ["diploid[0] egg", "diploid[1] sperm", "expressed phenotype"]
    for i, h in enumerate(haploids):
        vals = [int(x) for x in h]
        label = labels[i] if i < len(labels) else f"haploid {i}"
        print(f"\n--- {label} ---")
        for name, v in zip(fields, vals):
            print(f"  {name:14s} = {v:3d}  (0x{v:02x})")
        print("  raw bytes:     " + " ".join(f"{v:02x}" for v in vals))
        lin, nonlin = vals[7], vals[8]
        print(f"  eyes mode:     {'YES (lin<88)' if lin < 88 else 'no (lin>=88)'}")
        print(
            f"  brightness:    {'dimmed (nonlin>127)' if nonlin > 127 else 'full (nonlin<=127)'}"
        )
        print(
            f"  hue rate nibble: {vals[4] & 0xF}, reverse: {((vals[4] >> 4) & 0xF) > 10}"
        )

    if not haploids:
        print("NO Haploid structs parsed — raw log above")

    if args.no_restore:
        print("\nBadgeMu cleared; --no-restore set, leaving stock phenotype.")
        return 0

    print("\nBadgeMu was cleared; restoring crazy gene via apply_max_gene.py --crazy…")
    script = ROOT / "apply_max_gene.py"
    if not script.is_file():
        sys.exit(f"missing {script} — re-apply manually: python apply_max_gene.py --crazy")
    rc = subprocess.call(
        [sys.executable, str(script), "--crazy", "--port", port],
        cwd=str(ROOT),
    )
    if rc != 0:
        sys.exit(f"restore failed (exit {rc})")
    print("restore done")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
