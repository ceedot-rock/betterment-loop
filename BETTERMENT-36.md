# Betterment loop ×36 (meta ×3 on 0.3.0 → 0.3.1)

Sealed: 2026-12-03  
Harness: betterment-loop `0.3.1`  
Branch: `betterment/x3-meta`  
Gates: push optional — toolkit mirror `ceedot-rock/betterment-loop`.

## Pass 0

| Finding | Severity |
|---------|----------|
| No self `.betterment.json` (could not dogfood) | P1 |
| Seal markdown omitted harness version | P2 |
| No automated README ↔ PRICING ↔ pyproject version check | P2 |

## Passes (×3)

1. Add dogfood `.betterment.json` + `scripts/smoke_pricing.py` (bench `pricing_ok`).
2. Seal output includes `Harness: betterment-loop \`{version}\``.
3. Meta tests (`MetaDogfood`) + bump **0.3.1** + CHANGELOG + PLAYBOOK dogfood note.

## Verify

```
python -m pytest tests -q
python scripts/smoke_pricing.py
python betterment_loop.py --version   # 0.3.1
```

## Notes

Continues numbering after `BETTERMENT-33.md` (commercial 0.3.0). This seal is **+3** meta passes only.
