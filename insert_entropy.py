#!/usr/bin/env python3
"""Insert high-entropy light genes via BadgeMu (visual only, k0 safe)."""
from __future__ import annotations

import base64
import os
import struct
import sys
import time
import zlib
from pathlib import Path

import serial
from serial.tools import list_ports

BIN = Path(__file__).with_name("badgemu.bin")
CLK = 1_000_000
CHUNK = 64
BIO_MAX = 0xF00
FRAME = 0xDC34B10C
EYES = 0x20000000


def find_port() -> str:
    for p in list_ports.comports():
        if (p.vid, p.pid) == (0x1D50, 0x6198):
            return p.device
    raise SystemExit("badge not found")


def entropy_gene() -> bytes:
    """High-entropy phenotype biased toward max visual chaos + rare eyes."""
    r = os.urandom(16)
    # period 4-6, rate high, dir high, sat max, hue spin high,
    # full wheel, low chaser (eyes), mild nonlin
    period = 4 + (r[0] % 3)
    rate = 180 + (r[1] % 76)  # 180-255
    direction = 128 + (r[2] % 128)  # prefer non-zero dir
    sat = 255
    hue_rd = 0xC0 | (r[3] & 0x3F)  # high rate nibble + dir bits
    hue_base = 0
    hue_bound = 255
    chaser = 8 + (r[4] % 70)  # 8-77 → under 88 for shooting-star path
    nonlin = r[5] % 100  # keep mostly bright
    return bytes(
        [period, rate, direction, sat, hue_rd, hue_base, hue_bound, chaser, nonlin]
    )


def main() -> int:
    gene = entropy_gene()
    port = find_port()
    print("port", port)
    print("ENTROPY GENE:", gene.hex(" "))
    print(
        "  period=%d rate=%d dir=%d sat=%d hue_rd=0x%02x base=%d bound=%d chaser=%d nonlin=%d"
        % (
            gene[0],
            gene[1],
            gene[2],
            gene[3],
            gene[4],
            gene[5],
            gene[6],
            gene[7],
            gene[8],
        )
    )

    data = BIN.read_bytes()
    ser = serial.Serial(port, 1_000_000, timeout=0.3)
    try:
        ser.dtr = True
        ser.rts = True
        time.sleep(0.4)
        ser.reset_input_buffer()

        def drain(rounds: int = 16) -> str:
            out = b""
            idle = 0
            while idle < rounds:
                n = ser.in_waiting
                if n:
                    out += ser.read(n)
                    idle = 0
                else:
                    time.sleep(0.05)
                    idle += 1
            return out.decode("utf-8", errors="replace")

        def xch(cmd: str, accept: list[str], wait: float = 0.5, retries: int = 6) -> str:
            last = ""
            for attempt in range(retries + 1):
                ser.write((cmd + "\r\n").encode())
                time.sleep(wait + attempt * 0.1)
                last = drain()
                hit = any(a in last for a in accept)
                # also accept timeout+OK patterns from bio tx FIFO congestion
                if "timeout" in last and "OK" in last:
                    hit = True
                print(("OK " if hit else "?? ") + cmd[:70])
                if hit:
                    return last
                time.sleep(0.25)
            raise RuntimeError("fail %r :: %s" % (cmd, last[-400:]))

        xch("echo ent", ["ent"])
        xch("bio ready", ["OK"])
        print("install BadgeMu", len(data), "B")
        xch("bio clear", ["CLEAR"], wait=1.0)
        xch("bio ready", ["OK"])
        xch("bio pin 0", ["OK"])
        xch("bio clk %d" % CLK, ["OK"])

        padn = (CHUNK - len(data) % CHUNK) % CHUNK
        padded = data + bytes(padn)
        n = len(padded) // CHUNK
        for i in range(n):
            wire = struct.pack(">H", i) + padded[i * CHUNK : (i + 1) * CHUNK]
            wire += struct.pack(">I", zlib.crc32(wire) & 0xFFFFFFFF)
            xch("bio " + base64.b64encode(wire).decode(), ["OK", "SUCCESS"], wait=0.3)
            print("  chunk", i + 1, "/", n)
        if n < BIO_MAX // CHUNK:
            xch("bio pad", ["SUCCESS"], wait=0.9)
        xch("bio reload", ["BIO load successful"], wait=1.2)
        time.sleep(0.4)

        print("push entropy genes...")
        xch("bio tx 0x%08x 1" % FRAME, ["OK"], wait=0.8)

        def tx(word: int) -> None:
            xch("bio tx 0x%08x 1" % word, ["OK"], wait=0.75)

        for i, v in enumerate(gene):
            tx(0x40000000 | ((i & 0xFF) << 8) | (v & 0xFF))
            time.sleep(0.12)
        tx(EYES)
        print("ENTROPY INSERTED. BIO ACTIVE expected. k0 safe.")
        print("Restore stock: bio clear / python -c \"...\" or apply_cloud with restore")
        return 0
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
