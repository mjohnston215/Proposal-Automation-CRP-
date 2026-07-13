# CRP Proposal Automation — UNIFIED (PPA/Purchase + Lease)

One repo, one bootstrap, one interface, one dispatcher — covers **both** deal
structures. No per-session binary uploads.

## Files (upload ALL of these to the repo root)

| File | Real binary? | Used by |
|---|---|---|
| `crp_bootstrap.py` | — | Session bootstrap (fetches + verifies everything) |
| `crp_generate.py` | — | **Single dispatcher** — routes on `deal_structure` |
| `crp_pipeline.py` | — | PPA/Purchase engine |
| `generate_lease.py` | — | Lease engine |
| `irr_engine.py`, `crp_irr_engine_v2.py` | — | IRR / lease-rate solver |
| `Pricing___Proposal___Coral_Reef_Partners.html` | — | Unified UI (both structures) |
| `proposal_template.docx` | ✅ 4.84 MB | PPA/Purchase output |
| `CRP_Solar_Lease_Option_-_Template.docx` | ✅ 1.08 MB | Lease output |
| `CRP_Solar_Project_Financials__Template.xlsm` | ✅ 673 KB | Customer model |
| `CRP_Investment_Model__Template.xlsm` | ✅ 16 MB | IRR ground truth |
| `LEASE_IRR_CALIBRATION_HANDOFF.md` | — | Reference |

## ⚠️ Critical: replace the broken proposal template in your repo

A rename earlier replaced the real proposal binary with an empty 2-byte file.
**Upload `proposal_template.docx` from this bundle (4.84 MB) to the repo root**,
overwriting the empty one. Verify on GitHub it reads ~4.8 MB, not bytes.
Keep the name `proposal_template.docx` (the bootstrap also falls back to
`proposal_template_FINAL.docx` if that's what's there — either works).

## How it works

- **One entry point:** `crp_generate.generate(params)`. It reads
  `params['deal_structure']` and routes:
  - `ppa` / `purchase` → `crp_pipeline.generate_proposal`
  - `lease` → `generate_lease.generate`
- The **UI** already has a Deal Structure selector and emits `deal_structure`;
  its submit prompt now calls `crp_generate.generate()`, so both structures run
  from the same screen.

## Per session

```
python3 crp_bootstrap.py     # fetches + integrity-checks BOTH structures
```
Declares `PPA/Purchase: READY` and `Lease: READY` only when every required
binary passes a real-zip check. Then submit the deal via the UI or as JSON.
