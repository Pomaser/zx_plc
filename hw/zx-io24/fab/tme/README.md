# ZX-PLC-IO24: the hand-soldered parts (not at LCSC)

Quantities for **one board**. Checked on 6 Dec 2026 on tme.eu (CZ) and through findchips.com
(RS and Farnell refuse automated requests). **RS Components has all three** (terminals and
82C55A); the PLCC socket comes from TME:

| RS stock no. | Part | Qty | RS stock (findchips, 6 Dec 2026) |
|---|---|---|---|
| 712-4582 | Phoenix 1770940, PTSM 0,5/ 8-2,5-H THR R32 | 3 | 50, ~1.80 USD each, sold in packs |
| 712-4572 | Phoenix 1770908, PTSM 0,5/ 4-2,5-H THR R32 | 1 | 200, ~0.90 USD each, sold in packs |
| 170-8193 | Renesas CS82C55AZ, PLCC-44 | 1 | 289, ~14-18 USD |

Farnell at the same time: 1770940 out of stock, CS82C55AZ 983 in stock.

All the parts:

| Part | Qty | Ref | Where |
|---|---|---|---|
| PLCC-44 socket, THT (NINIGI PLCC 44, TME symbol `PLCC-44`) | 1 | U6 | **TME**, in stock (1719 pcs, ~72 CZK) |
| Phoenix Contact 1770940, PTSM 0,5/ 8-2,5-H THR R32 | 3 | X1, X2, X3 | TME only by 530 pcs and out of stock: Farnell 3241534, RS 712-4582, Mouser, DigiKey |
| Phoenix Contact 1770908, PTSM 0,5/ 4-2,5-H THR R32 | 1 | X4 | TME the same: RS 712-4572, Mouser, DigiKey (Farnell code not found) |
| 82C55A in PLCC-44 (Renesas CS82C55AZ, or IS82C55AZ) | 1 | U6 | JLCPCB / LCSC with the assembly (C3199318, low stock); else Farnell 2983751 (CS82C55AZ96 = the same chip on cut tape; ~890 in stock in Dec 2026), DigiKey / Mouser (CS82C55AZ). TME lists IS82C55AZ (~986 CZK) but out of stock; CP / IP82C55AZ are DIP-40 and do not fit |
| bus socket J1: 0.1" card-edge socket 2x28, straddling a 1.6 mm board, key at 5 | 1 | J1 | not at TME: a ZX Spectrum retro shop (eBay, AliExpress: "ZX Spectrum edge connector"); check it against the 1:1 print first |

`zx-io24_tme.txt` is for TME's "Add multiple products" box (symbol, space, quantity).
