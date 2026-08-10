#!/usr/bin/env python3
"""Watch for DC34 badge USB attach and re-apply crazy max gene.

BadgeMu phenotype lives in BIO RAM — power cycle / unplug loses it.
This helper re-runs apply_max_gene.py --crazy on every attach.

Always waits for the apply child to finish and kills it on Ctrl+C so the
COM port is never left locked.
"""
from __future__ import annotations

import argparse
import signal
import subprocess
import sys
import time
from pathlib import Path

from serial.tools import list_ports

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "apply_max_gene.py"
VID, PID = 0x1D50, 0x6198

_child: subprocess.Popen | None = None


def find_badge_port() -> str | None:
    for p in list_ports.comports():
        if (p.vid, p.pid) == (VID, PID):
            return p.device
        hwid = (p.hwid or "").upper()
        if "1D50" in hwid and "6198" in hwid:
            return p.device
    return None


def kill_child() -> None:
    global _child
    if _child is None:
        return
    if _child.poll() is None:
        try:
            _child.terminate()
            try:
                _child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                _child.kill()
                _child.wait(timeout=2)
        except OSError:
            pass
    _child = None


def apply_crazy(port: str | None) -> int:
    """Run apply_max_gene --crazy; wait until done; never orphan the child."""
    global _child
    if not SCRIPT.is_file():
        print(f"missing {SCRIPT}", file=sys.stderr)
        return 1
    cmd = [sys.executable, "-u", str(SCRIPT), "--crazy"]
    if port:
        cmd.extend(["--port", port])
    print("running:", " ".join(cmd))
    _child = subprocess.Popen(cmd, cwd=str(HERE))
    try:
        return _child.wait()
    finally:
        kill_child()


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Re-apply crazy max gene whenever a DC34 badge attaches"
    )
    ap.add_argument("--port", help="Force this COM port (default: auto-detect)")
    ap.add_argument(
        "--once",
        action="store_true",
        help="Apply once if badge present (or wait for one attach), then exit",
    )
    ap.add_argument(
        "--settle",
        type=float,
        default=2.0,
        help="Seconds to wait after attach before applying (default 2.0)",
    )
    ap.add_argument(
        "--poll",
        type=float,
        default=1.0,
        help="Seconds between USB polls (default 1.0)",
    )
    args = ap.parse_args()

    def _sig(_signum: int, _frame: object) -> None:
        print("\nstopping…")
        kill_child()
        raise SystemExit(130)

    signal.signal(signal.SIGINT, _sig)
    if hasattr(signal, "SIGTERM"):
        signal.signal(signal.SIGTERM, _sig)

    print("watching for DC34 badge (1D50:6198)")
    print("will run apply_max_gene.py --crazy on each attach  |  Ctrl+C to stop")

    was_present = False
    while True:
        port = args.port or find_badge_port()
        now = port is not None
        if now and not was_present:
            print(f"badge attached on {port} — settling {args.settle:.1f}s…")
            time.sleep(args.settle)
            # re-check still there
            port = args.port or find_badge_port()
            if not port:
                print("badge vanished during settle; waiting again")
                was_present = False
                continue
            rc = apply_crazy(port)
            print(f"apply exit {rc}")
            if args.once:
                return rc
            # debounce: don't re-fire until unplug
            was_present = True
            time.sleep(0.5)
            continue
        was_present = now
        if args.once and not now:
            # wait until first attach
            time.sleep(args.poll)
            continue
        if args.once and now:
            # already applied above
            return 0
        time.sleep(args.poll)


if __name__ == "__main__":
    raise SystemExit(main())
