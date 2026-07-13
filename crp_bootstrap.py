#!/usr/bin/env python3
"""
crp_bootstrap.py — ONE bootstrap for ALL CRP deal structures (PPA/Purchase AND Lease).

Fetches every file both paths need from the public GitHub repo via
raw.githubusercontent.com (allowlisted), verifies binaries are real (not stubs),
and stages them under /home/claude/ with the exact names the code expects.

    python3 crp_bootstrap.py

Declares READY only when every required file for BOTH structures is present and
every binary passes a real-zip integrity check. If a template is a stub/missing,
it says exactly which one and which deal structure it blocks — no silent half-ready.
"""
import os, shutil, sys, zipfile, urllib.request, time

HOME = "/home/claude"
RAW_BASE = "https://raw.githubusercontent.com/mjohnston215/CRP-Proposal-Automation/main"

# repo filename -> destination path the code expects.
# 'docx_candidates' lets us tolerate the FINAL/plain naming drift automatically.
REMOTE_MAP = {
    # shared code
    "crp_pipeline.py":                              f"{HOME}/crp_pipeline.py",
    "irr_engine.py":                               f"{HOME}/irr_engine.py",
    "crp_irr_engine_v2.py":                        f"{HOME}/crp_irr_engine_v2.py",
    "crp_generate.py":                             f"{HOME}/crp_generate.py",
    "Pricing___Proposal___Coral_Reef_Partners.html": f"{HOME}/pricing_proposal_ui.html",
    # shared data
    "CRP_Solar_Project_Financials__Template.xlsm": f"{HOME}/financials_template.xlsm",
    "CRP_Investment_Model__Template.xlsm":         f"{HOME}/internal_investment_template.xlsm",
    # lease path
    "generate_lease.py":                           f"{HOME}/generate_lease.py",
    "CRP_Solar_Lease_Option_-_Template.docx":      f"{HOME}/CRP_Solar_Lease_Option_-_Template.docx",
}

# Proposal template may live under either name in the repo — try in order.
PROPOSAL_DOCX_CANDIDATES = ["proposal_template.docx", "proposal_template_FINAL.docx"]
PROPOSAL_DOCX_DEST = f"{HOME}/proposal_template.docx"

ALIASES = {f"{HOME}/internal_investment_template.xlsm": f"{HOME}/investment_model_template.xlsm"}

BINARY_MIN = {
    PROPOSAL_DOCX_DEST:                            1_000_000,   # ~4.8MB real
    f"{HOME}/CRP_Solar_Lease_Option_-_Template.docx": 500_000,  # ~1.08MB real
    f"{HOME}/financials_template.xlsm":            100_000,
    f"{HOME}/internal_investment_template.xlsm":   5_000_000,
    f"{HOME}/investment_model_template.xlsm":      5_000_000,
}

# Which files each structure needs, for the per-structure readiness report.
NEEDS = {
    "PPA/Purchase": [f"{HOME}/crp_pipeline.py", f"{HOME}/irr_engine.py",
                     f"{HOME}/financials_template.xlsm",
                     f"{HOME}/internal_investment_template.xlsm",
                     PROPOSAL_DOCX_DEST],
    "Lease":        [f"{HOME}/generate_lease.py",
                     f"{HOME}/CRP_Solar_Lease_Option_-_Template.docx",
                     f"{HOME}/irr_engine.py"],
}


def _valid_zip(p):
    try:
        with zipfile.ZipFile(p) as z:
            return z.testzip() is None and len(z.namelist()) > 3
    except Exception:
        return False


def _fetch(remote, dest, tries=3):
    url = f"{RAW_BASE}/{remote}"
    last = None
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "crp-bootstrap"})
            with urllib.request.urlopen(req, timeout=60) as r, open(dest, "wb") as f:
                shutil.copyfileobj(r, f)
            # a GitHub 404 body is tiny; treat sub-100b docx/xlsm as a miss
            if dest.endswith((".docx", ".xlsm")) and os.path.getsize(dest) < 100:
                last = "404/stub"; time.sleep(2); continue
            return True
        except Exception as e:
            last = str(e); time.sleep(2)
    return False if last else True


def main():
    print("=" * 66)
    print("  CRP UNIFIED BOOTSTRAP — PPA/Purchase + Lease")
    print("=" * 66)

    stubs, failed = [], []

    for remote, dest in REMOTE_MAP.items():
        ok = _fetch(remote, dest)
        if not ok:
            failed.append(remote); print(f"  ✗ {remote}"); continue
        if dest in BINARY_MIN and (os.path.getsize(dest) < BINARY_MIN[dest] or not _valid_zip(dest)):
            stubs.append(dest); print(f"  ⚠ STUB {os.path.basename(dest)} = {os.path.getsize(dest):,}b")
        else:
            print(f"  ✓ {os.path.basename(dest):<44} <- {remote}")

    # proposal docx: try candidate names
    got_proposal = False
    for cand in PROPOSAL_DOCX_CANDIDATES:
        if _fetch(cand, PROPOSAL_DOCX_DEST):
            if os.path.getsize(PROPOSAL_DOCX_DEST) >= BINARY_MIN[PROPOSAL_DOCX_DEST] and _valid_zip(PROPOSAL_DOCX_DEST):
                print(f"  ✓ {'proposal_template.docx':<44} <- {cand}")
                got_proposal = True
                break
    if not got_proposal:
        stubs.append(PROPOSAL_DOCX_DEST)
        print(f"  ⚠ STUB/MISSING proposal_template.docx (tried: {', '.join(PROPOSAL_DOCX_CANDIDATES)})")

    for dest, alias in ALIASES.items():
        if os.path.exists(dest) and os.path.getsize(dest) > 1000:
            shutil.copy(dest, alias)

    print("-" * 66)
    # per-structure readiness
    def ready(files):
        return all(os.path.exists(f) and (f not in BINARY_MIN or
                   (os.path.getsize(f) >= BINARY_MIN[f] and _valid_zip(f))) for f in files)

    ppa_ok = ready(NEEDS["PPA/Purchase"])
    lease_ok = ready(NEEDS["Lease"])
    print(f"  PPA/Purchase : {'✓ READY' if ppa_ok else '✗ BLOCKED'}")
    print(f"  Lease        : {'✓ READY' if lease_ok else '✗ BLOCKED'}")

    if stubs:
        print("-" * 66)
        for s in set(stubs):
            print(f"  ⚠ needs real binary in repo: {os.path.basename(s)}")
    print("=" * 66)

    sys.exit(0 if (ppa_ok and lease_ok) else 1)


if __name__ == "__main__":
    main()
