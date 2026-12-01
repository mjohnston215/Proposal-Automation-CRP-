"""Build the hub's RANKED data block (JS) from the state workbooks/CSVs.
Usage: python build_ranked_js.py <out.js>   (paths are relative to the repo's prospecting/ folder)"""
import csv, json, math, os, re, sys
from openpyxl import load_workbook
P = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAMP = {"Nearby CRP Projects (10-mi radius)": "nearby-projects",
        "PECO Territory": "pa-util-peco", "PPL Territory": "pa-util-ppl", "Met-Ed Territory": "pa-util-meted",
        "Penelec Territory": "pa-util-penelec", "Penelec Territory (border)": "pa-util-penelec",
        "Penn Power Territory": "pa-util-pennpower", "West Penn Power Territory": "pa-util-westpenn",
        "PSE&G Territory": "nj-util-pseg", "JCP&L Territory": "nj-util-jcpl", "Atlantic City Electric Territory": "nj-util-ace"}
FLAG = re.compile(r"\b(closed|closing|closure|clos(?:e|es) |idled|vacat\w*|was sold|sold (?:to|in)|moved|moving|relocat\w*|bankrupt\w*|demolish\w*|"
                  r"may have left|no longer|leaving|office suite|office/HQ|HQ office|not a plant|leased office|WARN)\b", re.I)
def band(e): return "500+" if e >= 500 else "100–500" if e >= 100 else "25–100"
def num(v):
    try: return float(str(v).replace(",", ""))
    except (TypeError, ValueError): return None
def key(n, a): return (re.sub(r"[^A-Z0-9]", "", (n or "").upper()), re.sub(r"[^A-Z0-9]", "", (a or "").upper())[:12])
def short_note(n):
    n = re.sub(r"\s+", " ", (n or "")).strip()
    return n if len(n) <= 230 else n[:227].rsplit(" ", 1)[0] + "…"
def flag_of(n):
    m = FLAG.search(n or "")
    return 1 if m else 0

out = {}
# ---- PA
wbp = load_workbook(os.path.join(P, "states/PA/PA_Outreach_List_25plus.xlsx"), read_only=True)
ap = list(wbp["All Prospects"].iter_rows(values_only=True)); h = {k: i for i, k in enumerate(ap[0])}
near = {key(r[h["Company / Site"]], r[h["Address"]]): (r[h["Nearest CRP Project"]], r[h["Distance (mi, ZIP centroid)"]], r[h["Record Source"]]) for r in ap[1:]}
camp = {}
for tab in ("Top 500", "Ranks 501-1000"):
    for r in wbp[tab].iter_rows(min_row=2, values_only=True):
        if isinstance(r[0], int): camp[r[0]] = (r[17], r[18])
inputs = [r for f in ("top500_input.csv", "next500_input.csv") for r in csv.DictReader(open(os.path.join(P, "states/PA", f), encoding="utf-8"))]
res = {int(r["rank"]): r for r in csv.DictReader(open(os.path.join(P, "states/PA/sqft_results.csv"), encoding="utf-8"))}
def rows_for(st, inputs, res, campmap, nearmap):
    rows = []
    for r in inputs:
        rk = int(r["Rank"]); e = num(r["Employees"]) or 0; est = num(r["Est. kWh (employees)"]) or 0
        rr = res.get(rk, {}); sq = num(rr.get("building_sqft")); k = num(r.get("kWh / Sq Ft"))
        blended = round(math.sqrt(est * sq * k)) if sq and k and est else round(est)
        util, cname = campmap(rk, r)
        nn, nd, src = nearmap.get(key(r["Company / Site"], r["Address"]), ("", None, ""))
        note = rr.get("note", "")
        rows.append([rk, r["Company / Site"], r.get("Parent Company") or "", r["Address"], r["City"], r["ZIP"],
                     r["Segment"], r["Sub-segment"], band(e), (src or r.get("Record Source") or "").split(" (")[0],
                     round(est), int(sq) if sq else None, rr.get("confidence") or ("" if rk not in res else "Not found"),
                     blended, util or "", CAMP.get(cname, ""), nn or "", nd, flag_of(note), short_note(note),
                     rr.get("source_url", ""), 1 if rk in res else 0])
    return rows
out["PA"] = rows_for("PA", inputs, res, lambda rk, r: camp.get(rk, ("", "")), near)
# ---- NJ
nj = list(csv.DictReader(open(os.path.join(P, "states/NJ/nj_top1000_input.csv"), encoding="utf-8")))
resn = {int(r["rank"]): r for r in csv.DictReader(open(os.path.join(P, "states/NJ/nj_sqft_results.csv"), encoding="utf-8"))}
apn = list(csv.DictReader(open(os.path.join(P, "states/NJ/NJ_all_prospects.csv"), encoding="utf-8")))
nearn = {key(r["Company / Site"], r["Address"]): (r["Nearest CRP Project"], num(r["Distance (mi, ZIP centroid)"]), r["Record Source"]) for r in apn}
out["NJ"] = rows_for("NJ", nj, resn, lambda rk, r: (r["Utility"], r["Campaign"]), nearn)
# ---- other states (no sq ft research yet): utility campaign id from the site's utility, "<st>-util-<slug>"
HUB_STATES = ["NY", "IL", "MD", "MA", "DE", "VA"]   # OH on hold (2026-11-30) — add it here to publish it
def util_camp(st, u): return f"{st.lower()}-util-{re.sub(r'[^a-z0-9]', '', (u or '').lower())}" if u else ""
for st in HUB_STATES:
    f = os.path.join(P, f"states/{st}/{st.lower()}_top1000_input.csv")
    if not os.path.exists(f): print("skip", st, "(no ranked input)"); continue
    rin = list(csv.DictReader(open(f, encoding="utf-8")))
    apx = list(csv.DictReader(open(os.path.join(P, f"states/{st}/{st}_all_prospects.csv"), encoding="utf-8")))
    nearx = {key(r["Company / Site"], r["Address"]): (r["Nearest CRP Project"], num(r["Distance (mi, ZIP centroid)"]), r["Record Source"]) for r in apx}
    rf = os.path.join(P, f"states/{st}/{st.lower()}_sqft_results.csv")   # researched sq ft (blank file / missing = none yet)
    resx = {int(r["rank"]): r for r in csv.DictReader(open(rf, encoding="utf-8"))} if os.path.exists(rf) else {}
    out[st] = rows_for(st, rin, resx, lambda rk, r, st=st: (r["Utility"], ""), nearx)
    ov = json.load(open(os.path.join(P, "hub/verify_overrides.json"), encoding="utf-8")).get(st, {}) if os.path.exists(os.path.join(P, "hub/verify_overrides.json")) else {}
    for row in out[st]:
        if str(row[0]) in ov: row[18] = ov[str(row[0])]   # hand-reviewed 'Verify first' override
        row[15] = util_camp(st, row[14])
        if row[17] is not None and row[17] > 50: row[16], row[17] = "", None   # nearest CRP project only when within 50 mi
# ---- IX / permitting screen (prospecting/ix-screening/out/<st>_ix_compact.json), one map for every published state
IX = {}
for st in out:
    f = os.path.join(P, f"ix-screening/out/{st.lower()}_ix_compact.json")
    if os.path.exists(f): IX.update(json.load(open(f, encoding="utf-8")))
cols = ["rank","nm","parent","addr","city","zip","seg","sub","band","src","kwhEmp","sqft","conf","kwh","util","camp","near","dist","flag","note","url","done"]
missing = {st: sum(1 for x in rows if not x[15]) for st, rows in out.items()}
js = ("/* ---------- RANKED TARGETS — top 1,000 sites per state from OSHA ITA 300A + SBA PPP public records ----------\n"
      "   Built by prospecting/hub/build_ranked_js.py from prospecting/states/<ST>/. Ranked by estimated kWh (employees x DOE IAC/CBECS kWh per employee);\n"
      "   building sq ft from cited research (blank = not found / not yet researched). Each site routes to one campaign (Nearby CRP Projects, else utility). */\n"
      f"const RANKED_ASOF=\"2026-11-30\";\nconst RANKED_COLS={json.dumps(cols)};\nconst RANKED={json.dumps(out, ensure_ascii=False, separators=(',', ':'))};\n"
      f"const IX_ALL={json.dumps(IX, ensure_ascii=False, separators=(',', ':'))};\n")
open(sys.argv[1], "w", encoding="utf-8").write(js)
print({st: len(v) for st, v in out.items()}, "no-campaign:", missing, "researched:", {st: sum(x[21] for x in v) for st, v in out.items()},
      "flagged:", {st: sum(x[18] for x in v) for st, v in out.items()}, f"{len(js)/1e6:.2f} MB")
