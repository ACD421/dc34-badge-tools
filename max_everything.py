#!/usr/bin/env python3
"""
MAX EVERYTHING — ColorKernel pixel engine, full brightness, RGB rainbow all 10 LEDs.
This is the workbench Direct LED path (not half-broken BadgeMu gene spam).
k0 untouched.
"""
from __future__ import annotations

import base64
import struct
import sys
import time
import zlib
from pathlib import Path

import serial
from serial.tools import list_ports

BIN = Path(__file__).with_name("colorkernel.bin")
CHUNK = 64
BIO_MAX = 0xF00
CLK = 2_800_000  # DIRECT_LED_BRIDGE_CLOCK
FRAME = 0xDC34D2CE
TICK_MS = 20
EFFECT_RGB = 0x1000
N = 10


def find_port() -> str:
    for p in list_ports.comports():
        if (p.vid, p.pid) == (0x1D50, 0x6198):
            return p.device
    raise SystemExit("DC34 badge not on USB")


def hsv_word(h: int, s: int = 255, v: int = 255) -> int:
    """HSV → GRB packed for ColorKernel."""
    region = h // 43
    rem = (h - region * 43) * 6
    p = (v * (255 - s)) >> 8
    q = (v * (255 - ((s * rem) >> 8))) >> 8
    t = (v * (255 - ((s * (255 - rem)) >> 8))) >> 8
    if region == 0:
        r, g, b = v, t, p
    elif region == 1:
        r, g, b = q, v, p
    elif region == 2:
        r, g, b = p, v, t
    elif region == 3:
        r, g, b = p, q, v
    elif region == 4:
        r, g, b = t, p, v
    else:
        r, g, b = v, p, q
    return ((g << 16) | (r << 8) | b) & 0xFFFFFFFF


def main() -> int:
    port = find_port()
    print("port", port)
    if not BIN.is_file() or BIN.stat().st_size != 3052:
        raise SystemExit(f"need colorkernel.bin 3052B, got {BIN}")

    data = BIN.read_bytes()
    ser = serial.Serial(port, 1_000_000, timeout=0.35)
    try:
        ser.dtr = True
        ser.rts = True
        time.sleep(0.45)
        ser.reset_input_buffer()

        def drain(rounds: int = 20) -> str:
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

        def xch(cmd: str, accept: list[str], wait: float = 0.5, retries: int = 10) -> str:
            last = ""
            for attempt in range(retries + 1):
                ser.write((cmd + "\r\n").encode())
                time.sleep(wait + min(attempt, 5) * 0.12)
                last = drain()
                ok = any(a in last for a in accept)
                if "timeout" in last and "OK" in last:
                    ok = True
                # bio tx sometimes only logs the word then OK late
                if "OK" in last:
                    ok = True
                print(("OK" if ok else "??"), cmd[:68])
                if ok:
                    return last
                time.sleep(0.25)
            raise RuntimeError("FAIL %s\n%s" % (cmd, last[-600:]))

        def tx(word: int, wait: float = 0.85) -> None:
            xch("bio tx 0x%08x 1" % (word & 0xFFFFFFFF), ["OK"], wait=wait)

        print("=== MAX EVERYTHING (ColorKernel) ===")
        xch("echo maxall", ["maxall"])
        xch("bio ready", ["OK"])
        xch("bio clear", ["CLEAR"], wait=1.2)
        xch("bio ready", ["OK"])
        xch("bio pin 0", ["OK"])
        xch("bio clk %d" % CLK, ["OK"])

        padn = (CHUNK - len(data) % CHUNK) % CHUNK
        padded = data + bytes(padn)
        nchunks = len(padded) // CHUNK
        print("upload ColorKernel %d B / %d chunks @ %d Hz" % (len(data), nchunks, CLK))
        for i in range(nchunks):
            wire = struct.pack(">H", i) + padded[i * CHUNK : (i + 1) * CHUNK]
            wire += struct.pack(">I", zlib.crc32(wire) & 0xFFFFFFFF)
            xch("bio " + base64.b64encode(wire).decode(), ["OK", "SUCCESS"], wait=0.28)
            if i % 8 == 0 or i == nchunks - 1:
                print("  chunk", i + 1, nchunks)
        if nchunks < BIO_MAX // CHUNK:
            xch("bio pad", ["SUCCESS"], wait=1.0)
        xch("bio reload", ["BIO load successful"], wait=1.4)
        time.sleep(0.5)

        # Full frame: magic + 10 colors + 10 configs + 10 effects
        # period 600ms → 30 ticks; onTime = full for RGB; brightness 255
        period_ms = 600
        period_ticks = max(1, period_ms // TICK_MS)  # 30
        on_ticks = period_ticks  # RGB uses full period
        config = ((on_ticks & 0xFFF) << 20) | ((period_ticks & 0xFFF) << 8) | 255

        colors = [hsv_word((i * 25) % 256) for i in range(N)]  # spread around wheel
        # eyes (0,1) extra hot white base so they pop between RGB cycles
        colors[0] = 0x00FFFFFF
        colors[1] = 0x00FFFFFF
        configs = [config] * N
        # RGB effect + staggered start delay (ticks)
        effects = []
        for i in range(N):
            delay_ms = i * 60
            delay_ticks = min(0xFFF, delay_ms // TICK_MS)
            effects.append((delay_ticks | EFFECT_RGB) & 0xFFFFFFFF)

        print("FRAME full-bright RGB rainbow all 10 pixels")
        tx(FRAME, 1.0)
        print("colors...")
        for i, c in enumerate(colors):
            print("  LED%d color 0x%08x" % (i, c))
            tx(c, 0.75)
            time.sleep(0.05)
        print("configs brightness=255 rgb period=%dms..." % period_ms)
        for c in configs:
            tx(c, 0.75)
            time.sleep(0.05)
        print("effects RGB staggered...")
        for i, e in enumerate(effects):
            print("  LED%d effect 0x%08x" % (i, e))
            tx(e, 0.75)
            time.sleep(0.05)

        print("MAXED ColorKernel. BIO ACTIVE / PIXEL ENGINE. k0 safe.")
        print("Restore stock: bio clear  OR  bio tx 0xdc340ff0 1 then bio clear")
        return 0
    finally:
        ser.close()


if __name__ == "__main__":
    sys.exit(main())
