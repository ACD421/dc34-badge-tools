#!/usr/bin/env python3
"""Drive Cloud Village (etc.) SAO LEDs via DC34 BIO WS2812 on SAO pins.

The Cloud SOA has no host USB — only SAO power/GPIO on the DC34 badge.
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
DEFAULT_CLK = 6_666_667
BIN = Path(__file__).with_name("cloudsao.bin")


def find_port(explicit: str | None) -> str:
    if explicit:
        return explicit
    for p in list_ports.comports():
        if (p.vid, p.pid) == (0x1D50, 0x6198):
            return p.device
    raise SystemExit("DC34 badge not found (need VID 1D50:6198 on USB).")


class Badge:
    def __init__(self, port: str):
        self.ser = serial.Serial(port, 1_000_000, timeout=0.4)
        time.sleep(0.25)
        self.ser.reset_input_buffer()

    def close(self) -> None:
        self.ser.close()

    def xch(self, cmd: str, accept: list[str] | None = None, wait: float = 0.35, retries: int = 2) -> str:
        last = ""
        for _ in range(retries + 1):
            self.ser.write((cmd + "\r\n").encode())
            time.sleep(wait)
            out = b""
            idle = 0
            while idle < 10:
                if self.ser.in_waiting:
                    out += self.ser.read(self.ser.in_waiting)
                    idle = 0
                else:
                    time.sleep(0.05)
                    idle += 1
            last = out.decode("utf-8", errors="replace")
            print(">>>", cmd)
            for line in last.splitlines():
                print("   ", line)
            if accept is None or any(a in last for a in accept):
                return last
            time.sleep(0.15)
        raise RuntimeError(f"fail {cmd!r}\n{last}")

    def upload(self, data: bytes, pin: int, hz: int) -> None:
        self.xch("bio ready", ["OK"])
        self.xch("bio clear", ["CLEAR"], wait=0.8)
        self.xch("bio ready", ["OK"])
        self.xch(f"bio pin {pin}", ["OK"])
        self.xch(f"bio clk {hz}", ["OK"])
        padded = data + b"\x00" * ((CHUNK - len(data) % CHUNK) % CHUNK)
        n = len(padded) // CHUNK
        for i in range(n):
            payload = padded[i * CHUNK : (i + 1) * CHUNK]
            wire = struct.pack(">H", i) + payload
            crc = zlib.crc32(wire) & 0xFFFFFFFF
            wire += struct.pack(">I", crc)
            b64 = base64.b64encode(wire).decode()
            self.xch(f"bio {b64}", ["OK", "SUCCESS"], wait=0.2, retries=3)
        if n < BIO_MAX // CHUNK:
            self.xch("bio pad", ["SUCCESS"], wait=0.7, retries=0)
        self.xch("bio reload", ["BIO load successful"], wait=1.0)

    def set_pin(self, pin: int) -> None:
        self.xch(f"bio tx 0xC10000{pin:02x} 1", ["OK"])

    def set_leds(self, n: int) -> None:
        self.xch(f"bio tx 0xC20000{n:02x} 1", ["OK"])


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--pin", type=int, default=21, choices=[21, 22, 30, 31], help="SAO GPIO (21=GPIO1)")
    ap.add_argument("--leds", type=int, default=16)
    ap.add_argument("--clk", type=int, default=DEFAULT_CLK)
    ap.add_argument("--restore", action="store_true", help="bio clear → stock main-badge gene")
    ap.add_argument("--scan-pins", action="store_true", help="cycle SAO pins 21/22/30/31")
    args = ap.parse_args()

    port = find_port(args.port)
    print("port", port)
    b = Badge(port)
    try:
        if args.restore:
            b.xch("bio clear", ["CLEAR"], wait=0.8)
            print("BIO cleared")
            return 0
        if not BIN.is_file():
            raise SystemExit(f"missing {BIN}")
        data = BIN.read_bytes()
        print(f"install cloudsao ({len(data)} B) pin={args.pin} leds={args.leds}")
        b.upload(data, args.pin, args.clk)
        b.set_leds(args.leds)
        b.set_pin(args.pin)
        if args.scan_pins:
            for p in (21, 22, 30, 31):
                print(f"--- trying pin {p} 2s ---")
                b.set_pin(p)
                time.sleep(2)
            b.set_pin(args.pin)
        print("running. retarget: --pin 22|30|31   restore: --restore")
        return 0
    finally:
        b.close()


if __name__ == "__main__":
    sys.exit(main())
