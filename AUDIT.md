# AUDIT — news-image-20261129

Method: 5 web searches across Reuters, AP, Ungated, CEC Taiwan,
IRGC / Sepah News, Adobe Analytics, CoinDesk, CoinTelegraph and regional
outlets; every one of the 60 stories cross-checked against at least one
primary or wire source before being drawn.

Result: 60 verified, 0 corrected after audit, 0 cannot-verify.

Corrections applied during research (before the audit closed):
- Taiwan local elections: early reports said KMT 12 / DPP 9 (preliminary
  counts). The CEC final count of all stations is KMT 11, DPP 10,
  1 independent — the image uses 11 / 10.
- Tirana / Albania clashes: sources conflicted on casualty numbers
  (8 vs 30). The headline carries no casualty total beyond the verified
  8 hurt, 3 held.

Discarded candidates (not in the image):
- RSF Sudan, 19 deaths — event of 25 Nov, too old for 29 Nov.
- Hegseth / Caracas — conflicting dates across sources.
- Jazan refinery strike — 26 Nov, replaced by fresher items.
- Kenya cult chief verdict — 28 Nov daytime, too old for 29 Nov.
- Macy's parade detail — kept only as a tile, not a hero.

Layout checks (asserted in main.py, verified at runtime):
- 54 tiles, 3 heroes, 3 footer items = 60 stories.
- Tile headlines wrap to at most 3 lines of 13 characters; tags at most
  10 characters; hero titles at most 3 lines of 16 characters; hero
  details at most 25 characters; kicker width at most 322 px at scale 2;
  footer line 1 at most 82 characters.
- Output: 1024x1024 PNG, under 1 MiB, byte-identical across two runs.
- Visual check at full size: masthead, dateline, heroes, all 54 tiles
  and the footer are legible; no garbled text, no overlaps, no smears.
