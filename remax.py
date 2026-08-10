#!/usr/bin/env python3
"""Re-apply crazy max lights — thin alias for apply_max_gene.py --crazy.

Accepts the same flags as apply_max_gene (e.g. --port COM8).
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "apply_max_gene.py"


def main() -> int:
    if not SCRIPT.is_file():
        print(f"missing {SCRIPT}", file=sys.stderr)
        return 1
    # Forward all args; always force --crazy (idempotent if user also passes it)
    args = [sys.executable, "-u", str(SCRIPT), "--crazy"]
    # Drop a lone --crazy from user args to avoid argparse "unrecognized" if doubled later
    extra = [a for a in sys.argv[1:] if a != "--crazy"]
    return subprocess.call(args + extra, cwd=str(HERE))


if __name__ == "__main__":
    raise SystemExit(main())
