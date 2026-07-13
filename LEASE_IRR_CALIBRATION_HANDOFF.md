# CRP Pricing & Proposal — Lease/IRR Engine Rebuild Handoff

**Purpose:** The in-browser (JS) IRR engine in `Pricing___Proposal___Coral_Reef_Partners.html` does not match the CRP Internal Investment Model. It must be rebuilt to replicate the model's actual cash-flow structure, then validated against two ground-truth points. Do this in a fresh session with full context budget.

---

## The problem (confirmed, not speculative)

The JS after-tax IRR engine is **structurally too simple** (a ~5-line annual approximation with tuned constants). It reads 0.9–2.6 percentage points LOW versus the real model, and **no single set of constants can fix both calibration points** — proof the structure, not the calibration, is wrong.

| Deal | Model IRR (ground truth) | Current JS engine | Error |
|---|---|---|---|
| Template example* | **8.298%** | 5.68% | −2.62 pt |
| User standard deal** | **8.87%** | 7.97% | −0.90 pt |

*Template example: 1690 kW, 2,100,000 kWh, $2.06/W EPC, PPA $0.0838/kWh, 1.5% esc, rebate = 8% of gen ($168k), **no SREC**, 30% ITC.
**User standard deal: 4200 kW, 5,100,000 kWh, $1.75/W EPC, $0.095/kWh utility payment, 1% esc, **SREC $22/MWh on PA Luminace curve**, 30% ITC, 12.5 acres, rebate 0.

A grid search over ITC monetization / capex-timing / depreciation-basis nailed the user deal (8.91%) but left the template at 6.61% — the engine cannot reproduce both because it omits the model's real depreciation timing, tax-equity mechanics, and the buyout at sale year 2030 that the model's IRR actually reflects.

## Two separate bugs found

1. **Structural (main):** JS cash-flow model too simplified. Must be rebuilt from the model's real rows.
2. **SREC defaulting to 0:** In the lease tab (`computeLease()`), SREC/REC was defaulting to $0 for PA deals. **All PA deals must assume SREC on the PA Luminace de-escalation curve** (user directive). The curve itself is already correct in the widget (see below) — the bug was that the market defaults set it to 0 and the field wasn't being populated.

## What is ALREADY correct (do not "fix")

- **PA Luminace SREC de-escalation curve** — the widget's hardcoded `SREC_PROPS_PA` array EXACTLY matches the model (`Portflio Assumptions` row 22, "Merchant RECs $/MWh", starting col O). Verified value-by-value. Curve as proportions of yr1:
  ```
  [1.0,0.972,0.924165,0.87633,0.828496,0.780661,0.737134,0.708908,0.665382,0.641464,
   0.613239,0.565188,0.524799,0.519217,0.493256,0.468594,0.445164,0.422906,0.401761,0.381673,
   0.362589,0.34446,0.327237,0.310875,0.295331,0.278216,0.242777,0.183607,0.187279,0.190745]
  ```
  Apply: `srec_$/MWh_yr_t = srec_yr1 * SREC_PROPS_PA[t-1]`. User uses $22/MWh yr1 for PA.
- **Lease framing** (user confirmed): lease tab solves the MAX lease $/acre CRP can pay the host at each IRR target (10/11/12/14%). Acreage is display-only, never in the IRR math. Higher IRR target → lower affordable lease. Blank = target above the project's zero-lease ceiling (real economics, but should be LABELED, not blank).
- **Depreciation method:** spread 5-yr MACRS (user confirmed — NOT 100% bonus yr1).

## The fix: rebuild JS engine from the model's real cash flows

The model's ground-truth annual cash-flow rows are CACHED and readable via `openpyxl(data_only=True)` — no headless recalc needed (LibreOffice recalc returns None for this VBA/external-link model; do NOT rely on it).

**Model file:** `CRP_Investment_Model__Template.xlsm` (16MB real binary in project).

**Input cells** (`Assumptions Summary` sheet, "Quick Inputs"):
- E50 = System Size (kW DC)
- E51 = Year-1 Production (kWh)
- E52 = EPC ($/W)
- E53 = PPA Length (years)
- E54 = PPA/utility Rate ($/kWh)
- E55 = PPA Escalator (decimal, e.g. 0.015)
- E56 = Utility Rebate ($)
- E1  = Acres

**Output / IRR:**
- E5 = Asset Life IRR (after-tax, project) — the target metric. `=IF($H$43,X19,X7)`
- H43 = after-tax toggle = `Sponsorship!E37` (currently TRUE)
- E6 MOIC, E7 Payback
- Sale year = `Sponsorship!E29` = 2030 (≈6-yr hold + buyout — the model IRR reflects this, NOT a pure 30-yr hold)

**Ground-truth annual cash-flow rows (`Monthly Portfolio`, cached — col G = first annual summary col):**
- Row 132 = EBITDA
- Row 140 = Total Depreciation
- Row 154 = Asset Pre-tax Cash Flow
- Row 155 = Taxes
- Row 156 = ITC Used
- Row 157 = **Asset After-tax Cash Flow** ← replicate the IRR (XIRR) of this row from COD

**Revenue taxonomy the model uses (`Monthly Portfolio` rows 61–82)** — the JS engine currently omits most of these:
- 62 PPA/Lease, 64 Contracted REC, 65 Program REC, 66 Refunded/Transferred ITC, 67 Upfront State Rebate, 71 Solar Energy, 72 Solar Capacity
- OpEx (rows 88–131) is far richer than the JS "$12/kW" line: preventative maint, monitoring, panel washing, vegetation, SCADA, comms, billing, corrective maint, decommissioning bond, property taxes, insurance (123–129), overhead (130), asset management (131). The single $12/kW O&M is a likely source of error.

## Recommended rebuild approach

1. For BOTH calibration deals, write inputs to `Assumptions Summary` E50–E56/E1, read the cached `Monthly Portfolio` row 157 (Asset After-tax CF) annual series + the E5 IRR. (The template's own baked-in example already has cached values for point 1; write+save is only needed to refresh, but recalc won't cache — so instead extract the EXISTING cached cash-flow SHAPE and the two known IRRs 8.298%/8.87% as targets.)
2. Rebuild `buildAfterTaxCfs()` in JS to reproduce the model's actual after-tax CF shape: proper MACRS depreciation timing, ITC treatment as the model books it (row 156 / `Monthly Portfolio` G166+G66), realistic multi-line OpEx, and the sale-year/buyout treatment if it materially drives the IRR.
3. Validate: JS must reproduce **8.298%** (template) AND **8.87%** (user deal) within ~0.1 pt BEFORE shipping.
4. Confirm the user's expectation holds: at $0.095/kWh with $22 SREC, the user deal should reach ~10% IRR with roughly **$1,500/acre** of lease room. Verify the lease solver returns ~$1,500/ac at 10% for the standard deal.
5. Wire PA deals to auto-apply $22/MWh SREC on the Luminace curve by default (remove the $0 default in `MARKET_DEFAULTS` / `computeLease`).
6. Label unreachable IRR rows clearly (e.g. "exceeds max IRR X.X%") instead of blank.
7. Save corrected `Pricing___Proposal___Coral_Reef_Partners.html` to outputs AND re-upload to the project so it persists.

## Files (project → runtime)
- `Pricing___Proposal___Coral_Reef_Partners.html` — the UI + JS engine to rebuild
- `crp_pipeline.py`, `crp_irr_model.py` — pipeline + Python model replica (may also need the same calibration)
- `CRP_Investment_Model__Template.xlsm` → `investment_model_template.xlsm` (ground truth)
- `CRP_Solar_Project_Financials__Template.xlsm` → `financials_template.xlsm`
- `proposal_template_FINAL.docx` — **persistently a 16KB text stub, not the real ~8MB binary; must be uploaded into chat each session** (unrelated to this bug but will block full proposal generation)

## Key principle (user directive)
Do NOT reverse-engineer the model with tuned fudge-constants. Build the JS engine from the model's actual cash-flow structure so IRR timing/consideration is consistent across both. If the model treats revenue/depreciation/exit timing carefully, the JS engine must too.
