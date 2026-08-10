# DC34 max gene via QR (k0 published)

Repo: https://github.com/nastea1/dc34-gamete
k0: see dc34-gamete/k0.txt (sha256 starts dca9ea49 — matches firmware)

## Browser (easiest)
1. Open: C:\Users\andre\dc34-lights\dc34-gamete\gamete-workbench.html
2. Paste k0 from k0.txt → Verify & save
3. On badge: press left or right → key QR on screen
4. Photo that QR into the workbench
5. Drag sliders to max (or set chaser low, sat 255, etc.)
6. badge_type = none (important — avoids inbreeding mutation)
7. Show sealed QR to badge camera (GeneScan / middle button flow)

## CLI forge
```
python forge_gamete.py --phase1-b45 "...." --out sealed_max_gamete.png
# or after decoding nonce from phase1:
python forge_gamete.py --nonce <24hex> --out sealed_max_gamete.png
```

Default haploid = 0f ff ff ff ff 00 ff 00 00 (same as apply_max_gene --crazy)

## Remember
- QR syngamy MIXES with your egg — not pure force like BadgeMu
- Several seals may be needed for chaser/eyes to stick (README)
- BadgeMu serial still best for instant force phenotype
