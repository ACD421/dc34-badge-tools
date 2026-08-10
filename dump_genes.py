import serial, serial.tools.list_ports, time, sys, re
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
PORT = next(p.device for p in serial.tools.list_ports.comports() if (p.vid, p.pid) == (0x1D50, 0x6198))
print("badge", PORT)
ser = serial.Serial(PORT, 1000000, timeout=0.4)
time.sleep(0.25)
ser.reset_input_buffer()

def xch(cmd, wait=0.5):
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
    for l in t.splitlines():
        print("   ", l)
    return t

r = xch("bio ready", 0.4)
r = xch("bio clear", 1.2)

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
fields = ["cd_period", "cd_rate", "cd_dir", "sat", "hue_ratedir", "hue_base", "hue_bound", "lin/chaser", "nonlin"]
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
    print(f"  brightness:    {'dimmed (nonlin>127)' if nonlin > 127 else 'full (nonlin<=127)'}")
    print(f"  hue rate nibble: {vals[4] & 0xF}, reverse: {((vals[4] >> 4) & 0xF) > 10}")

if not haploids:
    print("NO Haploid structs parsed — raw log above")

ser.close()
print("\nBadgeMu was cleared; restoring crazy gene...")
