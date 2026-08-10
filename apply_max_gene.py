#!/usr/bin/env python3
"""Install BadgeMu BIO bridge and force max-evolved light phenotype.

Does NOT flash firmware, enter developer mode, or touch k0.
Uses the same protocol as gamechangersai.org/dc34badge workbench.
"""
from __future__ import annotations

import argparse
import base64
import struct
import sys
import time
import zlib
from pathlib import Path

import serial
from serial.tools import list_ports

BIO_MAX = 0xF00
CHUNK = 64
LIGHT_BRIDGE_CLOCK = 1_000_000
FRAME_MAGIC = 0xDC34B10C
JACK_EYES_ON = 0x20000000
JACK_EYES_OFF = 0x10000000

# Final-evolved phenotype (9 bytes / Haploid):
# period, rate, dir, sat, hue_ratedir, hue_base, hue_bound, lin(chaser), nonlin
# From lightgenes/main.c:
#   tau = map(cd_rate, 0..255 → 60..700ms)  higher rate = faster
#   period multiplies spatial cos waves (no clamp in render path)
#   lin < 88 → rare shooting-star + alternating eyes
#   nonlin > 127 → square-dim brightness (avoid)
MAX_GENE = bytes(
    [
        6,  # cd_period
        200,  # cd_rate
        255,  # cd_dir
        255,  # sat
        0xFF,  # hue_ratedir
        0,  # hue_base
        255,  # hue_bound
        40,  # lin <88 eyes mode
        32,  # nonlin bright
    ]
)

# Crazier than MAX: denser waves, max speed, eyes locked, zero dim
CRAZY_GENE = bytes(
    [
        15,  # cd_period — denser spatial waves (engine multiplies freely)
        255,  # cd_rate — max chase speed (tau→60ms)
        255,  # cd_dir
        255,  # sat
        0xFF,  # hue_ratedir — rate nibble 0xF + reverse
        0,  # hue_base
        255,  # hue_bound full spectrum
        0,  # lin — hard into rare eyes / shooting-star path
        0,  # nonlin — no square-dim, full value
    ]
)

BADGEMU = Path(__file__).with_name("badgemu.bin")


def find_port(explicit: str | None) -> str:
    if explicit:
        return explicit
    for p in list_ports.comports():
        # DC34 badge: OpenMoko VID 1D50 / PID 6198
        if (p.vid, p.pid) == (0x1D50, 0x6198):
            return p.device
        if "1D50" in (p.hwid or "").upper() and "6198" in (p.hwid or "").upper():
            return p.device
    raise SystemExit(
        "DC34 badge not found on USB. Press any button on the badge to wake it, "
        "then re-run this script."
    )


class Badge:
    def __init__(self, port: str, baud: int = 1_000_000):
        self.ser = serial.Serial(port, baud, timeout=0.3)
        time.sleep(0.25)
        self.ser.reset_input_buffer()

    def close(self) -> None:
        self.ser.close()

    def _read_until_idle(self, idle_rounds: int = 12, gap: float = 0.05) -> str:
        chunks: list[bytes] = []
        idle = 0
        while idle < idle_rounds:
            n = self.ser.in_waiting
            if n:
                chunks.append(self.ser.read(n))
                idle = 0
            else:
                time.sleep(gap)
                idle += 1
        return b"".join(chunks).decode("utf-8", errors="replace")

    def exchange(
        self,
        cmd: str,
        *,
        accepted: list[str] | None = None,
        wait: float = 0.35,
        retries: int = 2,
    ) -> str:
        last = ""
        for attempt in range(retries + 1):
            self.ser.write((cmd + "\r\n").encode())
            time.sleep(wait)
            last = self._read_until_idle()
            print(f">>> {cmd}")
            for line in last.splitlines():
                print(f"    {line}")
            if accepted is None:
                return last
            if any(tok in last for tok in accepted):
                return last
            time.sleep(0.2)
        raise RuntimeError(f"Command failed after retries: {cmd!r}\nLast reply:\n{last}")

    def upload_bio(self, data: bytes, hz: int) -> None:
        if not data or len(data) > BIO_MAX:
            raise ValueError(f"BIO must be 1..{BIO_MAX} bytes")
        self.exchange("bio ready", accepted=["OK"])
        # pin 0 → empty set (no SAO claim; light bridge bitbangs LED pin internally)
        self.exchange("bio pin 0", accepted=["OK"])
        self.exchange(f"bio clk {hz}", accepted=["OK"])

        padded = data + b"\x00" * ((CHUNK - len(data) % CHUNK) % CHUNK)
        n_chunks = len(padded) // CHUNK
        for index in range(n_chunks):
            payload = padded[index * CHUNK : (index + 1) * CHUNK]
            wire = struct.pack(">H", index) + payload
            crc = zlib.crc32(wire) & 0xFFFFFFFF
            wire += struct.pack(">I", crc)
            b64 = base64.b64encode(wire).decode("ascii")
            self.exchange(f"bio {b64}", accepted=["OK", "SUCCESS"], wait=0.25, retries=3)
            if index % 4 == 0 or index == n_chunks - 1:
                print(f"  chunk {index + 1}/{n_chunks}")

        # pad remaining BIO RAM and commit
        total_slots = BIO_MAX // CHUNK
        if n_chunks < total_slots:
            self.exchange("bio pad", accepted=["SUCCESS"], wait=0.6, retries=0)
        self.exchange("bio reload", accepted=["BIO load successful"], wait=0.8, retries=1)

    def bio_tx(self, word: int, repeat: int = 1) -> None:
        # Badge FIFO + keyboard path needs longer waits or COM floods overflow
        self.exchange(f"bio tx 0x{word:08x} {repeat}", accepted=["OK"], wait=0.45, retries=6)

    def send_gene(self, gene: bytes, eyes: bool = True) -> None:
        if len(gene) != 9:
            raise ValueError("gene must be 9 bytes")
        self.bio_tx(FRAME_MAGIC)
        time.sleep(0.1)
        for i, val in enumerate(gene):
            word = 0x40000000 | ((i & 0xFF) << 8) | (val & 0xFF)
            self.bio_tx(word)
            time.sleep(0.08)
        self.bio_tx(JACK_EYES_ON if eyes else JACK_EYES_OFF)


def main() -> int:
    ap = argparse.ArgumentParser(description="Apply max light phenotype via BadgeMu")
    ap.add_argument("--port", help="COM port (auto-detect DC34 if omitted)")
    ap.add_argument("--restore", action="store_true", help="Clear BIO and restore stock gene")
    ap.add_argument(
        "--gene",
        help="9 hex bytes (e.g. 06c8ffff0000ff2820). Default = final-evolved form",
    )
    ap.add_argument(
        "--crazy",
        action="store_true",
        help="Denser waves, max rate, eyes mode, full brightness",
    )
    ap.add_argument("--no-eyes", action="store_true", help="Disable jack eyes overlay")
    args = ap.parse_args()

    port = find_port(args.port)
    print(f"Using port {port}")
    badge = Badge(port)
    try:
        badge.exchange("bio ready", accepted=["OK"])
        if args.restore:
            badge.exchange("bio clear", accepted=["CLEAR"], wait=0.8)
            print("BIO cleared — stock vault gene should resume.")
            return 0

        if not BADGEMU.is_file():
            raise SystemExit(f"Missing {BADGEMU}")
        binary = BADGEMU.read_bytes()
        print(f"Installing BadgeMu ({len(binary)} bytes)…")
        badge.exchange("bio clear", accepted=["CLEAR"], wait=0.8)
        badge.upload_bio(binary, LIGHT_BRIDGE_CLOCK)
        time.sleep(0.2)

        if args.gene:
            toks = args.gene.replace(",", " ").replace(":", " ").split()
            if len(toks) == 1 and len(toks[0]) == 18:
                gene = bytes.fromhex(toks[0])
            else:
                gene = bytes(int(t, 16) for t in toks)
        elif args.crazy:
            gene = CRAZY_GENE
        else:
            gene = MAX_GENE

        print(f"Sending phenotype: {gene.hex(' ')}")
        badge.send_gene(gene, eyes=not args.no_eyes)
        print("Done. Lights should be in final-evolved form.")
        print("Genome in PDDB is unchanged; QR breeds still use stock gene.")
        print("Restore later with: python apply_max_gene.py --restore")
        return 0
    finally:
        badge.close()


if __name__ == "__main__":
    sys.exit(main())
