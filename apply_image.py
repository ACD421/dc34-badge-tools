#!/usr/bin/env python3
"""Upload a 128x128 (or any) image to the DC34 badge OLED via USB serial.

Uses the same chunk protocol as https://github.com/bunnie/dc34-image
(image base64 chunks @ 1Mbaud). Auto-detects first 1D50:6198 port.

Examples:
  python apply_image.py screens/badge_screen_moon.png
  python apply_image.py myphoto.jpg --force
  python apply_image.py --clear
  python apply_image.py --port COM8 screens/badge_screen_doom.png
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Prefer vendored/local clone if present, else installed package
_HERE = Path(__file__).resolve().parent
_sys_paths = [
    _HERE / "dc34-image",
    _HERE / "vendor" / "dc34-image",
]
for p in _sys_paths:
    if (p / "dc34_image").is_dir():
        sys.path.insert(0, str(p))
        break

try:
    from dc34_image.send_image import send_image, clear, resolve_port
except ImportError:
    sys.exit(
        "Need bunnie/dc34-image.\n"
        "  pip install git+https://github.com/bunnie/dc34-image.git\n"
        "or clone it next to this script as ./dc34-image/"
    )

from serial.tools import list_ports

VID, PID = 0x1D50, 0x6198


def find_badge(explicit: str | None) -> str:
    if explicit:
        return explicit
    for p in list_ports.comports():
        if (p.vid, p.pid) == (VID, PID):
            return p.device
    sys.exit("No DC34 badge found (USB 1D50:6198). Wake it and retry.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Upload image to DC34 badge screen")
    ap.add_argument("image", nargs="?", help="Image path (128x128 B&W ideal)")
    ap.add_argument("--port", help="COM / /dev/ttyACM* (auto-detect if omitted)")
    ap.add_argument("--force", action="store_true", help="Auto resize/dither any image to 128x128 B&W")
    ap.add_argument("--clear", action="store_true", help="Clear custom image from badge")
    ap.add_argument("--delay", type=float, default=0.28, help="Delay between chunks (default 0.28)")
    args = ap.parse_args()

    port = find_badge(args.port)
    print(f"port {port}")

    if args.clear:
        clear(port, args.delay)
        print("cleared")
        return 0

    if not args.image:
        ap.error("image path required (or --clear)")

    path = Path(args.image)
    if not path.is_file():
        sys.exit(f"missing {path}")

    # packaged screens are already 1-bit 128x128
    force = args.force
    if not force and path.suffix.lower() in {".jpg", ".jpeg", ".webp", ".bmp", ".gif"}:
        force = True
        print("non-PNG input: enabling --force convert")

    send_image(str(port), str(path), force=force, line_delay=args.delay)
    print("done — re-run apply_max_gene.py --crazy if lights dropped")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
