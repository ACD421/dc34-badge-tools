#!/usr/bin/env python3
"""Forge DC34 sealed gamete QRs using published k0 (nastea1/dc34-gamete).

Phase 1 (from YOUR badge camera QR): base45(HEADER[16] || nonce[12])
Phase 2 (we make):                   base45(AES-GCM-SIV(k0, nonce, plaintext[16]))

plaintext = Haploid[9] || zeros[6] || badge_type[1]
badge_type: 0=None (avoids inbreeding mutates) recommended

Usage:
  # decode a phase-1 QR string or photo later; for now pass nonce hex from workbench:
  python forge_gamete.py --nonce <24 hex chars> --out sealed.png
  python forge_gamete.py --phase1-b45 "...." --out sealed.png
  python forge_gamete.py --max --nonce ...   # our crazy max haploid
"""
from __future__ import annotations

import argparse
import hashlib
from pathlib import Path

import base45
import qrcode
from cryptography.hazmat.primitives.ciphers.aead import AESGCMSIV

ROOT = Path(__file__).resolve().parent
K0_PATH = ROOT / "keys" / "k0.txt"
HEADER = bytes.fromhex("49db7671f34435ed5fddffdfcbb7508a")
EXPECTED_HASH_PREFIX = "dca9ea49"

# Crazy max that matched apply_max_gene.py --crazy
MAX_HAPLOID = bytes([0x0F, 0xFF, 0xFF, 0xFF, 0xFF, 0x00, 0xFF, 0x00, 0x00])


def load_k0() -> bytes:
    """Load AES-256 key from keys/k0.txt (hex line; # comments allowed)."""
    hex_parts: list[str] = []
    for line in K0_PATH.read_text(encoding="utf-8").splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        hex_parts.append("".join(line.split()))
    if not hex_parts:
        raise SystemExit(f"no hex key found in {K0_PATH}")
    try:
        k0 = bytes.fromhex("".join(hex_parts))
    except ValueError as e:
        raise SystemExit(f"invalid hex in {K0_PATH}: {e}") from e
    if len(k0) != 32:
        raise SystemExit(f"k0 must be 32 bytes, got {len(k0)}")
    h = hashlib.sha256(k0).hexdigest()
    if not h.startswith(EXPECTED_HASH_PREFIX):
        raise SystemExit(f"k0 hash {h[:8]} != expected prefix {EXPECTED_HASH_PREFIX}")
    return k0


def seal(k0: bytes, nonce: bytes, haploid: bytes, badge_type: int = 0) -> bytes:
    if len(nonce) != 12:
        raise ValueError(f"nonce must be 12 bytes, got {len(nonce)}")
    if len(haploid) != 9:
        raise ValueError("haploid must be 9 bytes")
    plaintext = haploid + bytes(6) + bytes([badge_type & 0xFF])
    assert len(plaintext) == 16
    return AESGCMSIV(k0).encrypt(nonce, plaintext, None)


def parse_phase1_b45(s: str) -> bytes:
    raw = base45.b45decode(s.strip())
    if len(raw) < 16 + 12:
        raise ValueError(f"phase1 too short: {len(raw)}")
    if raw[:16] != HEADER:
        raise ValueError(f"bad header: {raw[:16].hex()}")
    return raw[16:28]


def make_qr(data: str, path: Path) -> None:
    qr = qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M, box_size=8, border=4)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    img.save(path)


def main() -> int:
    ap = argparse.ArgumentParser(description="Forge DC34 sealed gamete QR")
    ap.add_argument("--nonce", help="12-byte nonce as 24 hex chars (from phase1)")
    ap.add_argument("--phase1-b45", help="full base45 string from badge key QR")
    ap.add_argument("--haploid", help="9 bytes hex (18 chars). default=max crazy")
    ap.add_argument("--type", type=int, default=0, help="badge_type byte (0=None avoids inbreeding)")
    ap.add_argument("--out", default=str(ROOT / "sealed_max_gamete.png"))
    ap.add_argument(
        "--max",
        action="store_true",
        help="use crazy max haploid (default when --haploid omitted)",
    )
    args = ap.parse_args()

    k0 = load_k0()
    if args.phase1_b45:
        nonce = parse_phase1_b45(args.phase1_b45)
    elif args.nonce:
        nonce = bytes.fromhex(args.nonce.replace(" ", ""))
    else:
        raise SystemExit("need --nonce or --phase1-b45 (scan YOUR badge key QR first)")

    if args.haploid:
        hap = bytes.fromhex(args.haploid.replace(" ", ""))
    else:
        # Default (and --max) = crazy max, same as apply_max_gene.py --crazy
        hap = MAX_HAPLOID

    ct = seal(k0, nonce, hap, args.type)
    b45 = base45.b45encode(ct).decode() if isinstance(base45.b45encode(ct), bytes) else base45.b45encode(ct)
    # base45 lib returns str in some versions
    if isinstance(b45, bytes):
        b45 = b45.decode()

    out = Path(args.out)
    make_qr(b45, out)
    print("k0 hash ok", hashlib.sha256(k0).hexdigest()[:8])
    print("nonce", nonce.hex())
    print("haploid", hap.hex(" "))
    print("type", args.type)
    print("ciphertext", ct.hex())
    print("base45", b45)
    print("QR ->", out)
    print()
    print("On badge: left/right for YOUR key QR -> photograph it / decode -> this tool")
    print("Then GeneScan (camera) and show sealed QR to badge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
