#!/usr/bin/env python3
"""
crp_generate.py — SINGLE entry point for ALL CRP deal structures.

One function, `generate(params)`, routes on params['deal_structure']:
  - 'ppa' / 'purchase' / 'system_purchase'  -> crp_pipeline.generate_proposal
  - 'lease' / 'land_lease' / 'roof_lease'   -> generate_lease.generate

This is what the UI and the project instructions call. You never have to know
which underlying module handles a structure — this dispatches correctly and
returns a normalized result dict with output file paths.

Usage:
    from crp_generate import generate
    result = generate(params)   # params includes 'deal_structure'
    # result = {'deal_structure':..., 'outputs':[paths...], 'detail':{...}}

CLI:
    python3 crp_generate.py params.json
    cat params.json | python3 crp_generate.py
"""
import os, sys, json, shutil

HOME = "/home/claude"
OUTPUTS = "/mnt/user-data/outputs"

PPA_ALIASES   = {"ppa", "purchase", "system_purchase", "system purchase",
                 "ppa/purchase", "purchase/ppa", "proposal"}
LEASE_ALIASES = {"lease", "land_lease", "roof_lease", "land lease", "roof lease",
                 "land/roof lease", "community_solar", "community solar"}


def _norm(s):
    return str(s or "").strip().lower()


def _copy_out(paths):
    os.makedirs(OUTPUTS, exist_ok=True)
    out = []
    for p in paths:
        if p and os.path.exists(p):
            dest = os.path.join(OUTPUTS, os.path.basename(p))
            shutil.copy(p, dest)
            out.append(dest)
    return out


def generate(params):
    ds = _norm(params.get("deal_structure"))
    if not ds:
        raise ValueError(
            "params['deal_structure'] is required. "
            "Use one of: 'ppa'/'purchase' or 'lease'."
        )

    if ds in PPA_ALIASES:
        import crp_pipeline
        res = crp_pipeline.generate_proposal(params)
        produced = [res.get("proposal_docx")] + list(res.get("financials", []))
        outs = _copy_out(produced)
        return {"deal_structure": "ppa_purchase", "outputs": outs, "detail": res}

    if ds in LEASE_ALIASES:
        import generate_lease
        # lease generator expects a flat param set; template resolves from CWD
        tpl = os.path.join(HOME, "CRP_Solar_Lease_Option_-_Template.docx")
        out_path = generate_lease.generate(params, template_path=tpl)
        outs = _copy_out([out_path])
        return {"deal_structure": "lease", "outputs": outs,
                "detail": {"lease_docx": out_path}}

    raise ValueError(
        f"Unrecognized deal_structure '{params.get('deal_structure')}'. "
        f"Expected PPA/Purchase or Lease."
    )


if __name__ == "__main__":
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            params = json.load(f)
    else:
        params = json.load(sys.stdin)
    result = generate(params)
    print(json.dumps({"deal_structure": result["deal_structure"],
                      "outputs": result["outputs"]}, indent=2))
