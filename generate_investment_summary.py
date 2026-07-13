#!/usr/bin/env python3
"""
CRP Investment Committee Summary Generator
==========================================
Reads a CRP Investment Model (.xlsm) live via cached values and produces a
1-page investment-committee summary (.docx). Adapts sections to deal structure
(PPA/Purchase vs Land/Roof Lease).

Requires: openpyxl, docx (npm, via node subprocess). This script extracts the
model data in Python, writes a JSON payload, then invokes a node docx-js build.

Usage:
  python generate_investment_summary.py MODEL.xlsm [--deal lease|ppa] [--market "PA"] [--out summary.docx]
  # --deal auto-detected from model flags if omitted
"""
import sys, os, json, subprocess, argparse, datetime

def load_model(path):
    import openpyxl
    wb = openpyxl.load_workbook(path, data_only=True, keep_vba=True)
    A = wb['Assumptions Summary']
    MP = wb['Monthly Portfolio']

    def a(cell):
        return A[cell].value

    def g(row):  # lifetime total in col G
        return MP.cell(row=row, column=7).value or 0

    def dt(v):
        if isinstance(v, datetime.datetime):
            return v.strftime('%b %Y')
        return str(v) if v is not None else '—'

    def pct(v):
        return f"{v*100:.2f}%" if isinstance(v, (int, float)) else '—'

    def money(v, dec=0):
        if not isinstance(v, (int, float)):
            return '—'
        return f"${v:,.{dec}f}"

    # deal-structure flags
    community = bool(a('E16'))
    btm = bool(a('E14'))
    acres = a('E1')

    d = {
        # returns
        'irr': a('E5'), 'moic': a('E6'), 'payback': a('E7'),
        'cy5': a('E8'), 'cy10': a('E9'),
        # system
        'kw': a('E50'), 'mw': a('E18'), 'inv_mw': a('E19'),
        'ntp': dt(a('E23')), 'cod': dt(a('E24')),
        'life': a('E25'), 'yr1_gen_mwh': a('E28'), 'life_gen_mwh': a('E29'),
        'deg': a('E30'), 'prod_wpw': a('E27'),
        # commercial inputs
        'epc_w': a('E52'), 'ppa_len': a('E53'), 'ppa_rate': a('E54'),
        'ppa_esc': a('E55'), 'rebate': a('E56'),
        'acres': acres, 'per_acre_30': a('E2'),
        # debt
        'dscr': a('E37'), 'debt_rate': a('E38'), 'amort': a('E34'),
        # sale
        'sale_yr': a('E45'), 'sale_yr_num': a('E46'),
        # lifetime financials (Monthly Portfolio col G)
        'life_rev': g(62), 'life_itc': g(66), 'life_rebate': g(67),
        'life_rec': g(73), 'life_opex': g(119), 'life_ins': g(129),
        'life_ebitda': g(132), 'total_capex': abs(g(153)),
        # structure
        'community': community, 'btm': btm,
    }

    # formatting helpers packaged for the payload
    fmt = {
        'irr': pct(d['irr']), 'moic': f"{d['moic']:.2f}x" if d['moic'] else '—',
        'payback': f"{d['payback']:.1f} yrs" if d['payback'] else '—',
        'cy5': pct(d['cy5']), 'cy10': pct(d['cy10']),
        'kw': f"{d['kw']:,.0f} kW-DC", 'mw': f"{d['mw']:.2f} MW",
        'yr1_gen': f"{d['yr1_gen_mwh']:,.0f} MWh", 'life_gen': f"{d['life_gen_mwh']:,.0f} MWh",
        'deg': pct(d['deg']), 'life': f"{d['life']:.0f} yrs",
        'epc_w': money(d['epc_w'], 2) + "/W", 'total_capex': money(d['total_capex']),
        'ppa_rate': f"${d['ppa_rate']:.4f}/kWh" if d['ppa_rate'] else '—',
        'ppa_esc': pct(d['ppa_esc']), 'ppa_len': f"{d['ppa_len']:.0f} yrs" if d['ppa_len'] else '—',
        'rebate': money(d['rebate']), 'acres': f"{d['acres']:.0f}" if d['acres'] else '—',
        'per_acre_30': money(d['per_acre_30']),
        'dscr': f"{d['dscr']:.2f}x" if d['dscr'] else '—',
        'debt_rate': pct(d['debt_rate']), 'amort': f"{d['amort']:.0f} yr" if d['amort'] else '—',
        'ntp': d['ntp'], 'cod': d['cod'], 'sale_yr': f"{d['sale_yr']:.0f}" if d['sale_yr'] else '—',
        'life_rev': money(d['life_rev']), 'life_itc': money(d['life_itc']),
        'life_rebate': money(d['life_rebate']), 'life_rec': money(d['life_rec']),
        'life_opex': money(abs(d['life_opex'])), 'life_ins': money(abs(d['life_ins'])),
        'life_ebitda': money(d['life_ebitda']),
    }
    return d, fmt


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('model')
    ap.add_argument('--deal', choices=['lease', 'ppa'], default=None)
    ap.add_argument('--market', default='Pennsylvania')
    ap.add_argument('--project-name', default=None)
    ap.add_argument('--out', default='CRP_Investment_Summary.docx')
    args = ap.parse_args()

    d, fmt = load_model(args.model)
    deal = args.deal or ('lease' if d['community'] else 'ppa')

    payload = {
        'deal': deal, 'market': args.market,
        'project_name': args.project_name or 'CRP Solar Project',
        'generated': datetime.date.today().strftime('%B %d, %Y'),
        'd': d, 'f': fmt, 'out': os.path.abspath(args.out),
    }
    with open('/tmp/summary_payload.json', 'w') as fh:
        json.dump(payload, fh)

    r = subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        'build_summary.js'), '/tmp/summary_payload.json'],
                       capture_output=True, text=True)
    if r.returncode != 0:
        print("BUILD ERROR:\n", r.stdout, r.stderr)
        sys.exit(1)
    print(r.stdout.strip())
    print(f"✓ Generated: {payload['out']}")


if __name__ == '__main__':
    main()
