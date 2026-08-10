# DC34 Badge Tools

Working Python tooling for the **DEF CON 34 Human badge** (Baochip / OpenMoko `1D50:6198`).

What actually works on a stock conference badge over USB serial:

| Tool | Purpose |
|------|---------|
| `apply_max_gene.py` | **Main tool** — install BadgeMu BIO + force max/crazy light phenotype |
| `watch_reapply_gene.py` | Re-apply max gene every time the badge enumerates on USB |
| `dump_genes.py` | Read diploid + phenotype from vault logs (`bio clear`) |
| `forge_gamete.py` | Seal a max gamete QR with the published light key `k0` |
| `remax.py` | Compact re-apply helper |

Does **not** require developer mode and does **not** wipe `k0`.

---

## Requirements

- Windows / macOS / Linux
- Python 3.10+
- DC34 badge on USB (console CDC serial)

```bash
pip install -r requirements.txt
```

---

## Max lights (BadgeMu) — the reliable path

This is the same protocol as the gene light bridge: magic frame `0xDC34B10C`, nine phenotype bytes, optional jack eyes `0x20000000`.

```bash
# Auto-detect first 1D50:6198 port
python apply_max_gene.py --crazy

# Explicit port (Windows example)
python apply_max_gene.py --port COM8 --crazy

# Slightly milder "max" defaults
python apply_max_gene.py

# Restore stock vault lights (clears BIO)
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

BadgeMu + forced phenotype live in **BIO RAM**. PDDB diploid (QR breeding genome) is unchanged. After reboot, vault reloads stock genes. Fix:

```bash
python watch_reapply_gene.py
```

…or re-run `apply_max_gene.py --crazy` after plug-in.

### Why this works better than ColorKernel

BadgeMu is a thin bridge into the **official lightgenes** renderer. ColorKernel replaces that engine with a different pixel protocol — fine for lab experiments, not the conference light look.

---

## Dump genes on a badge

```bash
python dump_genes.py
# then restore lights:
python apply_max_gene.py --crazy
```

Parses the diploid logged on `bio clear`.

---

## Screen image (OLED)

Official uploader: [bunnie/dc34-image](https://github.com/bunnie/dc34-image)

```bash
pipx install git+https://github.com/bunnie/dc34-image.git
dc34-image --port COM6 --image your.png --force   # any image → 128×128 B&W
dc34-image --port COM6 --clear
```

128×128 monochrome. Example badge bitmaps are under `screens/` (previews).

After an image upload, re-run `apply_max_gene.py --crazy` if lights dropped.

---

## QR gene forge (published k0)

Light exchange key (global, not per-badge):

```
7ad84ed0e00aec0499ede65615e1da517c0150230d2abc6ec7b566e621e740b3
```

Stored in `keys/k0.txt`.  
Source: [nastea1/dc34-gamete](https://github.com/nastea1/dc34-gamete) — **published with bunnie’s permission (Aug 2026)**.  
Firmware check: `sha256(k0)` starts with `dca9ea49`.

### Browser workbench

Also open the upstream HTML tool:

```text
https://github.com/nastea1/dc34-gamete
```

1. Paste k0 → verify  
2. Badge: left/right → **key QR** (phase 1)  
3. Photo / decode into the tool  
4. Set genes; **badge type = none** (avoids inbreeding mutation)  
5. Show sealed QR to badge camera  

### CLI

```bash
# After you have phase-1 base45 from the badge key QR:
python forge_gamete.py --phase1-b45 "...." --out sealed_max_gamete.png

# Or raw 12-byte nonce hex:
python forge_gamete.py --nonce <24 hex chars> --out sealed_max_gamete.png
```

Default haploid matches `--crazy`.

**Note:** QR syngamy *mixes* with the receiver’s egg — it is not pure force like BadgeMu. Several seals may be needed for chaser/eyes to stick.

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
  phase2  base45( AES-256-GCM-SIV(k0, nonce, Haploid[9]||0×6||type) )
  HEADER  = 49db7671f34435ed5fddffdfcbb7508a
```

---

## Files

```
apply_max_gene.py      # primary: BadgeMu + max/crazy gene
badgemu.bin            # light bridge BIO (required)
remax.py
watch_reapply_gene.py
dump_genes.py
forge_gamete.py
keys/k0.txt            # published light key + attribution
screens/               # example OLED previews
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
