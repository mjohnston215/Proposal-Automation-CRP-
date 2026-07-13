#!/usr/bin/env python3
"""
crp_setup.py — One-shot session bootstrap for the CRP Pricing & Proposal pipeline.

Run this FIRST in any session before opening the tool or running the pipeline.
It resolves the mismatch between how project files are NAMED and where the
pipeline HARDCODES its paths, so no manual renaming is ever needed again.

    python3 crp_setup.py

It is idempotent and safe to re-run. It prints a clear READY / BLOCKED report.
"""
import os, shutil, sys, zipfile

PROJECT = "/mnt/project"
HOME    = "/home/claude"

# Map: pipeline-expected path  <-  list of acceptable project source basenames
# (first existing match wins). Pipeline hardcodes the destination names.
FILE_MAP = {
    # destination (what the pipeline opens)          : source candidates in /mnt/project
    f"{HOME}/proposal_template.docx"                 : ["proposal_template_FINAL.docx",
                                                        "proposal_template_FINAL_18.docx",
                                                        "proposal_template.docx"],
    f"{HOME}/financials_template.xlsm"               : ["CRP_Solar_Project_Financials__Template.xlsm",
                                                        "financials_template.xlsm"],
    f"{HOME}/internal_investment_template.xlsm"      : ["CRP_Investment_Model__Template.xlsm",
                                                        "internal_investment_template.xlsm"],
    f"{HOME}/investment_model_template.xlsm"         : ["CRP_Investment_Model__Template.xlsm",
                                                        "investment_model_template.xlsm"],
    f"{HOME}/crp_pipeline.py"                        : ["crp_pipeline.py"],
    f"{HOME}/irr_engine.py"                          : ["irr_engine.py"],
    f"{HOME}/crp_irr_engine_v2.py"                   : ["crp_irr_engine_v2.py"],
    f"{HOME}/Pricing___Proposal___Coral_Reef_Partners.html":
                                                       ["Pricing___Proposal___Coral_Reef_Partners.html",
                                                        "pricing_proposal_ui.html"],
}

# Files that MUST be real binaries (not text stubs). (min_bytes, kind)
BINARY_MIN = {
    f"{HOME}/proposal_template.docx"            : 1_000_000,   # real ~8MB; stub is ~16KB
    f"{HOME}/financials_template.xlsm"          : 100_000,
    f"{HOME}/internal_investment_template.xlsm" : 5_000_000,   # real ~16MB
    f"{HOME}/investment_model_template.xlsm"    : 5_000_000,
}

def _is_valid_zip(path):
    try:
        with zipfile.ZipFile(path) as z:
            return z.testzip() is None and len(z.namelist()) > 3
    except Exception:
        return False

def resolve():
    placed, missing, stubs = [], [], []
    for dest, sources in FILE_MAP.items():
        # If a good copy is already at dest, keep it.
        if os.path.exists(dest) and os.path.getsize(dest) > 0:
            src_used = "(already present)"
        else:
            src_used = None
            for s in sources:
                sp = os.path.join(PROJECT, s)
                if os.path.exists(sp):
                    shutil.copy(sp, dest)
                    src_used = s
                    break
            if src_used is None:
                missing.append((dest, sources))
                continue

        # Binary integrity check
        if dest in BINARY_MIN:
            size = os.path.getsize(dest)
            ok_zip = _is_valid_zip(dest) if dest.endswith((".docx", ".xlsm", ".xlsx")) else True
            if size < BINARY_MIN[dest] or not ok_zip:
                stubs.append((dest, size))
        placed.append((dest, src_used))
    return placed, missing, stubs

def main():
    placed, missing, stubs = resolve()

    print("=" * 64)
    print("  CRP PIPELINE — SESSION SETUP")
    print("=" * 64)
    for dest, src in placed:
        print(f"  ✓ {os.path.basename(dest):<48} <- {src}")
    for dest, _ in missing:
        print(f"  ✗ MISSING: {os.path.basename(dest)}")
    for dest, size in stubs:
        print(f"  ⚠ STUB (needs real binary): {os.path.basename(dest)} = {size:,} bytes")

    blocked = bool(stubs) or any(
        d.endswith((".py", ".html", ".xlsm")) for d, _ in missing
    )
    print("-" * 64)
    if stubs:
        print("  ⚠ proposal_template.docx (or a template) is a TEXT STUB, not the")
        print("    real binary. IRR analysis will still run, but FULL proposal")
        print("    generation is blocked until the real ~8MB .docx is uploaded")
        print("    directly into the chat (project storage keeps corrupting it to")
        print("    a ~16KB stub). Everything else is ready.")
    if blocked and not stubs:
        print("  ✗ Setup incomplete — see MISSING items above.")
    if not blocked:
        print("  ✓ READY — all files placed and verified. Run the pipeline.")
    print("=" * 64)
    # Non-zero exit only if core code/data missing (not merely the docx stub),
    # so IRR-only workflows aren't blocked by the docx.
    core_missing = any(
        d.endswith((".py", ".html")) or "investment_model" in d or "internal_investment" in d
        for d, _ in missing
    )
    sys.exit(1 if core_missing else 0)

if __name__ == "__main__":
    main()
