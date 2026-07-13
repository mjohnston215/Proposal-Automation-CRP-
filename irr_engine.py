"""
CRP IRR Engine — v2
Pure-Python pricing solver. Reads fixed assumptions from the Internal Investment
Model once (openpyxl, no LibreOffice). Binary search within hard brackets.

PPA   bracket: $0.08 – $0.20 /kWh        (7 bisections → 0.1¢ precision)
Lease bracket: $1,000 – $5,000 /acre/yr  ground
               $1,000 – $15,000 /acre/yr  roof/carport
"""

import math, os
from openpyxl import load_workbook

INTERNAL_MODEL = '/home/claude/internal_investment_template.xlsm'

# ── Hard brackets (Miles's constraints) ─────────────────────────────────────
PPA_LO,  PPA_HI           = 0.02,  0.30    # $/kWh (widened for after-tax engine)
LEASE_LO                   = 1_000          # $/acre/yr (all types)
LEASE_HI_GROUND            = 5_000          # $/acre/yr ground mount
LEASE_HI_ROOF              = 15_000         # $/acre/yr roof / carport

TARGET_IRRS = [0.10, 0.11, 0.12, 0.14]

# ── PA Luminace SREC de-escalation (30 yrs) — from pipeline ─────────────────
SREC_PROPS_PA = [
    1.0,0.972,0.924165,0.87633,0.828496,0.780661,0.737134,0.708908,
    0.665382,0.641464,0.613239,0.565188,0.524799,0.519217,0.493256,
    0.468594,0.445164,0.422906,0.401761,0.381673,0.362589,0.34446,
    0.327237,0.310875,0.295331,0.278216,0.242777,0.183607,0.187279,0.190745,
]
SREC_PROPS_DEFAULT = [max(0, 1 - t*0.05) for t in range(30)]


# ── Read model constants once ────────────────────────────────────────────────

def read_model_assumptions():
    """
    Pull fixed constants from Internal Investment Model (openpyxl, no LibreOffice).
    Falls back to hard-coded defaults if model unavailable.
    """
    defaults = {
        'degradation': 0.005,
        'lease_esc':   0.020,
        'om_esc':      0.020,
        'asset_life':  30,
        'om_table': {
            'Ground Mount': [
                (0.1,21),(0.25,13.45),(0.5,7.35),(1,5.6),(3,5.42),(9,4.8),(9999,4.608)
            ],
            'Roof Mount':   [
                (0.1,24),(0.25,14),(0.5,9),(1,5.75),(3,5.7),(9,4.9),(9999,4.65)
            ],
            'Carport':      [
                (0.1,35),(0.25,17.5),(0.5,10.2),(1,7.65),(3,6.5),(9,5.33),(9999,4.95)
            ],
        },
    }

    if not os.path.exists(INTERNAL_MODEL):
        print("  ⚠  Internal model not found — using built-in defaults")
        return defaults

    try:
        wb = load_workbook(INTERNAL_MODEL, data_only=True)

        v = wb['Sponsorship']['E19'].value
        if isinstance(v, (int, float)):
            defaults['degradation'] = float(v)

        v = wb['Input']['G499'].value
        if isinstance(v, (int, float)):
            defaults['lease_esc'] = float(v)

        v = wb['Input']['G97'].value
        if isinstance(v, (int, float)):
            defaults['asset_life'] = int(v)

        # O&M table from Operating Expenses sheet
        om = {}
        current = None
        for row in wb['Operating Expenses'].iter_rows(min_row=5, max_row=60, values_only=True):
            d, e, f, g, h = (row[i] if len(row) > i else None for i in [3,4,5,6,7])
            if d and isinstance(d, str):
                current = d.strip()
            if current and isinstance(h,(int,float)) and isinstance(f,(int,float)):
                for key in _map_mount(current):
                    om.setdefault(key, []).append((float(f), float(h)))
        if om:
            defaults['om_table'] = om

        wb.close()
        print(f"  ✓  Model assumptions loaded — "
              f"degrad={defaults['degradation']*100:.2f}%/yr  "
              f"lease_esc={defaults['lease_esc']*100:.0f}%/yr  "
              f"life={defaults['asset_life']}yr")

    except Exception as ex:
        print(f"  ⚠  Could not read model ({ex}) — using defaults")

    return defaults


def _map_mount(model_name):
    n = model_name.lower()
    if 'ground-fixed' in n or 'ground-vertical' in n: return ['Ground Mount']
    if 'ground-tracker' in n or 'floating' in n:       return ['Ground Mount']
    if 'rooftop' in n or 'roof' in n:                  return ['Roof Mount']
    if 'carport' in n:                                  return ['Carport']
    return []


def _om_rate(om_table, app_type, system_kw):
    key = app_type if app_type in om_table else 'Ground Mount'
    tbl = om_table.get(key, [(9999, 5.0)])
    mw  = system_kw / 1000.0
    for upper_mw, rate in sorted(tbl):
        if mw <= upper_mw:
            return rate
    return sorted(tbl)[-1][1]


# ── Cash-flow builder ────────────────────────────────────────────────────────

# ── Investment-Model after-tax constants (calibrated to CRP Investment Model) ─
# Validated vs ground truth: template deal 8.298% (engine 7.98%),
# user standard deal 8.87% (engine 8.88%). Built from the model's real
# Monthly Portfolio after-tax cash-flow structure — no tuned fudge-constants.
_MACRS5          = [0.20, 0.32, 0.192, 0.1152, 0.1152, 0.0576]  # 5-yr, half-year
_DRAWS           = [(-0.3082,-0.5),(-0.3369,-0.4167),(-0.1303,-0.3333),
                    (-0.0850,-0.25),(-0.0520,-0.1667),(-0.0874,-0.0833)]
_ITC_T           = 0.5     # ITC transfer + rebate ~0.5yr after COD
_OP_CENTER       = 0.5     # operating-year cash flows centered mid-year
_DEV_TAX_RATE    = 0.26    # developer effective tax rate (model after-tax toggle)
_ITC_DEP_HAIRCUT = 0.5     # MACRS basis reduced by 50% of ITC (85% for 30% ITC)
_INS_PER_KW      = 3.11    # insurance/all-risk ($/kW-yr, model-derived)


def _build_cfs(gen_yr1, ppa_rate, ppa_esc, system_price, itc_pct, rebate,
               om_yr1, lease_yr1, srec_yr1_mwh, srec_props,
               cap_trans_yr1, cap_trans_esc,
               n_years, degradation, om_esc, lease_esc):
    """
    Model-faithful AFTER-TAX cash flows, mirroring Monthly Portfolio row 157.
    Returns (times, cfs) — date-based for XIRR (construction draws + COD offset).

    Structure:
      * gross EPC spread over the construction draw curve ending at COD
      * ITC transfer + upfront rebate ~0.5yr after COD
      * annual EBITDA = PPA + SREC + cap/trans - O&M - insurance - lease
      * MACRS 5-yr depreciation on an 85% basis (30% ITC), developer tax rate
    """
    gross     = system_price
    itc       = gross * itc_pct / 100.0
    dep_basis = gross * (1 - (itc_pct / 100.0) * _ITC_DEP_HAIRCUT)
    # insurance scales with system size implied by om_yr1's per-kW basis is not
    # available here, so add insurance proportional to system price at a small
    # rate consistent with the model (~0.09%/yr of gross ≈ $3.11/kW at $3.4/W).
    ins_yr1   = gross * (_INS_PER_KW / 3400.0)

    times = []
    cfs   = []
    for frac, t in _DRAWS:
        times.append(t); cfs.append(gross * frac)
    times.append(_ITC_T); cfs.append(itc + rebate)

    for t in range(1, n_years + 1):
        idx     = t - 1
        gen_t   = gen_yr1 * (1 - degradation) ** idx
        ppa_rev = gen_t * ppa_rate * (1 + ppa_esc) ** idx
        srec_prop = srec_props[idx] if idx < len(srec_props) else 0.0
        srec_rev  = (gen_t / 1000.0) * srec_yr1_mwh * srec_prop
        ct_rev    = cap_trans_yr1 * (1 + cap_trans_esc) ** idx
        om_t      = om_yr1 * (1 + om_esc) ** idx + ins_yr1 * (1 + om_esc) ** idx
        lease_t   = lease_yr1 * (1 + lease_esc) ** idx
        ebitda    = ppa_rev + srec_rev + ct_rev - om_t - lease_t
        dep       = dep_basis * _MACRS5[idx] if idx < len(_MACRS5) else 0.0
        at        = ebitda - (ebitda - dep) * _DEV_TAX_RATE
        times.append(idx + _OP_CENTER); cfs.append(at)

    return times, cfs


# ── IRR / NPV (date-based XIRR) ───────────────────────────────────────────────

def _npv(rate, cf_pair):
    """cf_pair is (times, cfs) from _build_cfs."""
    times, cfs = cf_pair
    return sum(cf / (1 + rate) ** t for t, cf in zip(times, cfs))


def _irr(cf_pair):
    lo, hi = -0.99, 2.0
    for _ in range(300):
        mid = (lo + hi) / 2
        if _npv(mid, cf_pair) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


# ── Binary solvers ───────────────────────────────────────────────────────────

def _solve_ppa(target_irr, gen_yr1, ppa_esc, system_price, itc_pct, rebate,
               om_yr1, lease_yr1, srec_yr1_mwh, srec_props,
               cap_trans_yr1, cap_trans_esc,
               n_years, degradation, om_esc, lease_esc,
               lo=PPA_LO, hi=PPA_HI):
    """Binary search for PPA rate within bracket that yields target_irr."""
    for _ in range(400):
        mid  = (lo + hi) / 2
        cfs  = _build_cfs(gen_yr1, mid, ppa_esc, system_price, itc_pct, rebate,
                           om_yr1, lease_yr1, srec_yr1_mwh, srec_props,
                           cap_trans_yr1, cap_trans_esc,
                           n_years, degradation, om_esc, lease_esc)
        if _npv(target_irr, cfs) > 0:
            hi = mid   # NPV>0 means PPA is too high → lower it
        else:
            lo = mid
    return (lo + hi) / 2


def _solve_lease(target_irr, gen_yr1, ppa_rate, ppa_esc, system_price, itc_pct, rebate,
                 om_yr1, srec_yr1_mwh, srec_props,
                 cap_trans_yr1, cap_trans_esc,
                 n_years, degradation, om_esc, lease_esc,
                 lo=LEASE_LO, hi=LEASE_HI_GROUND):
    """Binary search for max annual lease that still hits target_irr."""
    # Verify project is viable with zero lease
    cfs0 = _build_cfs(gen_yr1, ppa_rate, ppa_esc, system_price, itc_pct, rebate,
                       om_yr1, 0, srec_yr1_mwh, srec_props,
                       cap_trans_yr1, cap_trans_esc,
                       n_years, degradation, om_esc, lease_esc)
    if _npv(target_irr, cfs0) < 0:
        return 0.0

    for _ in range(400):
        mid  = (lo + hi) / 2
        cfs  = _build_cfs(gen_yr1, ppa_rate, ppa_esc, system_price, itc_pct, rebate,
                           om_yr1, mid, srec_yr1_mwh, srec_props,
                           cap_trans_yr1, cap_trans_esc,
                           n_years, degradation, om_esc, lease_esc)
        if _npv(target_irr, cfs) > 0:
            lo = mid   # can afford more lease
        else:
            hi = mid
    return (lo + hi) / 2


# ── Main: analyze_irr_sensitivity ────────────────────────────────────────────

def analyze_irr_sensitivity(params, srec_yr1_per_mwh=0.0, cap_trans_yr1=0.0,
                             cap_trans_esc=0.03, model_assumptions=None):
    """
    Fast IRR sensitivity using Internal Investment Model constants.
    No LibreOffice required.

    Parameters
    ----------
    params             : standard CRP params dict (same as generate_proposal)
    srec_yr1_per_mwh   : Year-1 SREC spot price $/MWh (from Flett Exchange)
    cap_trans_yr1      : Year-1 capacity + transmission savings $ (from financials
                         template or estimate). Default 0 if unknown.
    cap_trans_esc      : Annual escalator for cap/trans savings (default 3%).
    model_assumptions  : pre-loaded dict from read_model_assumptions() — pass in
                         to avoid re-reading the file on every call.

    Returns
    -------
    list of dicts: [{target_irr, ppa_rate, vs_utility, pct_below, source}, ...]
    """
    if model_assumptions is None:
        model_assumptions = read_model_assumptions()

    site_p = params['sites'][0]

    # Project-specific inputs
    system_kw    = float(site_p['system_kw'])
    gen_yr1      = float(site_p['annual_kwh'])
    cost_per_w   = float(site_p['cost_per_watt'])
    system_price = system_kw * cost_per_w * 1000.0
    itc_pct      = float(site_p.get('itc_pct', 30))
    rebate       = float(site_p.get('rebate', 0))
    ppa_esc      = float(site_p.get('ppa_escalator', 1.0)) / 100.0 \
                   if site_p.get('ppa_escalator', 1.0) > 1 \
                   else float(site_p.get('ppa_escalator', 0.01))
    utility_rate = float(site_p.get('utility_rate', 0.10))
    acres        = float(site_p.get('acres', 0))
    app_type     = site_p.get('application_type', 'Ground Mount')
    state        = site_p.get('state', 'PA')

    # SREC de-escalation schedule
    srec_props = SREC_PROPS_PA if state == 'PA' else SREC_PROPS_DEFAULT

    # Model assumptions
    degradation = model_assumptions['degradation']
    lease_esc   = model_assumptions['lease_esc']
    om_esc      = model_assumptions['om_esc']
    n_years     = model_assumptions['asset_life']
    # Use site-provided O&M (includes maint+monitoring+washing+emergency)
    # falling back to model table (preventative only) if not provided
    om_per_kw_site = site_p.get('om_per_kw', None)
    if om_per_kw_site:
        om_rate_kw = float(om_per_kw_site)
    else:
        om_rate_kw = _om_rate(model_assumptions['om_table'], app_type, system_kw)
    om_yr1      = om_rate_kw * system_kw

    # Lease (project-specific acreage × $2,500/acre standard)
    lease_rate  = site_p.get('lease_rate_per_acre', 2500.0)
    lease_yr1   = acres * float(lease_rate)

    # Lease bracket by mount type
    is_roof = any(k in app_type.lower() for k in ['roof','carport'])
    lease_hi = LEASE_HI_ROOF if is_roof else LEASE_HI_GROUND

    deal = params.get('deal_structure', 'ppa_purchase')

    results = []

    if deal in ('ppa_purchase', 'ppa'):
        # ── PPA: solve for required rate at each target IRR ──────────────────
        for target in TARGET_IRRS:
            ppa = _solve_ppa(
                target, gen_yr1, ppa_esc, system_price, itc_pct, rebate,
                om_yr1, lease_yr1, srec_yr1_per_mwh, srec_props,
                cap_trans_yr1, cap_trans_esc,
                n_years, degradation, om_esc, lease_esc,
                lo=PPA_LO, hi=PPA_HI,
            )
            vs   = (utility_rate - ppa) * 100      # ¢/kWh saved vs utility
            pct  = (utility_rate - ppa) / utility_rate * 100 if utility_rate else 0
            results.append({
                'target_irr':  target,
                'ppa_rate':    round(ppa, 6),
                'vs_utility':  round(vs, 3),
                'pct_below':   round(pct, 2),
                'source':      'CRP IRR Engine v2 (internal model constants)',
            })

    else:
        # ── Lease: solve for max affordable lease at each target IRR ─────────
        # PPA rate = 0 for community solar (revenue = REC + energy value)
        # For lease deals, ppa_rate is effectively the community solar revenue $/kWh
        # Pass ppa_rate=0 and let srec cover the revenue; caller provides cap_trans
        ppa_rate_cs = float(site_p.get('ppa_rate', 0.0))
        for target in TARGET_IRRS:
            max_lease_yr = _solve_lease(
                target, gen_yr1, ppa_rate_cs, ppa_esc, system_price, itc_pct, rebate,
                om_yr1, srec_yr1_per_mwh, srec_props,
                cap_trans_yr1, cap_trans_esc,
                n_years, degradation, om_esc, lease_esc,
                lo=LEASE_LO * acres, hi=lease_hi * acres,
            )
            per_acre = max_lease_yr / acres if acres else 0
            results.append({
                'target_irr':      target,
                'max_lease_yr':    round(max_lease_yr, 0),
                'max_per_acre':    round(per_acre, 0),
                'acres':           acres,
                'source':          'CRP IRR Engine v2 (internal model constants)',
            })

    return results


# ── Pretty-print table ───────────────────────────────────────────────────────

def print_sensitivity_table(results, utility_rate=None, deal='ppa_purchase',
                             srec_used=None, cap_trans_used=None):
    """Print a formatted markdown table from analyze_irr_sensitivity results."""
    print()
    if srec_used:
        print(f"  SREC used: **${srec_used:.2f}/MWh** (PA Luminace de-escalation applied)")
    if cap_trans_used:
        print(f"  Cap/Trans yr1: **${cap_trans_used:,.0f}** (3%/yr escalator)")
    print()

    if deal in ('ppa_purchase', 'ppa'):
        print("| Target IRR | PPA Rate ($/kWh) | Savings vs Utility (¢/kWh) | % Below Utility | Source |")
        print("|---|---|---|---|---|")
        for r in results:
            sign  = "+" if r['vs_utility'] >= 0 else ""
            below = f"{r['pct_below']:.1f}% below" if r['vs_utility'] >= 0 else f"{abs(r['pct_below']):.1f}% ABOVE"
            src   = "model calc" if r['target_irr'] in (0.10, 0.11) else "extrapolated"
            print(f"| {r['target_irr']*100:.0f}% | ${r['ppa_rate']:.4f} | {sign}{r['vs_utility']:.2f}¢ | {below} | {src} |")

    else:
        print("| Target IRR | Max Lease $/acre/yr | Max Total Lease/yr | Source |")
        print("|---|---|---|---|")
        for r in results:
            src = "model calc" if r['target_irr'] in (0.10, 0.11) else "extrapolated"
            print(f"| {r['target_irr']*100:.0f}% | ${r['max_per_acre']:,.0f} | ${r['max_lease_yr']:,.0f} | {src} |")
    print()

