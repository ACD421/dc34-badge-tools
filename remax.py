#!/usr/bin/env python3
"""Re-apply BadgeMu + max phenotype. Robust wake + no concurrent junk."""
import base64
import struct
import sys
import time
import zlib
from pathlib import Path

import serial

PORT = "COM6"
BIN = Path(__file__).with_name("badgemu.bin")
CLK = 1_000_000
FRAME = 0xDC34B10C
EYES_ON = 0x20000000
# final-evolved phenotype
GENE = bytes([6, 200, 255, 255, 0xFF, 0, 255, 40, 32])
CHUNK = 64
BIO_MAX = 0xF00


def main() -> int:
    data = BIN.read_bytes()
    ser = serial.Serial(PORT, 1_000_000, timeout=0.3)
    try:
        ser.dtr = False
        ser.rts = False
        time.sleep(0.2)
        ser.dtr = True
        ser.rts = True
        time.sleep(0.5)
        ser.reset_input_buffer()
        # purge any stuck line
        ser.write(b"\r\n\r\n")
        time.sleep(0.3)
        ser.reset_input_buffer()

        def drain(rounds: int = 14) -> str:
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

        def xch(cmd: str, accept: list[str] | None = None, wait: float = 0.4, retries: int = 5) -> str:
            last = ""
            for _ in range(retries + 1):
                ser.write((cmd + "\r\n").encode())
                time.sleep(wait)
                last = drain()
                print(">>>", cmd[:72])
                for line in last.splitlines():
                    if "NEITHER" in line or "overflow" in line:
                        continue
                    if line.strip():
                        print("   ", line)
                if accept is None or any(a in last for a in accept):
                    return last
                time.sleep(0.3)
            raise RuntimeError(f"fail {cmd!r}: {last[-500:]}")

        xch("echo remx", ["remx"])
        xch("bio ready", ["OK"])
        print(f"install BadgeMu {len(data)} B")
        xch("bio clear", ["CLEAR"], wait=1.0)
        xch("bio ready", ["OK"])
        xch("bio pin 0", ["OK"])
        xch(f"bio clk {CLK}", ["OK"])

        padn = (CHUNK - len(data) % CHUNK) % CHUNK
        padded = data + bytes(padn)
        n = len(padded) // CHUNK
        for i in range(n):
            wire = struct.pack(">H", i) + padded[i * CHUNK : (i + 1) * CHUNK]
            wire += struct.pack(">I", zlib.crc32(wire) & 0xFFFFFFFF)
            xch("bio " + base64.b64encode(wire).decode(), ["OK", "SUCCESS"], wait=0.22)
            print(f"  chunk {i + 1}/{n}")
        if n < BIO_MAX // CHUNK:
            xch("bio pad", ["SUCCESS"], wait=0.8, retries=2)
        xch("bio reload", ["BIO load successful"], wait=1.0)
        time.sleep(0.25)

        print("phenotype", GENE.hex(" "))

        def tx(word: int) -> None:
            xch(f"bio tx 0x{word:08x} 1", ["OK"], wait=0.16)

        tx(FRAME)
        for i, v in enumerate(GENE):
            tx(0x40000000 | ((i & 0xFF) << 8) | (v & 0xFF))
            time.sleep(0.015)
        tx(EYES_ON)
        print("MAXED — full rainbow, sat 255, rare chaser, jack eyes ON")
        print("k0 / PDDB gene untouched")
        return 0
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
