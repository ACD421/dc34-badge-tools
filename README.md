# DC34 Badge Tools

Working Python tooling for the **DEF CON 34 Human badge** (Baochip / OpenMoko USB `1D50:6198`).

Verified on stock conference badges over USB serial. No developer mode. Does **not** wipe `k0` or flash badge firmware.

## Quick start

```bash
git clone https://github.com/ACD421/dc34-badge-tools.git
cd dc34-badge-tools
pip install -r requirements.txt
pip install git+https://github.com/bunnie/dc34-image.git   # only needed for OLED images

# Wake the badge (screen on), plug USB, then:
python apply_max_gene.py --crazy
```

Lights should go full chaos. That’s the main tool.

| Tool | Purpose |
|------|---------|
| **`apply_max_gene.py`** | **Primary** — install BadgeMu BIO + force max/crazy phenotype |
| `remax.py` | Alias for `apply_max_gene.py --crazy` (same flags) |
| `watch_reapply_gene.py` | Re-apply crazy gene on every USB attach (power-cycle helper) |
| `apply_image.py` | Upload 128×128 (or any) image to the OLED |
| `dump_genes.py` | Read PDDB diploid from vault logs; restores max gene by default |
| `forge_gamete.py` | Seal a max gamete QR with the published light key `k0` |
| `screens/` | Ready-made 1-bit OLED bitmaps |

---

## Requirements

- Windows / macOS / Linux
- Python 3.10+
- DC34 Human badge on USB (console CDC serial)
- Close other serial terminals (PuTTY, Arduino Serial Monitor, etc.) before running

```bash
pip install -r requirements.txt
# OLED uploads only:
pip install git+https://github.com/bunnie/dc34-image.git
```

---

## Max lights (BadgeMu) — the reliable path

Same protocol as the public gene light bridge: magic frame `0xDC34B10C`, nine phenotype bytes, jack eyes `0x20000000`.

```bash
# Auto-detect first 1D50:6198 port
python apply_max_gene.py --crazy

# Explicit port
python apply_max_gene.py --port COM8 --crazy

# Milder “max” defaults (not full crazy)
python apply_max_gene.py

# Same as --crazy
python remax.py
python remax.py --port COM8

# Restore stock vault lights (clears BIO / BadgeMu)
python apply_max_gene.py --restore
```

### Crazy phenotype (`--crazy`)

```
0f ff ff ff ff 00 ff 00 00
```

| Byte | Field | Value | Why |
|------|--------|------:|-----|
| 0 | cd_period | 15 | denser spatial waves |
| 1 | cd_rate | 255 | max chase speed |
| 2 | cd_dir | 255 | direction sense |
| 3 | sat | 255 | full saturation |
| 4 | hue_ratedir | 0xFF | max hue rate + reverse |
| 5–6 | hue_base / bound | 0 / 255 | full spectrum |
| 7 | chaser (lin) | 0 | rare eyes / shooting-star (`lin < 88`) |
| 8 | nonlin | 0 | no square-dim |

Eyes forced on via `0x20000000`.

### Why power-off loses it

BadgeMu + forced phenotype live in **BIO RAM**. The PDDB diploid (QR breeding genome) is unchanged. After reboot or long sleep, vault reloads stock genes.

```bash
# Leave this running; reapplies after every unplug/replug
python watch_reapply_gene.py

# Apply once when badge shows up, then exit
python watch_reapply_gene.py --once
```

Or just re-run `python apply_max_gene.py --crazy` after plug-in.

### Why this works better than ColorKernel

BadgeMu is a thin bridge into the **official lightgenes** renderer. ColorKernel replaces that engine — fine for lab experiments, not the conference light look.

---

## Screen images (OLED)

The badge OLED is **128×128 monochrome**. Stock conference mode alternates the DEF CON logo with your uploaded custom image.

```bash
pip install git+https://github.com/bunnie/dc34-image.git

# Packaged bitmaps (already 128×128 1-bit)
python apply_image.py screens/badge_screen_moon.png
python apply_image.py screens/badge_screen_doom.png
python apply_image.py screens/badge_screen_breed_or_bleed.png

# Any photo/logo — resize + dither
python apply_image.py myart.jpg --force

python apply_image.py --port COM8 screens/badge_screen_wdl.png
python apply_image.py --clear
```

**After upload, lights may drop** (serial console busy). Re-max:

```bash
python apply_max_gene.py --crazy
```

If the uploader prints `SUCCESS was never received` but all 32 chunks were `[OK]`, the image usually still painted — power-cycle the screen view or re-upload.

### Packaged screens (`screens/`)

| File | What |
|------|------|
| `badge_screen_moon.png` | Edgerunners moon scene |
| `badge_screen_doom.png` | DOOM wordmark |
| `badge_screen_wdl.png` | Watch Dogs Legion logo |
| `badge_screen_breed_or_bleed.png` | BREED OR BLEED + Tron grid |
| `badge_screen_hackers.png` | Hackers-style terminal / skyline |
| `badge_screen_max.png` | DC34 MAX / HUMAN card |
| `*_preview.png` | Desktop previews only — do not upload |

---

## Dump genes on a badge

```bash
python dump_genes.py
python dump_genes.py --port COM6

# Dump only — leave stock vault phenotype (no BadgeMu restore)
python dump_genes.py --no-restore
```

`bio clear` is required to surface the vault diploid in the console log; that also **evicts BadgeMu**. By default the script then runs `apply_max_gene.py --crazy` so max lights come back.

---

## QR gene forge (optional — not pure force)

Light exchange key (global, published):

```
7ad84ed0e00aec0499ede65615e1da517c0150230d2abc6ec7b566e621e740b3
```

In `keys/k0.txt` (comment headers allowed).  
Source: [nastea1/dc34-gamete](https://github.com/nastea1/dc34-gamete) — published with bunnie’s permission.  
Firmware check: `sha256(k0)` starts with `dca9ea49`.

**QR syngamy mixes with the receiver’s egg** — it is not pure force like BadgeMu. Prefer serial `--crazy` for instant max lights.

### CLI

```bash
python forge_gamete.py --phase1-b45 "...." --out sealed_max_gamete.png
python forge_gamete.py --nonce <24 hex chars> --out sealed_max_gamete.png
# --max is optional (default haploid is already crazy max)
```

Default haploid matches `apply_max_gene.py --crazy` (`0f ff ff ff ff 00 ff 00 00`).  
Default `--type 0` = badge type **none** (avoids inbreeding mutation).

See `GAMETE_HOWTO.md` and the upstream workbench.

---

## Troubleshooting

| Symptom | Fix |
|---------|-----|
| `DC34 badge not found` | Wake badge (any button), use a **data** USB cable, try another port |
| `Access is denied` / COM busy | Close other serial apps; stop any `watch_reapply_gene` / leftover Python |
| Lights die after image upload | `python apply_max_gene.py --crazy` |
| Lights die after power cycle | Expected — re-run max gene or use `watch_reapply_gene.py` |
| `Unknown USB Device` | Charge-only cable or bad enumerate — reseat / different cable |
| Image SUCCESS missing | Often still OK if all chunks `[OK]`; re-upload if screen blank |

---

## Protocol cheatsheet

```
Gene force (serial BIO):
  bio pin 0
  bio clk 1000000
  upload badgemu.bin chunks
  bio reload
  bio tx 0xDC34B10C
  bio tx 0x40000iiBB   × 9   (ii = index, BB = gene byte)
  bio tx 0x20000000          (jack eyes on)

QR breed:
  phase1  base45( HEADER[16] || nonce[12] )
  phase2  base45( AES-256-GCM-SIV(k0, nonce, Haploid[9]||0x00*6||type) )
  HEADER  = 49db7671f34435ed5fddffdfcbb7508a
```

---

## Files

```
apply_max_gene.py       # primary: BadgeMu + max/crazy gene
badgemu.bin             # light bridge BIO (required)
remax.py                # alias → apply_max_gene.py --crazy
watch_reapply_gene.py   # re-apply on USB attach
dump_genes.py           # PDDB gene dump + auto-restore
forge_gamete.py         # optional QR gamete seal
apply_image.py          # OLED uploader wrapper
keys/k0.txt             # published light key
screens/                # OLED bitmaps + previews
GAMETE_HOWTO.md
requirements.txt
```

---

## Credits

- Badge / Baochip / vault protocol: **Andrew “bunnie” Huang** and the DC34 badge team  
- Official image tool: [bunnie/dc34-image](https://github.com/bunnie/dc34-image)  
- Gamete workbench + k0 release: [nastea1/dc34-gamete](https://github.com/nastea1/dc34-gamete)  
- Help hub: [defcon.org/34b](https://defcon.org/34b/)

---

## License

Tooling here is provided as-is for personal / DEF CON badge research.  
Upstream firmware and assets remain under their respective licenses.  
k0 redistributed only as already published with permission by nastea1/bunnie.
