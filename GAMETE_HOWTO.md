# DC34 max gene via QR (optional)

BadgeMu serial (`apply_max_gene.py --crazy`) is still the reliable path for **instant pure force**.  
QR breeding **mixes** with the receiver’s egg — not a pure overwrite.

## Key (`k0`)

Published light-exchange key (AES-256-GCM-SIV):

- File in this repo: **`keys/k0.txt`** (comments allowed; first hex line is the key)
- Upstream: [nastea1/dc34-gamete](https://github.com/nastea1/dc34-gamete)
- Firmware check: `sha256(k0)` starts with **`dca9ea49`**

## Browser workbench (easiest)

1. Open the upstream workbench from [nastea1/dc34-gamete](https://github.com/nastea1/dc34-gamete) (`gamete-workbench.html`)
2. Paste k0 from `keys/k0.txt` → Verify & save
3. On badge: press left or right → **key QR** on screen (phase 1)
4. Photo / decode that QR into the workbench
5. Set genes to max (or chaser low, sat 255, etc.)
6. **badge_type = none** (avoids inbreeding mutation)
7. Show sealed QR to badge camera (GeneScan / middle-button flow)

## CLI forge (this repo)

```bash
# From phase-1 base45 (full string from badge key QR):
python forge_gamete.py --phase1-b45 "...." --out sealed_max_gamete.png

# Or 12-byte nonce hex decoded from phase 1:
python forge_gamete.py --nonce <24hex> --out sealed_max_gamete.png

# --max is optional (default haploid is already crazy max)
python forge_gamete.py --max --nonce <24hex> --out sealed_max_gamete.png
```

Default haploid = `0f ff ff ff ff 00 ff 00 00` (same as `apply_max_gene.py --crazy`).  
Default `--type 0` = badge type none.

## Remember

- QR syngamy **mixes** with your egg — not pure force like BadgeMu
- Several seals may be needed for chaser/eyes to stick
- Power cycle still loses BadgeMu force; re-run `apply_max_gene.py --crazy` or `watch_reapply_gene.py`
