#!/usr/bin/env python3
"""
crp_github_bootstrap.py — Session bootstrap for the CRP PPA/Purchase pipeline
that pulls files (especially the real proposal_template.docx binary) straight
from your GitHub repo via raw.githubusercontent.com, which is on the server
allowlist. This is the permanent fix for the "docx keeps arriving as a 16KB
text stub" problem — GitHub raw serves the true ~8MB binary every time.

USAGE
-----
1. Edit RAW_BASE below to point at your repo/branch.
2. In any session:  python3 crp_github_bootstrap.py
3. Then run the pipeline as usual.

It is idempotent. It verifies every binary is a real zip container (not a stub)
before declaring READY, and copies code files to /home/claude/ with the exact
names the pipeline hardcodes.
"""
import os, shutil, sys, zipfile, urllib.request

HOME = "/home/claude"

# ── EDIT THIS ────────────────────────────────────────────────────────────────
# Point at the raw content root of your repo, e.g.:
#   https://raw.githubusercontent.com/<user>/<repo>/<branch>
RAW_BASE = "https://raw.githubusercontent.com/YOUR_USER/YOUR_REPO/main"
# ─────────────────────────────────────────────────────────────────────────────

# repo filename -> destination path the pipeline expects
REMOTE_MAP = {
    "proposal_template.docx"                     : f"{HOME}/proposal_template.docx",
    "CRP_Solar_Project_Financials__Template.xlsm": f"{HOME}/financials_template.xlsm",
    "CRP_Investment_Model__Template.xlsm"        : f"{HOME}/internal_investment_template.xlsm",
    "crp_pipeline.py"                            : f"{HOME}/crp_pipeline.py",
    "irr_engine.py"                              : f"{HOME}/irr_engine.py",
    "crp_irr_engine_v2.py"                       : f"{HOME}/crp_irr_engine_v2.py",
    "Pricing___Proposal___Coral_Reef_Partners.html":
                                                   f"{HOME}/pricing_proposal_ui.html",
}

# Also mirror the investment model to the second name the pipeline may open.
ALIASES = {
    f"{HOME}/internal_investment_template.xlsm": f"{HOME}/investment_model_template.xlsm",
}

# Real binaries: (min_bytes) — anything smaller is a stub.
BINARY_MIN = {
    f"{HOME}/proposal_template.docx"            : 1_000_000,
    f"{HOME}/financials_template.xlsm"          : 100_000,
    f"{HOME}/internal_investment_template.xlsm" : 5_000_000,
    f"{HOME}/investment_model_template.xlsm"    : 5_000_000,
}

def _valid_zip(path):
    try:
        with zipfile.ZipFile(path) as z:
            return z.testzip() is None and len(z.namelist()) > 3
    except Exception:
        return False

def fetch(remote, dest):
    url = f"{RAW_BASE}/{remote}"
    req = urllib.request.Request(url, headers={"User-Agent": "crp-bootstrap"})
    with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
        shutil.copyfileobj(r, f)

def main():
    if "YOUR_USER/YOUR_REPO" in RAW_BASE:
        print("✗ Edit RAW_BASE at the top of crp_github_bootstrap.py first.")
        sys.exit(2)

    print("=" * 64)
    print("  CRP PPA/PURCHASE — GITHUB BOOTSTRAP")
    print("=" * 64)

    ok, failed, stubs = [], [], []
    for remote, dest in REMOTE_MAP.items():
        try:
            fetch(remote, dest)
            if dest in BINARY_MIN:
                size = os.path.getsize(dest)
                if size < BINARY_MIN[dest] or not _valid_zip(dest):
                    stubs.append((dest, size)); continue
            ok.append((dest, remote))
            print(f"  ✓ {os.path.basename(dest):<44} <- {remote}")
        except Exception as e:
            failed.append((remote, str(e)))
            print(f"  ✗ {remote}: {e}")

    for dest, alias in ALIASES.items():
        if os.path.exists(dest):
            shutil.copy(dest, alias)

    print("-" * 64)
    for dest, size in stubs:
        print(f"  ⚠ STUB: {os.path.basename(dest)} = {size:,} bytes (upload real binary to repo)")
    for remote, err in failed:
        print(f"  ✗ FETCH FAILED: {remote}")

    blocked = bool(stubs) or any(r.endswith((".py", ".html", ".xlsm")) for r, _ in failed)
    if not blocked:
        print("  ✓ READY — all files fetched and verified. Run the pipeline.")
    else:
        print("  ✗ Not ready — see items above.")
    print("=" * 64)
    sys.exit(1 if blocked else 0)

if __name__ == "__main__":
    main()
