# CRP PPA / Purchase Proposal Pipeline — GitHub Bundle

Everything needed to price and generate **System Purchase / PPA** proposals,
packaged for GitHub so binaries never have to be re-uploaded per session.

## What's in here

| File | Real binary? | Purpose |
|---|---|---|
| `crp_pipeline.py` | — | Main pipeline. `generate_proposal(params)` produces both Purchase and PPA outputs. |
| `irr_engine.py` | — | After-tax XIRR engine (production). |
| `crp_irr_engine_v2.py` | — | Calibration/reference engine. |
| `CRP_Solar_Project_Financials__Template.xlsm` | ✅ 673 KB | Customer-facing financial model. |
| `CRP_Investment_Model__Template.xlsm` | ✅ 16 MB | Internal model = IRR ground truth. |
| `Pricing___Proposal___Coral_Reef_Partners.html` | — | Proposal tool UI. |
| `crp_setup.py` | — | Local bootstrap (copies from `/mnt/project`). |
| `crp_github_bootstrap.py` | — | **GitHub bootstrap — fetches all files, incl. the real docx, from raw.githubusercontent.com.** |
| `proposal_template.docx` | ⚠️ **MISSING — you must add it** | LOCKED Word template (~8 MB). |

## ⚠️ One file you must add before this bundle is complete

`proposal_template.docx` is **not** in this zip. The only copy in the project is
the ~16 KB **text stub** (project/GitHub-through-chat storage corrupts the real
binary down to a stub). I can't regenerate the true ~8 MB LOCKED template — it
has to come from your local copy.

**Do this once:**
1. Add your real `proposal_template.docx` (~8 MB binary) to the repo root, next to these files.
2. Verify on GitHub it shows as ~8 MB, not ~16 KB.

Without it, IRR/pricing runs but **full Word proposal generation is blocked.**

## Setup on GitHub

1. Create/choose a repo, e.g. `coralreefpartners/crp-ppa-pipeline`.
2. Upload every file from this zip **plus** the real `proposal_template.docx`.
3. In `crp_github_bootstrap.py`, set `RAW_BASE` to your repo raw root:
   `https://raw.githubusercontent.com/<user>/<repo>/main`
   (`raw.githubusercontent.com` is on the server allowlist; Dropbox is blocked.)

## Using it in a session

```
python3 crp_github_bootstrap.py     # pulls + verifies all binaries
# then submit inputs / run the pipeline as usual
```

The bootstrap declares **READY** only when every binary is a valid zip container
above its minimum size — so a stubbed docx is caught immediately.

## Notes

- `generate_proposal(params)` already emits **both** Purchase and PPA results per
  site (`run_site_model` returns `(ppa, pur)`); no separate PPA-only entry point
  is needed.
- IRR ground truth = `CRP_Investment_Model__Template.xlsm`, read with
  `openpyxl(data_only=True, keep_vba=True)`. Do not headless-recalc the `.xlsm`.
