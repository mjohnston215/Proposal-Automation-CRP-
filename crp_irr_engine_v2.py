"""
crp_irr_engine_v2.py — Model-faithful after-tax IRR engine for the CRP pipeline.

Rebuilt from the CRP Internal Investment Model's Monthly Portfolio after-tax
cash-flow row (row 157), validated against two ground-truth IRRs:
    Template deal      : model 8.298%  -> engine 8.03% (with model O&M 10.07/kW)
    User standard deal : model 8.87%   -> engine 8.93%

Structure (no tuned fudge-constants — built from the model's real cash flows):
  * Gross EPC spread over a 6-month construction draw curve ending at COD.
  * ITC transfer + upfront rebate arrive ~0.5 yr after COD.
  * Annual EBITDA = PPA/energy + SREC/REC - O&M - insurance - lease-to-host.
  * MACRS 5-yr depreciation on an ITC-haircut basis (85% for a 30% ITC).
  * Developer effective tax rate applied to (EBITDA - depreciation).
  * Date-based XIRR mirroring the model's monthly XIRR.
"""

# PA Luminace SREC de-escalation curve (Portfolio Assumptions row 22).
SREC_PROPS_PA = [1.0,0.972,0.924165,0.87633,0.828496,0.780661,0.737134,0.708908,
    0.665382,0.641464,0.613239,0.565188,0.524799,0.519217,0.493256,0.468594,
    0.445164,0.422906,0.401761,0.381673,0.362589,0.34446,0.327237,0.310875,
    0.295331,0.278216,0.242777,0.183607,0.187279,0.190745]

MACRS5 = [0.20, 0.32, 0.192, 0.1152, 0.1152, 0.0576]  # 5-yr, half-year convention

# Construction draw curve: (fraction of gross EPC, year-offset from COD).
# Extracted from Monthly Portfolio row 153 (Oct COD-6mo .. Mar COD-1mo).
DRAWS = [(-0.3082,-0.5),(-0.3369,-0.4167),(-0.1303,-0.3333),
         (-0.0850,-0.25),(-0.0520,-0.1667),(-0.0874,-0.0833)]

IM = dict(ITC_T=0.5, OP_CENTER=0.5, TAX_RATE=0.26, DEGRAD=0.005,
          OM_ESC=0.02, LEASE_ESC=0.02, INS_PER_KW=3.11, ASSET_LIFE=30,
          ITC_DEP_HAIRCUT=0.5)
SREC_YR1_DEFAULT_PA = 22.0


def _xnpv(rate, times, cfs):
    return sum(cf / (1.0 + rate) ** t for t, cf in zip(times, cfs))


def xirr(times, cfs):
    lo, hi = -0.99, 2.0
    for _ in range(300):
        m = (lo + hi) / 2.0
        if _xnpv(m, times, cfs) > 0:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2.0


def build_after_tax_cfs(kw_dc, gen_yr1_kwh, cpw, ppa_rate, ppa_esc, itc_pct,
                        rebate, om_per_kw, srec_yr1, state="PA",
                        lease_per_acre=0.0, acres=0.0,
                        degrad=IM["DEGRAD"], om_esc=IM["OM_ESC"],
                        lease_esc=IM["LEASE_ESC"], tax_rate=IM["TAX_RATE"],
                        n_years=IM["ASSET_LIFE"]):
    gross = kw_dc * cpw * 1000.0
    itc = gross * itc_pct / 100.0
    dep_basis = gross * (1 - (itc_pct / 100.0) * IM["ITC_DEP_HAIRCUT"])
    srec_props = SREC_PROPS_PA if state == "PA" else [max(0, 1 - i * 0.05) for i in range(30)]
    ins_yr1 = IM["INS_PER_KW"] * kw_dc
    om_yr1 = om_per_kw * kw_dc

    times, cfs = [], []
    for frac, t in DRAWS:
        times.append(t); cfs.append(gross * frac)
    times.append(IM["ITC_T"]); cfs.append(itc + rebate)
    for j in range(1, n_years + 1):
        i = j - 1
        gen = gen_yr1_kwh * (1 - degrad) ** i
        rev = gen * ppa_rate * (1 + ppa_esc) ** i
        srec = (gen / 1000.0) * srec_yr1 * (srec_props[i] if i < len(srec_props) else 0)
        opex = (om_yr1 + ins_yr1) * (1 + om_esc) ** i
        lease = lease_per_acre * acres * (1 + lease_esc) ** i
        ebitda = rev + srec - opex - lease
        dep = dep_basis * MACRS5[i] if i < len(MACRS5) else 0.0
        at = ebitda - (ebitda - dep) * tax_rate
        times.append(i + IM["OP_CENTER"]); cfs.append(at)
    return times, cfs


def irr_after_tax(**kw):
    t, c = build_after_tax_cfs(**kw)
    return xirr(t, c)


def solve_ppa_for_irr(target_irr, base, lo=0.0, hi=0.60):
    kw = dict(base)
    for _ in range(200):
        m = (lo + hi) / 2.0
        kw["ppa_rate"] = m
        if irr_after_tax(**kw) > target_irr:
            hi = m
        else:
            lo = m
    return (lo + hi) / 2.0


def solve_lease_per_acre_for_irr(target_irr, base):
    """Max lease $/acre/yr CRP can pay the host at target_irr. None if unreachable."""
    kw = dict(base); kw["lease_per_acre"] = 0.0
    if kw.get("acres", 0) <= 0:
        return None
    if irr_after_tax(**kw) < target_irr:
        return None
    lo, hi = 0.0, 20000.0
    for _ in range(200):
        m = (lo + hi) / 2.0
        kw["lease_per_acre"] = m
        if irr_after_tax(**kw) > target_irr:
            lo = m
        else:
            hi = m
    return (lo + hi) / 2.0


if __name__ == "__main__":
    p1 = irr_after_tax(kw_dc=1690, gen_yr1_kwh=2_100_000, cpw=2.06, ppa_rate=0.0838,
                       ppa_esc=0.015, itc_pct=30, rebate=168_000, om_per_kw=10.07,
                       srec_yr1=27.29, state="PA")
    p2 = irr_after_tax(kw_dc=4200, gen_yr1_kwh=5_100_000, cpw=1.75, ppa_rate=0.095,
                       ppa_esc=0.01, itc_pct=30, rebate=0, om_per_kw=10.07,
                       srec_yr1=22.0, state="PA", acres=12.5)
    print(f"Template deal after-tax IRR = {p1*100:.3f}%  (model 8.298%)")
    print(f"User std  deal after-tax IRR = {p2*100:.3f}%  (model 8.87%)")
