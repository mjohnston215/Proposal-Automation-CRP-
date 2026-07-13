"""
CRP Solar Proposal Pipeline — v8

Multi-site support: one Excel run per site, outputs assembled into one proposal.
Template structure (from draft 7/14):
  - Table 1: Cover table (company + sites)
  - Table 2: Exec summary specs (one combined table for all sites)
  - Tables 3,4,...: One System Purchase table per site
  - Tables after: One PPA table per site
  - Tables at end: 30-yr detail tables

Placeholders in template:
  ___POC___, ___COMPANY___, ABBREVIATION, [Project Title]
  ___KW___, ___PRICE___, ___CPW___, ___KWH___, ___APP_TYPE___, ___INSTALL_DATE___
  ___SECTION_20_S1___, ___SECTION_21_S1___, ___SECTION_30_S2___, etc.
  $ (bare), Years, %  (in purchase tables)
  (empty) value cells in PPA tables
"""

import os, re, shutil, subprocess, json, math
from datetime import date, timedelta
from dateutil.relativedelta import relativedelta
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.ticker as mticker
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

NAVY = '#1B3A5C'; TEAL = '#2E8B8B'; GREEN = '#2A7A3B'; ORANGE = '#D4622A'
RECALC = '/mnt/skills/public/xlsx/scripts/recalc.py'
TEMPLATE = '/home/claude/proposal_template.docx'
FINANCIALS_TEMPLATE = '/home/claude/financials_template.xlsm'


# ── Formatting ────────────────────────────────────────────────────────────
def fd(n, dec=0):
    try:
        n = float(n)
        if math.isnan(n) or math.isinf(n): return '—'
        return f'${round(n):,}' if dec == 0 else f'${n:,.{dec}f}'
    except: return '—'

def fc(n):
    try:
        n = float(n)
        return f'${n:.4f}/kWh' if not (math.isnan(n) or math.isinf(n)) else '—'
    except: return '—'

def fp(n):
    try:
        n = float(n)
        return f'{n*100:.1f}%' if not (math.isnan(n) or math.isinf(n)) else 'N/A'
    except: return 'N/A'

def fyr(n):
    try:
        n = float(n)
        return f'{n:.1f} yrs' if not (math.isnan(n) or math.isinf(n)) else '—'
    except: return '—'

def safe(v, fallback=0.0):
    if v is None or str(v) in ['#N/A','#NUM!','#VALUE!','#REF!','#DIV/0!','']: return fallback
    try:
        f = float(str(v).replace(',',''))
        return fallback if (math.isnan(f) or math.isinf(f)) else f
    except: return fallback

def default_install_date():
    """12 months from today, formatted as 'Q? YYYY'."""
    target = date.today() + relativedelta(months=12)
    q = (target.month - 1) // 3 + 1
    return f'Q{q} {target.year}'


# ═══════════════════════════════════════════════════════════════════════════
# STEP 1: WRITE INPUTS + RECALCULATE FOR ONE SITE
# ═══════════════════════════════════════════════════════════════════════════

def run_site_model(site_params, out_xl_path):
    """
    Write inputs for one site to Excel, recalculate, return outputs.
    site_params: dict with all project + customer fields for this site.
    """
    shutil.copy(FINANCIALS_TEMPLATE, out_xl_path)
    wb = load_workbook(out_xl_path, keep_vba=False)

    p = site_params
    is_pa     = 1 if p.get('state', 'PA') == 'PA' else 0
    cap_trans = p.get('include_cap_trans', False)
    cap_tag   = p.get('capacity_tag', 0) if cap_trans else 0

    # Input (System Purchase)
    ws = wb['Input (Purchase)']
    ws['B7']  = p.get('utility_company', '')
    ws['B8']  = p['system_kw']
    ws['B9']  = p['annual_kwh']
    ws['B19'] = p.get('client_tax_rate', 0.26)
    ws['B20'] = p['utility_rate']
    ws['B22'] = p['utility_escalator'] / 100
    ws['B25'] = is_pa
    ws['B27'] = 0 if is_pa else p.get('srec_yr1_non_pa', 50)
    ws['B29'] = 15 if is_pa else p.get('srec_years_non_pa', 10)
    ws['B37'] = p.get('cash_grants', 0)
    ws['B38'] = p.get('rebate', 0) + p.get('other_incentives', 0)
    ws['D6']  = 1 if cap_trans else 0
    ws['H10'] = p.get('bonus_dep_pct', 40) / 100
    ws['H13'] = p.get('itc_pct', 30) / 100
    ws['H35'] = p.get('om_per_kw', 10.0)
    ws['H38'] = p['cost_per_watt']
    trans_tag = p.get('transmission_tag', cap_tag) if cap_trans else 0
    ws['B47'] = cap_tag     # MetEd/Penelec capacity tag
    ws['B48'] = trans_tag   # MetEd/Penelec transmission tag
    ws['B51'] = cap_tag;  ws['B52'] = trans_tag   # PPL
    ws['B55'] = cap_tag;  ws['B56'] = trans_tag   # PECO

    # Input (PPA)
    ws2 = wb['Input (PPA)']
    ws2['D10'] = p['ppa_rate']
    ws2['D11'] = p['ppa_escalator'] / 100
    ws2['D12'] = p.get('ppa_term', 25)
    ws2['B14'] = p['annual_consumption']
    ws2['B20'] = p['utility_rate']
    ws2['B22'] = p['utility_escalator'] / 100
    ws2['B26'] = is_pa
    ws2['B28'] = p.get('srec_yr1_non_pa', 50) if not is_pa else 1
    ws2['B29'] = p.get('srec_years_non_pa', 10)
    ws2['H12'] = p.get('itc_pct', 30) / 100
    ws2['H20'] = p['cost_per_watt']
    ws2['D33'] = 1 if cap_trans else 0
    ws2['B47'] = cap_tag
    ws2['B48'] = p.get('transmission_tag', cap_tag) if cap_trans else 0

    wb.save(out_xl_path); wb.close()

    # Recalculate
    r = subprocess.run(['python3', RECALC, out_xl_path, '250'], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout)
        print(f'    ✓ Recalculated ({d.get("total_formulas",0):,} formulas)')
    except: print('    ✓ Recalculation complete')

    # Read outputs
    return read_site_outputs(out_xl_path, p)


def read_site_outputs(xl_path, p):
    """Read computed outputs from recalculated Excel for one site."""
    wb = load_workbook(xl_path, data_only=True)
    cap_trans = p.get('include_cap_trans', False)

    if cap_trans:
        ws_p = wb['Summary (Purchase, Cap & Trans)']
        pur = {
            'system_kw':     safe(ws_p['E74'].value),
            'system_price':  safe(ws_p['E75'].value),
            'cpw':           safe(ws_p['G75'].value),
            'yr1_gen':       safe(ws_p['E76'].value),
            'itc_value':     safe(ws_p['E78'].value),
            'bonus_dep':     safe(ws_p['E79'].value),
            'cash_grants':   safe(ws_p['E81'].value),
            'rebate':        safe(ws_p['E80'].value),
            'net_cost':      safe(ws_p['E82'].value),
            'yr1_elec_sav':  safe(ws_p['E84'].value),
            'yr1_util_rate': safe(ws_p['G84'].value),
            'yr2_cap_trans': safe(ws_p['E86'].value),
            'yr1_srec':      safe(ws_p['E87'].value),
            'irr':           safe(ws_p['E89'].value, float('nan')),
            'payback':       safe(ws_p['E90'].value),
            'energy_sav_30': safe(ws_p['E92'].value),
            'srec_30':       safe(ws_p['E93'].value),
            'net_benefit':   safe(ws_p['E103'].value),
            'util_30yr':     safe(ws_p['E101'].value),
        }
        # LCOE from total om / total gen
        pur_ann = []
        for i in range(30):
            col = get_column_letter(6 + i)
            pur_ann.append({
                'yr': i+1,
                'gen':       safe(ws_p[f'{col}7'].value),
                'srec':      safe(ws_p[f'{col}23'].value),
                'avoided':   safe(ws_p[f'{col}24'].value),
                'cap_sav':   safe(ws_p[f'{col}25'].value, 0.0),
                'trans_sav': safe(ws_p[f'{col}26'].value, 0.0),
                'total_cos': safe(ws_p[f'{col}38'].value),
                'net_cf':    safe(ws_p[f'{col}63'].value),
                'cumul':     safe(ws_p[f'{col}64'].value),
            })
        pur['annual'] = pur_ann
        total_om  = sum(a['total_cos'] for a in pur_ann)
        total_gen = sum(a['gen'] for a in pur_ann)
        pur['lcoe'] = total_om / total_gen if total_gen > 0 else 0
    else:
        ws_p = wb[' Summary (Purchase)']
        pur = {
            'system_kw':     safe(ws_p['H91'].value),
            'system_price':  safe(ws_p['H92'].value),
            'cpw':           safe(ws_p['H93'].value),
            'yr1_gen':       safe(ws_p['H94'].value),
            'itc_value':     safe(ws_p['H96'].value),
            'bonus_dep':     safe(ws_p['H97'].value),
            'cash_grants':   safe(ws_p['H98'].value),
            'rebate':        safe(ws_p['H99'].value),
            'net_cost':      safe(ws_p['H101'].value),
            'yr1_elec_sav':  safe(ws_p['H103'].value),
            'yr1_util_rate': safe(ws_p['J103'].value),
            'yr2_cap_trans': 0,
            'yr1_srec':      safe(ws_p['H104'].value),
            'irr':           safe(ws_p['J107'].value, float('nan')),
            'payback':       safe(ws_p['H108'].value),
            'lcoe':          safe(ws_p['H109'].value),
            'energy_sav_30': safe(ws_p['H111'].value),
            'srec_30':       safe(ws_p['H112'].value),
            'net_benefit':   safe(ws_p['H114'].value),
            'util_30yr':     safe(ws_p['H121'].value),
        }
        pur_ann = []
        for i in range(30):
            col = get_column_letter(9 + i)
            pur_ann.append({
                'yr': i+1,
                'gen':       safe(ws_p[f'{col}8'].value),
                'srec':      safe(ws_p[f'{col}40'].value),
                'avoided':   safe(ws_p[f'{col}41'].value),
                'cap_sav':   0.0, 'trans_sav': 0.0,
                'total_cos': safe(ws_p[f'{col}53'].value),
                'net_cf':    safe(ws_p[f'{col}78'].value),
                'cumul':     safe(ws_p[f'{col}79'].value),
            })
        pur['annual'] = pur_ann

    ws_ppa = wb['Summary Cash Flow (PPA)']
    ppa = {
        'util_rate':      safe(ws_ppa['F52'].value),
        'ppa_rate_yr1':   safe(ws_ppa['F53'].value),
        'ppa_escalator':  safe(ws_ppa['B12'].value),
        'yr1_supply_sav': safe(ws_ppa['F55'].value),
        'avg_cap_trans':  safe(ws_ppa['F56'].value),
        'total_30yr_sav': safe(ws_ppa['F57'].value),
        'util_30yr':      safe(ws_ppa['F63'].value),
        'net_benefit_ppa':safe(ws_ppa['E45'].value),
        'annual_consumption': safe(ws_ppa['E72'].value),
        'lcoe':           safe(ws_ppa['F53'].value),  # LCOE = PPA rate for customer
    }
    ppa_ann = []
    for i in range(30):
        col = get_column_letter(6 + i)
        util_no_solar = safe(ws_ppa[f'{col}22'].value)
        ppa_cost      = safe(ws_ppa[f'{col}27'].value)
        cap_trans     = safe(ws_ppa[f'{col}28'].value, 0.0)
        ppa_ann.append({
            'yr': i+1,
            'gen':          safe(ws_ppa[f'{col}14'].value),
            'ppa_rate':     safe(ws_ppa[f'{col}15'].value),
            'util_rate':    safe(ws_ppa[f'{col}21'].value),
            'ppa_cost':     ppa_cost,
            'util_no_solar':util_no_solar,
            'supply_sav':   util_no_solar - ppa_cost,  # pure supply savings
            'cap_trans':    cap_trans,
            'cumul':        safe(ws_ppa[f'{col}46'].value),
        })
    ppa['annual'] = ppa_ann
    ppa['yr2_cap_trans'] = ppa_ann[1]['cap_trans'] if len(ppa_ann) > 1 else 0

    wb.close()
    return ppa, pur


# ═══════════════════════════════════════════════════════════════════════════
# STEP 2: CHARTS FOR ONE SITE
# ═══════════════════════════════════════════════════════════════════════════

def make_charts(ppa, pur, p, out_dir, site_label=''):
    os.makedirs(out_dir, exist_ok=True)
    charts = {}
    plt.rcParams.update({'font.family':'DejaVu Sans','axes.spines.top':False,
                         'axes.spines.right':False,'axes.grid':True,
                         'grid.alpha':0.25,'grid.color':'#CCCCCC'})
    yrs = list(range(1, 31))
    suffix = f'_{site_label}' if site_label else ''

    # 1: PPA cumulative
    fig, ax = plt.subplots(figsize=(9, 4.5))
    cu=[]; run=0
    for r in ppa['annual']: run+=r['util_no_solar']; cu.append(run)
    cp=[]; run=0
    for r in ppa['annual']: run+=r['ppa_cost']; cp.append(run)
    ax.fill_between(yrs, cp, cu, alpha=0.15, color=GREEN)
    ax.plot(yrs, cu, color=ORANGE, lw=2.5, label='Utility Cost — Without Solar')
    ax.plot(yrs, cp, color=TEAL,   lw=2.5, label='PPA Cost — With Solar')
    if cu[14] and cp[14]:
        ax.annotate(f'30-Yr Savings\n{fd(ppa["total_30yr_sav"])}',
                    xy=(yrs[14],(cu[14]+cp[14])/2), fontsize=9,
                    color=GREEN, fontweight='bold', ha='center')
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_:f'${x/1e6:.1f}M'))
    ax.set_xlabel('Contract Year',fontsize=10)
    ax.set_title(f'30-Year Cumulative Energy Cost: Utility vs. PPA{" — "+site_label if site_label else ""}',
                 fontsize=11,fontweight='bold',color=NAVY,pad=10)
    ax.legend(fontsize=9); ax.tick_params(labelsize=9); plt.tight_layout()
    c1=os.path.join(out_dir,f'chart_ppa_cumulative{suffix}.png')
    fig.savefig(c1,dpi=150,bbox_inches='tight',facecolor='white'); plt.close()
    charts['ppa_cumulative']=c1

    # 2: PPA annual bars
    fig, ax = plt.subplots(figsize=(9, 4.0))
    ss=[r['supply_sav'] for r in ppa['annual']]
    ct=[r['cap_trans']  for r in ppa['annual']]
    ax.bar(yrs,ss,label='Supply Savings',color=TEAL,alpha=0.85)
    ax.bar(yrs,ct,bottom=ss,label='Cap & Trans Savings',color=GREEN,alpha=0.85)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_:f'${x/1000:.0f}K'))
    ax.set_xlabel('Year',fontsize=10)
    ax.set_title(f'Annual Electricity Savings — PPA{" — "+site_label if site_label else ""}',
                 fontsize=11,fontweight='bold',color=NAVY,pad=10)
    ax.legend(fontsize=9); ax.tick_params(labelsize=9); plt.tight_layout()
    c2=os.path.join(out_dir,f'chart_ppa_annual{suffix}.png')
    fig.savefig(c2,dpi=150,bbox_inches='tight',facecolor='white'); plt.close()
    charts['ppa_annual']=c2

    # 3: Rate comparison
    fig, ax = plt.subplots(figsize=(9, 4.0))
    pr=[r['ppa_rate']*100  for r in ppa['annual']]
    ur=[r['util_rate']*100 for r in ppa['annual']]
    ax.plot(yrs,ur,color=ORANGE,lw=2.5,label=f'Utility Rate ({p["utility_escalator"]:.1f}%/yr)')
    ax.plot(yrs,pr,color=TEAL,  lw=2.5,label=f'PPA Rate ({p["ppa_escalator"]:.1f}%/yr)')
    ax.axhline(ppa['lcoe']*100,color=NAVY,lw=1.5,ls='--',
               label=f'LCOE: {ppa["lcoe"]*100:.2f}¢/kWh')
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_:f'{x:.1f}¢'))
    ax.set_xlabel('Year',fontsize=10)
    ax.set_title(f'Rate Comparison: Utility vs. PPA{" — "+site_label if site_label else ""}',
                 fontsize=11,fontweight='bold',color=NAVY,pad=10)
    ax.legend(fontsize=9); ax.tick_params(labelsize=9); plt.tight_layout()
    c3=os.path.join(out_dir,f'chart_rate_comparison{suffix}.png')
    fig.savefig(c3,dpi=150,bbox_inches='tight',facecolor='white'); plt.close()
    charts['rate_comparison']=c3

    # 4: Purchase cumulative
    fig, ax = plt.subplots(figsize=(9, 4.5))
    cp2=[r['cumul'] for r in pur['annual']]
    ax.fill_between(yrs,0,cp2,where=[c>=0 for c in cp2],alpha=0.18,color=GREEN)
    ax.fill_between(yrs,0,cp2,where=[c<0  for c in cp2],alpha=0.18,color=ORANGE)
    ax.plot(yrs,cp2,color=NAVY,lw=2.5,label='Cumulative Net Benefit')
    ax.axhline(0,color='#888',lw=1.0)
    pb=pur['payback']
    if 0<pb<30: ax.axvline(pb,color=GREEN,lw=1.5,ls='--',label=f'Payback ≈ {fyr(pb)}')
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_:f'${x/1e6:.1f}M'))
    ax.set_xlabel('Year',fontsize=10)
    ax.set_title(f'System Purchase — Cumulative Net Benefit{" — "+site_label if site_label else ""}',
                 fontsize=11,fontweight='bold',color=NAVY,pad=10)
    ax.legend(fontsize=9); ax.tick_params(labelsize=9); plt.tight_layout()
    c4=os.path.join(out_dir,f'chart_purchase_cashflow{suffix}.png')
    fig.savefig(c4,dpi=150,bbox_inches='tight',facecolor='white'); plt.close()
    charts['purchase_cashflow']=c4

    # 5: Purchase annual
    fig, ax = plt.subplots(figsize=(9, 4.0))
    av=[r['avoided'] for r in pur['annual']]
    sr=[r['srec']    for r in pur['annual']]
    cs=[-r['total_cos'] for r in pur['annual']]
    ax.bar(yrs,av,label='Avoided Utility Cost',color=TEAL,alpha=0.85)
    ax.bar(yrs,sr,bottom=av,label='SREC Revenue',color=GREEN,alpha=0.85)
    ax.bar(yrs,cs,label='O&M + Insurance',color=ORANGE,alpha=0.70)
    ax.yaxis.set_major_formatter(mticker.FuncFormatter(lambda x,_:f'${x/1000:.0f}K'))
    ax.axhline(0,color='#666',lw=0.8)
    ax.set_xlabel('Year',fontsize=10)
    ax.set_title(f'Annual Benefits & Costs — System Purchase{" — "+site_label if site_label else ""}',
                 fontsize=11,fontweight='bold',color=NAVY,pad=10)
    ax.legend(fontsize=8,ncol=3); ax.tick_params(labelsize=9); plt.tight_layout()
    c5=os.path.join(out_dir,f'chart_purchase_annual{suffix}.png')
    fig.savefig(c5,dpi=150,bbox_inches='tight',facecolor='white'); plt.close()
    charts['purchase_annual']=c5

    return charts


# ═══════════════════════════════════════════════════════════════════════════
# STEP 3: BUILD WORD PROPOSAL (multi-site)
# ═══════════════════════════════════════════════════════════════════════════

def _bg(cell, hex_color):
    tc=cell._tc; tcPr=tc.get_or_add_tcPr()
    shd=OxmlElement('w:shd'); shd.set(qn('w:val'),'clear')
    shd.set(qn('w:color'),'auto'); shd.set(qn('w:fill'),hex_color.lstrip('#'))
    tcPr.append(shd)

def _img(doc, path, width=6.2):
    p=doc.add_paragraph(); p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    try:    p.add_run().add_picture(path,width=Inches(width))
    except: p.add_run(f'[{os.path.basename(path)}]')

def _hdr(doc, text, level=2):
    h=doc.add_heading(text,level=level)
    if h.runs: h.runs[0].font.color.rgb=RGBColor(0x1B,0x3A,0x5C)

def _set_cell(cell, text):
    """
    Set cell text while preserving ALL existing run formatting (font, size, color).
    If the cell already has a run, overwrites its text only.
    If empty, creates a new run that inherits the paragraph's rPr (Roboto font etc.).
    """
    from lxml import etree
    from copy import deepcopy
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'

    para = cell.paragraphs[0]
    if para.runs:
        # Run exists — overwrite text only, leave all formatting intact
        para.runs[0].text = str(text)
        for r in para.runs[1:]: r.text = ''
    else:
        # No runs — create one, copying font from paragraph's pPr/rPr if present
        new_run = para.add_run(str(text))
        # Try to copy paragraph-level rPr into the new run so font is preserved
        pPr = para._p.find(f'{{{W}}}pPr')
        if pPr is not None:
            para_rPr = pPr.find(f'{{{W}}}rPr')
            if para_rPr is not None:
                # Remove any existing rPr on the new run, then insert a copy of para's rPr
                existing_rPr = new_run._r.find(f'{{{W}}}rPr')
                if existing_rPr is not None:
                    new_run._r.remove(existing_rPr)
                new_run._r.insert(0, deepcopy(para_rPr))


def _replace(doc, old, new):
    """
    Replace string in paragraph runs, preserving each run's individual formatting.
    If the string exists entirely within one run, replaces only that run's text.
    If the string spans multiple runs (concatenated), falls back to merging into first run.
    Never collapses runs unnecessarily to preserve bold/color/font splits.
    """
    def _do(para):
        # First try: find old in a single run (most common, safest)
        for r in para.runs:
            if old in r.text:
                r.text = r.text.replace(old, new)
                return
        # Fallback: old spans multiple runs — rebuild first run, clear rest
        full = ''.join(r.text for r in para.runs)
        if old in full:
            new_full = full.replace(old, new)
            if para.runs:
                para.runs[0].text = new_full
                for r in para.runs[1:]: r.text = ''

    for para in doc.paragraphs: _do(para)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for para in cell.paragraphs: _do(para)

def _replace_nth(doc, old, new, n=1):
    """
    Replace only the Nth occurrence of old with new across all paragraphs.
    Uses a unique sentinel to avoid double-counting after first replacement.
    """
    sentinel = f'__REPLACED_{n}_{id(old)}__'
    count = 0

    def _do(para):
        nonlocal count
        full = ''.join(r.text for r in para.runs)
        if old in full:
            count += 1
            if count == n:
                # Replace with sentinel first to mark this occurrence
                new_full = full.replace(old, sentinel, 1)
                if para.runs:
                    para.runs[0].text = new_full
                    for r in para.runs[1:]: r.text = ''

    for para in doc.paragraphs: _do(para)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for para in cell.paragraphs: _do(para)

    # Now replace sentinel with actual new value
    def _do2(para):
        full = ''.join(r.text for r in para.runs)
        if sentinel in full:
            new_full = full.replace(sentinel, new)
            if para.runs:
                para.runs[0].text = new_full
                for r in para.runs[1:]: r.text = ''

    for para in doc.paragraphs: _do2(para)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for para in cell.paragraphs: _do2(para)

def _fill_header(doc, co, today):
    """
    Fill Company Name and Date placeholders in the page header.
    Uses python-docx's internal part access — never rewrites the zip.
    Must be called BEFORE doc.save().
    """
    from lxml import etree
    W_T = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'

    for rel in doc.part.rels.values():
        if 'header' in rel.reltype:
            header_part = rel.target_part
            for t_elem in header_part._element.iter(W_T):
                if t_elem.text == '___COMPANY___':
                    t_elem.text = co
                elif t_elem.text == '___DATE___':
                    t_elem.text = today
                elif t_elem.text == 'Company Name':
                    t_elem.text = co
                elif t_elem.text == 'Date':
                    t_elem.text = today


def _fill_pur_table(tbl, p, pur):
    """Fill a System Purchase summary table with outputs."""
    itc      = p.get('itc_pct', 30)
    bdep     = p.get('bonus_dep_pct', 40)
    tax_rate = p.get('client_tax_rate', 0.26)  # for the bonus dep label
    # Row indices (0-based):
    # 0: header; 1: Price; 2: ITC; 3: BonusDep; 4: Rebate; 5: Grant; 6: NetCost
    # 7: revenues header; 8: Yr1 Elec Sav; 9: Cap/Trans; 10: SREC
    # 11: metrics header; 12: LCOE; 13: Payback; 14: IRR
    _set_cell(tbl.rows[1].cells[1],
              f'{fd(pur["system_price"])} (${p["cost_per_watt"]:.2f}/W)')
    _set_cell(tbl.rows[2].cells[0],
              f'Federal Investment Tax Credit ({itc:.0f}% of Project Cost)')
    _set_cell(tbl.rows[2].cells[1], fd(pur['itc_value']))
    _set_cell(tbl.rows[3].cells[0],
              f'Tax impact of Bonus Depreciation ({tax_rate*100:.0f}% Tax Rate)')
    _set_cell(tbl.rows[3].cells[1], fd(pur['bonus_dep']))
    _set_cell(tbl.rows[4].cells[1], fd(pur['rebate']))
    _set_cell(tbl.rows[5].cells[1], fd(pur['cash_grants']))
    _set_cell(tbl.rows[6].cells[1], fd(pur['net_cost']))
    _set_cell(tbl.rows[8].cells[1],
              f'{fd(pur["yr1_elec_sav"])} ({fc(pur["yr1_util_rate"])} avoided cost of power)')
    _set_cell(tbl.rows[9].cells[1],  fd(pur['yr2_cap_trans']))
    _set_cell(tbl.rows[10].cells[1], fd(pur['yr1_srec']))
    _set_cell(tbl.rows[12].cells[1], fc(pur['lcoe']))
    _set_cell(tbl.rows[13].cells[1], fyr(pur['payback']))
    _set_cell(tbl.rows[14].cells[1], fp(pur['irr']))

    # Total savings lines in body (below table) — handled by _replace globally

def _fill_ppa_table(tbl, p, ppa):
    """Fill a PPA summary table with outputs."""
    # Rows 1-6: value cells are in column index 1 (empty in template)
    _set_cell(tbl.rows[1].cells[1], fc(p['utility_rate']))
    _set_cell(tbl.rows[2].cells[1], fc(p['ppa_rate']))
    _set_cell(tbl.rows[3].cells[1], f'{p["ppa_escalator"]:.1f}%')
    _set_cell(tbl.rows[4].cells[1], fd(ppa['yr1_supply_sav']))
    _set_cell(tbl.rows[5].cells[1], fd(ppa['avg_cap_trans']))
    _set_cell(tbl.rows[6].cells[1], fd(ppa['total_30yr_sav']))

def _replace_in_xml(doc, old, new):
    """
    Replace text directly in the document XML, bypassing python-docx run model.
    Preserves all run formatting properties. Use for textbox content and tricky splits.
    ONLY replaces <w:t> text nodes — never touches XML tags or attributes.
    """
    from docx.opc.constants import RELATIONSHIP_TYPE as RT
    body = doc.element.body
    xml_str = body.xml
    if old in xml_str:
        # Escape for XML content (not in attributes)
        new_escaped = new.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        old_escaped = old.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        new_xml = xml_str.replace(old_escaped, new_escaped)
        from lxml import etree
        new_body = etree.fromstring(new_xml)
        body.getparent().replace(body, new_body)
        return True
    return False


def _replace_textboxes(doc, replacements):
    """
    Replace text inside:
      - <w:txbxContent> elements (text boxes)
      - <mc:AlternateContent> elements (Word compatibility blocks, incl. cover page)
    Only touches <w:t> text nodes — never attributes, coordinates, or drawing elements.
    Safe: uses lxml iter() which walks the element tree without rebuilding anything.
    """
    W_T = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}t'
    W_TXBX = '{http://schemas.openxmlformats.org/wordprocessingml/2006/main}txbxContent'
    MC_ALT = '{http://schemas.openxmlformats.org/markup-compatibility/2006}AlternateContent'

    # Collect all <w:t> elements inside textboxes and AlternateContent blocks
    target_elements = set()
    for container_tag in [W_TXBX, MC_ALT]:
        for container in doc.element.body.iter(container_tag):
            for t_elem in container.iter(W_T):
                target_elements.add(id(t_elem))
                # Apply replacements directly
                if t_elem.text:
                    for old, new in replacements:
                        if old in t_elem.text:
                            t_elem.text = t_elem.text.replace(old, new)


def _fill_pur_detail_table(tbl, pur):
    for i, a in enumerate(pur['annual']):
        if i + 1 >= len(tbl.rows): break
        row = tbl.rows[i + 1]
        vals = [str(a['yr']),f'{a["gen"]/1000:,.1f}K',fd(a['avoided']),fd(a['srec']),
                fd(a.get('cap_sav',0)),fd(a.get('trans_sav',0)),fd(a['total_cos']),
                fd(a['net_cf']),fd(a['cumul'])]
        for ci, v in enumerate(vals):
            if ci < len(row.cells):
                _set_cell(row.cells[ci], v)
                runs = row.cells[ci].paragraphs[0].runs
                if runs:
                    runs[0].font.size = Pt(7)
                    if ci == len(vals)-1:
                        runs[0].font.color.rgb = (RGBColor(0x2A,0x7A,0x3B) if a['cumul']>=0
                                                  else RGBColor(0xB0,0x3A,0x2E))


def _fill_ppa_detail_table(tbl, ppa):
    for i, a in enumerate(ppa['annual']):
        if i + 1 >= len(tbl.rows): break
        row = tbl.rows[i + 1]
        pr = a['ppa_rate']*100 if a['ppa_rate'] < 1 else a['ppa_rate']
        ur = a['util_rate']*100 if a['util_rate'] < 1 else a['util_rate']
        vals = [str(a['yr']),f'{a["gen"]/1000:,.1f}K',f'{ur:.2f}',f'{pr:.2f}',
                fd(a['supply_sav']),fd(a['cap_trans']),fd(a['cumul'])]
        for ci, v in enumerate(vals):
            if ci < len(row.cells):
                _set_cell(row.cells[ci], v)
                runs = row.cells[ci].paragraphs[0].runs
                if runs: runs[0].font.size = Pt(7)


def _add_detail_table(doc, site_results, site_name):
    """Append 30-yr chart + detail tables for one site at end of document."""
    ppa, pur, p, charts = site_results
    doc.add_page_break()
    _hdr(doc, f'System Purchase — Cash Flow Analysis ({site_name})', level=2)
    for key, title in [('purchase_cashflow', f'Cumulative Net Benefit ({site_name})'),
                       ('purchase_annual',   f'Annual Benefits & Costs ({site_name})')]:
        if key in charts and os.path.exists(charts[key]):
            t = doc.add_paragraph(title)
            if t.runs: t.runs[0].font.bold = True
            _img(doc, charts[key]); doc.add_paragraph()
    _hdr(doc, f'System Purchase — 30-Year Detail ({site_name})', level=2)
    ptbl = doc.add_table(rows=0, cols=9); ptbl.style='Table Grid'
    for i,w in enumerate([0.35,0.9,1.0,0.85,0.8,0.8,0.85,0.85,1.0]):
        ptbl.columns[i].width=Inches(w)
    hr=ptbl.add_row()
    for i,h in enumerate(['Yr','Gen (kWh)','Avoided Util','SREC','Cap Sav',
                           'Trans Sav','O&M+Ins','Net CF','Cumulative']):
        _set_cell(hr.cells[i],h); _bg(hr.cells[i],'1B3A5C')
        r=hr.cells[i].paragraphs[0].runs[0] if hr.cells[i].paragraphs[0].runs \
          else hr.cells[i].paragraphs[0].add_run(h)
        r.font.bold=True; r.font.size=Pt(7); r.font.color.rgb=RGBColor(255,255,255)
    for a in pur['annual']:
        row=ptbl.add_row()
        vals=[str(a['yr']),f'{a["gen"]/1000:,.1f}K',fd(a['avoided']),fd(a['srec']),
              fd(a.get('cap_sav',0)),fd(a.get('trans_sav',0)),fd(a['total_cos']),
              fd(a['net_cf']),fd(a['cumul'])]
        for i,v in enumerate(vals):
            _set_cell(row.cells[i],v)
            r=row.cells[i].paragraphs[0].runs[0] if row.cells[i].paragraphs[0].runs \
              else row.cells[i].paragraphs[0].add_run(v)
            r.font.size=Pt(7)
            if i==8: r.font.color.rgb=(RGBColor(0x2A,0x7A,0x3B) if a['cumul']>=0
                                       else RGBColor(0xB0,0x3A,0x2E))
    doc.add_page_break()
    _hdr(doc, f'PPA — 30-Year Cash Flow Analysis ({site_name})', level=2)
    for key, title in [('ppa_cumulative',  f'Utility vs. PPA ({site_name})'),
                       ('ppa_annual',      f'Annual PPA Savings ({site_name})'),
                       ('rate_comparison', f'Rate Comparison ({site_name})')]:
        if key in charts and os.path.exists(charts[key]):
            t = doc.add_paragraph(title)
            if t.runs: t.runs[0].font.bold = True
            _img(doc, charts[key]); doc.add_paragraph()
    _hdr(doc, f'PPA — 30-Year Savings Detail ({site_name})', level=2)
    ctbl=doc.add_table(rows=0,cols=7); ctbl.style='Table Grid'
    for i,w in enumerate([0.4,1.1,1.0,1.0,1.2,1.0,1.2]):
        ctbl.columns[i].width=Inches(w)
    hr2=ctbl.add_row()
    for i,h in enumerate(['Yr','Generation (kWh)','Util Rate (¢)','PPA Rate (¢)',
                           'Supply Savings','Cap/Trans','Cumulative']):
        _set_cell(hr2.cells[i],h); _bg(hr2.cells[i],'2E8B8B')
        r=hr2.cells[i].paragraphs[0].runs[0] if hr2.cells[i].paragraphs[0].runs \
          else hr2.cells[i].paragraphs[0].add_run(h)
        r.font.bold=True; r.font.size=Pt(7); r.font.color.rgb=RGBColor(255,255,255)
    for a in ppa['annual']:
        row=ctbl.add_row()
        pr=a['ppa_rate']*100 if a['ppa_rate']<1 else a['ppa_rate']
        ur=a['util_rate']*100 if a['util_rate']<1 else a['util_rate']
        vals=[str(a['yr']),f'{a["gen"]/1000:,.1f}K',f'{ur:.2f}',f'{pr:.2f}',
              fd(a['supply_sav']),fd(a['cap_trans']),fd(a['cumul'])]
        for i,v in enumerate(vals):
            _set_cell(row.cells[i],v)
            r=row.cells[i].paragraphs[0].runs[0] if row.cells[i].paragraphs[0].runs \
              else row.cells[i].paragraphs[0].add_run(v)
            r.font.size=Pt(7)


def _patch_saved_docx(docx_path, replacements):
    """
    Post-save patch: replace placeholder tokens directly in the saved .docx XML.
    Only replaces inside <w:t> text content — never in attributes, IDs, or coordinates.
    For each replacement:
      - First tries exact-match (token is the complete <w:t> content) — safest
      - Then falls back to partial-match (token appears anywhere inside <w:t>) — for
        long paragraphs where the token is embedded in surrounding text
    Numeric tokens (like '702') are always done exact-match only to avoid
    corrupting paragraph IDs, drawing coordinates, or SVG path data.
    """
    import zipfile, shutil, re as _re

    # Tokens that are safe to replace as partial matches (long descriptive strings,
    # never appear in IDs or coordinates)
    PARTIAL_SAFE = {'___KWH___', '___MT_CO2___', '___POC___', '___DATE___', '___CONSUMP___',
                    '___CONSUMP_AGG___', '___CONSUMP_S1___', '___CONSUMP_S2___',
                    '___UTIL_30YR___', '___LCOE_PUR___', '___INSTALL_DATE___',
                    '___APP_TYPE___', '___ENERGY_SAV___', '___SREC_30___',
                    '___ENERGY_SAV_S2___', '___SREC_30_S2___'}

    tmp = docx_path + '.patch.tmp'
    with zipfile.ZipFile(docx_path, 'r') as zin, \
         zipfile.ZipFile(tmp, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == 'word/document.xml':
                xml = data.decode('utf-8')
                for old, new in replacements:
                    if not old or old not in xml:
                        continue
                    new_escaped = new.replace('\\', '\\\\')
                    # Exact match: token is entire <w:t> content
                    exact_pattern = r'(<w:t(?:\s[^>]*)?>)' + _re.escape(old) + r'(</w:t>)'
                    xml = _re.sub(exact_pattern,
                                  r'\g<1>' + new_escaped + r'\2', xml)
                    # Partial match: token appears inside longer <w:t> content
                    if old in xml and old in PARTIAL_SAFE:
                        def _partial_replace(m, _old=old, _new=new):
                            return m.group(0).replace(_old, _new)
                        partial_pattern = r'<w:t(?:\s[^>]*)?>.*?' + _re.escape(old) + r'.*?</w:t>'
                        xml = _re.sub(partial_pattern, _partial_replace, xml, flags=_re.DOTALL)
                data = xml.encode('utf-8')
            zout.writestr(item, data)
    shutil.move(tmp, docx_path)





def _insert_extra_site_sections(doc, all_site_results, site_labels, n_sites):
    """
    For sites 3-8: dynamically insert purchase and PPA sections into the document.
    Purchase sections (X.0 + X.1) go before the Site 1 PPA heading.
    PPA sections go before Key Takeaways.
    Clones table structures from the existing site 2 template tables.
    """
    if n_sites <= 2:
        return

    from copy import deepcopy
    from lxml import etree
    from docx.table import Table as DocxTable

    W   = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    W_T = f'{{{W}}}t'

    # ── Find anchor paragraphs by text (robust after prior replacements) ──────
    ppa_s1_para = None   # insert additional purchase sections BEFORE this
    kt_para     = None   # insert additional PPA sections BEFORE this

    for para in doc.paragraphs:
        t = para.text
        if 'Power-Purchase-Agreement' in t and ppa_s1_para is None:
            ppa_s1_para = para
        if 'Key Takeaways' in t and kt_para is None:
            kt_para = para

    if not ppa_s1_para or not kt_para:
        print('  warning: could not find anchor paragraphs for extra site insertion')
        return

    # ── Find reference heading paragraphs for style cloning ──────────────────
    pur_head_ref = pf_head_ref = ppa_head_ref = None
    for para in doc.paragraphs:
        t = para.text
        if '3.0 System Purchase' in t and pur_head_ref is None:
            pur_head_ref = para
        if '3.1 System Purchase' in t and pf_head_ref is None:
            pf_head_ref  = para
        if 'Power-Purchase-Agreement' in t and ppa_head_ref is None:
            ppa_head_ref = para

    # Fall back to first non-empty para if refs not found
    if not pur_head_ref:  pur_head_ref = doc.paragraphs[185]
    if not pf_head_ref:   pf_head_ref  = doc.paragraphs[207]
    if not ppa_head_ref:  ppa_head_ref = doc.paragraphs[246]

    # Capture table references BEFORE any insertions (indices shift after)
    pur_tbl_ref = doc.tables[3]   # Site 2 purchase table — 15 rows
    pf_tbl_ref  = doc.tables[3]   # Pro forma — same blank structure
    ppa_tbl_ref = doc.tables[5]   # Site 2 PPA table — 7 rows

    def _clone_heading(ref_para, new_text):
        """Clone a heading paragraph element and set its text."""
        elem = deepcopy(ref_para._element)
        texts = list(elem.iter(W_T))
        if texts:
            texts[0].text = new_text
            for t_elem in texts[1:]:
                t_elem.text = ''
        return elem

    def _blank_para(style='Normal'):
        """Create a single blank paragraph element."""
        return etree.fromstring(f'<w:p xmlns:w="{W}"/>')

    def _text_para(text):
        """Create a paragraph with plain text."""
        return etree.fromstring(
            f'<w:p xmlns:w="{W}">'
            f'<w:r><w:t xml:space="preserve">{text}</w:t></w:r></w:p>'
        )

    # ── Insert additional PURCHASE sections (sites 3-N) ───────────────────────
    # Reverse order so each insert before ppa_s1_para ends up in correct sequence
    for si in reversed(range(2, n_sites)):
        ppa_out, pur_out, site_p, _ = all_site_results[si]
        sn  = site_labels[si]
        sec = si + 2   # 0-based si=2 → section 4, si=3 → section 5 ...

        # Pro forma table (blank — intentionally not filled)
        pf_tbl_elem = deepcopy(pf_tbl_ref._tbl)
        ppa_s1_para._element.addprevious(pf_tbl_elem)
        ppa_s1_para._element.addprevious(_blank_para())

        # Pro forma heading
        ppa_s1_para._element.addprevious(
            _clone_heading(pf_head_ref,
                           f'{sec}.1 System Purchase – Pro Forma – {sn}'))
        ppa_s1_para._element.addprevious(_blank_para())

        # Energy savings text lines (actual values — no placeholder needed)
        ppa_s1_para._element.addprevious(
            _text_para(f'Total Value of Renewable Energy Credits  =  {fd(pur_out["srec_30"])}'))
        ppa_s1_para._element.addprevious(
            _text_para(f'Total Energy Savings from Adopting Solar  =  {fd(pur_out["energy_sav_30"])}'))

        # Purchase table — clone and fill
        pur_tbl_elem = deepcopy(pur_tbl_ref._tbl)
        ppa_s1_para._element.addprevious(pur_tbl_elem)
        ppa_s1_para._element.addprevious(_blank_para())

        # Purchase heading
        ppa_s1_para._element.addprevious(
            _clone_heading(pur_head_ref, f'{sec}.0 System Purchase – {sn}'))
        ppa_s1_para._element.addprevious(_blank_para())

        # Fill the newly inserted purchase table
        new_pur_tbl = DocxTable(pur_tbl_elem, doc)
        _fill_pur_table(new_pur_tbl, site_p, pur_out)

    # ── Insert additional PPA sections (sites 3-N) before Key Takeaways ───────
    for si in reversed(range(2, n_sites)):
        ppa_out, pur_out, site_p, _ = all_site_results[si]
        sn      = site_labels[si]
        ppa_sec = n_sites + 2 + si   # si=2,N=3 → 7; si=2,N=4 → 8; etc.

        ppa_tbl_elem = deepcopy(ppa_tbl_ref._tbl)
        kt_para._element.addprevious(ppa_tbl_elem)
        kt_para._element.addprevious(_blank_para())

        kt_para._element.addprevious(
            _clone_heading(ppa_head_ref,
                           f'{ppa_sec}.0 Power-Purchase-Agreement – {sn}'))
        kt_para._element.addprevious(_blank_para())

        new_ppa_tbl = DocxTable(ppa_tbl_elem, doc)
        _fill_ppa_table(new_ppa_tbl, site_p, ppa_out)

    print(f'    inserted {n_sites - 2} extra site section(s) for sites 3-{n_sites}')


def build_proposal(params, all_site_results, out_path):
    """
    params: top-level params dict (company name, poc, etc.)
    all_site_results: list of (ppa, pur, site_p, charts) tuples, one per site
    """
    doc = Document(TEMPLATE)
    co   = params['company_name']
    abbr = params.get('abbreviation', co.split()[0].upper())
    poc  = params.get('prepared_for', '')
    today = date.today().strftime('%B %d, %Y')
    sites = params.get('sites', [])
    n_sites = len(sites)

    # Use first site's data for exec summary / environmental
    first_ppa, first_pur, first_p, first_charts = all_site_results[0]
    kwh      = first_p['annual_kwh']
    consump     = first_p['annual_consumption']
    agg_consump = sum(r[2]['annual_consumption'] for r in all_site_results)
    install_date = first_p.get('target_install_date', default_install_date())
    kw    = first_p['system_kw']
    cpw   = first_p['cost_per_watt']

    # EPA environmental equivalencies (factors reverse-engineered from template placeholders)
    mt = kwh * 0.000386          # metric tons CO2 avoided
    env1 = int(round(mt * 17.0)) # tree seedlings grown 10 years
    env2 = int(round(mt * 0.179))# acres of US forest sequestering carbon 1 year
    env3 = int(round(mt * 6.54)) # garbage trucks of waste recycled

    # ── 1. Body text replacements ─────────────────────────────────────────
    # Rule: NEVER replace 'Neutralize Carbon Footprint:' paragraph — it has
    # specific bold+blue+normal formatting Miles wants preserved exactly.
    # Rule: Use _replace() only for full unambiguous strings.

    # Company, abbreviation, section headings
    _replace(doc, 'ABBREVIATION',  abbr)
    _replace(doc, '___COMPANY___', co)
    _replace(doc, '___POC___',     poc)
    _replace(doc, 'Dear ___POC___,', f'Dear {poc},')

    # Section headings (the prefix '2.0 System Purchase – ' stays; only site name after it changes)
    # The template has the prefix in one run and the site name cleared — we replace the FULL heading
    site_labels = [s.get('name', f'Site #{i+1}') for i, s in enumerate(sites)]
    sn1 = site_labels[0] if site_labels else 'Site #1'

    # ── Dynamic section numbering formula (N = n_sites) ───────────────────────
    # Purchase tables:  2.0, 2.1 (site 1) | 3.0, 3.1 (site 2) | etc.
    # PPA sections:     (N+2).0 site1 | (N+3).0 site2
    # Fixed sections:   (2N+2).0 Key Takeaways
    #                   (2N+3).0/.1/.2 Environmental + subs
    #                   (2N+4).0 Additional Benefits
    #                   (2N+5).0 Sample Projects
    #                   (2N+6).0 Next Steps
    ppa1 = n_sites + 2
    ppa2 = n_sites + 3
    kt   = 2 * n_sites + 2
    env  = 2 * n_sites + 3
    addl = 2 * n_sites + 4
    samp = 2 * n_sites + 5
    nxt  = 2 * n_sites + 6

    # ── Site 1 purchase headings (section numbers always 2.0 / 2.1) ──────────
    _replace(doc, '2.0 System Purchase – ___SITE1_NAME___',
                  f'2.0 System Purchase – {sn1}')
    _replace(doc, '2.1 System Purchase – Pro Forma – ___SITE1_NAME___',
                  f'2.1 System Purchase – Pro Forma – {sn1}')

    # ── Site 1 PPA (Para 246): run 0 = section prefix, run 1 = site name ─────
    _para246 = doc.paragraphs[246]
    _para246.runs[0].text = f'{ppa1}.0 Power-Purchase-Agreement – '
    _para246.runs[1].text = sn1

    # ── Site 2 headings ───────────────────────────────────────────────────────
    if n_sites >= 2:
        sn2 = site_labels[1]
        _replace(doc, '3.0 System Purchase – ___SECTION_S2_PUR___',
                      f'3.0 System Purchase – {sn2}')
        _replace(doc, '___SECTION_S2_PROFORMA___', sn2)
        _replace(doc, '5.0 Power-Purchase-Agreement – ___SECTION_S2_PPA___',
                      f'{ppa2}.0 Power-Purchase-Agreement – {sn2}')
    else:
        _replace(doc, '3.0 System Purchase – ___SECTION_S2_PUR___', '')
        _replace(doc, '3.1 System Purchase – Pro Forma — ___SECTION_S2_PROFORMA___', '')
        _replace(doc, '5.0 Power-Purchase-Agreement – ___SECTION_S2_PPA___', '')

    # ── Fixed sections: find by content (index shifts when extra sites inserted) ─
    def _set_section_num(paras, text_fragment, run_idx, new_num):
        for p in paras:
            if text_fragment in p.text and len(p.runs) > run_idx:
                p.runs[run_idx].text = str(new_num)
                return

    all_paras = doc.paragraphs
    _set_section_num(all_paras, 'Key Takeaways',                0, kt)
    _set_section_num(all_paras, '.0 Environmental Benefits',    0, env)
    _set_section_num(all_paras, 'Construction and Execution',   0, env)
    _set_section_num(all_paras, 'Project Assumptions',          0, env)
    _set_section_num(all_paras, 'Additional Benefits of Solar', 0, addl)
    _set_section_num(all_paras, 'Sample Coral Reef',            2, samp)
    _set_section_num(all_paras, '.0 Next Steps',                0, nxt)

        # Appended chart section titles
    _replace(doc, '___CHART_SECTION_S1___',    f'System Purchase \u2014 Cash Flow Analysis ({sn1})')
    _replace(doc, '___CHART_PUR_CUMUL_S1___',  f'Cumulative Net Benefit \u2014 System Purchase ({sn1})')
    _replace(doc, '___CHART_PUR_ANNUAL_S1___', f'Annual Benefits & Costs \u2014 System Purchase ({sn1})')
    _replace(doc, '___CHART_PUR_DETAIL_S1___', f'System Purchase \u2014 30-Year Annual Detail ({sn1})')
    _replace(doc, '___CHART_PURCHASE_S1___',   f'System Purchase \u2014 Cash Flow Analysis ({sn1})')

    # Total savings lines — Site 1 (below Section 2.0 purchase table)
    _replace(doc, '___ENERGY_SAV___',  fd(first_pur['energy_sav_30']))
    _replace(doc, '___SREC_30___',     fd(first_pur['srec_30']))

    # Total savings lines — Site 2 / Pro Forma section
    if n_sites >= 2:
        site2_ppa, site2_pur, site2_p, _ = all_site_results[1]
        _replace(doc, '___ENERGY_SAV_S2___', fd(site2_pur['energy_sav_30']))
        _replace(doc, '___SREC_30_S2___',    fd(site2_pur['srec_30']))
    else:
        _replace(doc, '___ENERGY_SAV_S2___', fd(first_pur['energy_sav_30']))
        _replace(doc, '___SREC_30_S2___',    fd(first_pur['srec_30']))

    # Section 6.0 — MT CO2 in body paragraph
    _replace(doc, '___MT_CO2___', f'{int(round(mt)):,}')


    _replace(doc, '___LCOE_PUR___', fc(first_pur['lcoe']))

    # Section 5.0 — two distinct Total Benefit lines:
    # Occurrence 1 = Cash Purchase (E104 of Summary (Purchase, Cap & Trans))
    # Occurrence 2 = PPA (E64 of Summary Cash Flow (PPA))
    # Replace first, then second (which becomes the new first after first is replaced)
    total_pur_benefit = sum(r[1].get('net_benefit', 0) for r in all_site_results)
    total_ppa_benefit = sum(r[0].get('net_benefit_ppa', 0) for r in all_site_results)
    _replace(doc, '___TOTAL_BENEFIT_PUR___', fd(total_pur_benefit))
    _replace(doc, '___TOTAL_BENEFIT_PPA___', fd(total_ppa_benefit))
    # fallback for old hardcoded template value
    _replace_nth(doc, 'Total Benefit :  $ 1,000,000',
                 f'Total Benefit:  {fd(total_pur_benefit)}', n=1)
    _replace_nth(doc, 'Total Benefit :  $ 1,000,000',
                 f'Total Benefit:  {fd(total_ppa_benefit)}', n=1)

    # Section 6.0 Environmental — EPA equivalency factors (reverse-engineered from template):
    # kWh × 0.000386 = MT CO2 avoided
    # MT × 17.0   = tree seedlings grown for 10 years (labeled "Greenhouse Gas Emissions Avoided by")
    # MT × 0.179  = acres of US forest sequestering carbon 1 year (labeled "Carbon Sequestered by")
    # MT × 6.54   = garbage trucks of waste recycled (labeled "CO2 Emissions From")
    mt = kwh * 0.000386
    env1 = int(round(mt * 17.0))    # tree seedlings
    env2 = int(round(mt * 0.179))   # acres of US forest
    env3 = int(round(mt * 6.54))    # garbage trucks recycled
    _replace(doc, '___ENV1___', f'{env1:,}')
    _replace(doc, '___ENV2___', f'{env2:,}')
    _replace(doc, '___ENV3___', f'{env3:,}')


    # ── 2. Cover table (Table 1) ──────────────────────────────────────────
    cover_tbl = doc.tables[0]
    _set_cell(cover_tbl.rows[0].cells[0], co)
    # Cover table has rows for sites — add rows if needed for sites 5-8
    n_cover_site_rows = len(cover_tbl.rows) - 2  # subtract header rows
    while n_cover_site_rows < n_sites:
        from copy import deepcopy
        last_row = cover_tbl.rows[-1]
        new_row = deepcopy(last_row._element)
        cover_tbl._element.append(new_row)
        n_cover_site_rows += 1
    for i in range(n_sites):
        row = cover_tbl.rows[2 + i]
        s = sites[i]
        if len(row.cells) > 1: _set_cell(row.cells[1], s.get('name', f'Site #{i+1}'))
        if len(row.cells) > 2: _set_cell(row.cells[2], s.get('address', ''))
        if len(row.cells) > 3: _set_cell(row.cells[3], s.get('utility', first_p.get('utility_company', '')))

    # ── 3. Exec summary specs table (Table 2) ────────────────────────────
    specs_tbl = doc.tables[1]
    _set_cell(specs_tbl.rows[1].cells[1], f'{kw:,.0f}')
    _set_cell(specs_tbl.rows[2].cells[1], fd(first_pur['system_price']))
    _set_cell(specs_tbl.rows[3].cells[1], f'${cpw:.2f}/W')
    _set_cell(specs_tbl.rows[4].cells[1], f'{kwh:,.0f}')
    if len(specs_tbl.rows) > 5:
        _set_cell(specs_tbl.rows[5].cells[1], install_date)

    # ── 4. Purchase summary tables ───────────────────────────────────────────
    # Template: [0]=cover [1]=exec [2]=site1 purchase [3]=site2 purchase
    #           [4]=site1 PPA    [5]=site2 PPA
    _fill_pur_table(doc.tables[2], first_p, first_pur)
    if n_sites >= 2 and len(doc.tables) > 3:
        site2_ppa, site2_pur, site2_p, _ = all_site_results[1]
        _fill_pur_table(doc.tables[3], site2_p, site2_pur)

    # ── 5. PPA summary tables ─────────────────────────────────────────────
    _fill_ppa_table(doc.tables[4], first_p, first_ppa)
    if n_sites >= 2 and len(doc.tables) > 5:
        site2_ppa, site2_pur, site2_p, _ = all_site_results[1]
        _fill_ppa_table(doc.tables[5], site2_p, site2_ppa)

    # ── Extra sites (3-8): insert purchase + PPA blocks programmatically ────
    if n_sites > 2:
        extra = []
        for si in range(2, n_sites):
            ppa_i, pur_i, site_p_i, _ = all_site_results[si]
            extra.append((si, site_p_i, ppa_i, pur_i))
        insert_extra_site_sections(doc, extra, all_site_results, n_sites)

    # ── 6. Pre-existing 30-yr detail tables (find by header content) ───────
    pur_detail_idx = ppa_detail_idx = None
    for ti, tbl in enumerate(doc.tables):
        if len(tbl.rows) < 2: continue
        hdr = ''.join(''.join(r.text for r in cell.paragraphs[0].runs)
                      for cell in tbl.rows[0].cells)
        if 'Avoided Util ($)' in hdr and 'SREC ($)' in hdr and pur_detail_idx is None:
            pur_detail_idx = ti
        elif 'PPA Rate' in hdr and 'Supply Savings ($)' in hdr and ppa_detail_idx is None:
            ppa_detail_idx = ti

    if pur_detail_idx is not None:
        _fill_pur_detail_table(doc.tables[pur_detail_idx], first_pur)
    if ppa_detail_idx is not None:
        _fill_ppa_detail_table(doc.tables[ppa_detail_idx], first_ppa)

    # Charts and 30-yr tables are removed — screenshots will be pasted manually.

    # Insert sections for sites 3-8 before saving
    _insert_extra_site_sections(doc, all_site_results, site_labels, n_sites)

    # Save the document
    util_30yr = first_pur.get('util_30yr', first_ppa.get('util_30yr', 0))
    # Fill header (company name + date in top-right of every page)
    _fill_header(doc, co, today)

    # Replace hardcoded dates in body paragraphs
    _replace(doc, 'April 30, 2026', today)
    _replace(doc, 'May 01, 2026',   today)

    mt = kwh * 0.000386

    # Textbox replacements (safe lxml iter — only touches <w:t> text nodes)
    _replace_textboxes(doc, [
        ('___POC___',          poc),
        ('___DATE___',         today),
        ('Dear ___POC___,',    f'Dear {poc},'),
        ('___UTIL_30YR___',    fd(util_30yr)),
        ('___CONSUMP_AGG___',  f'{agg_consump:,.0f}'),
        ('___CONSUMP_S1___',   f'{first_p["annual_consumption"]:,.0f}'),
        ('___CONSUMP_S2___',   f"{(all_site_results[1][2]['annual_consumption'] if n_sites >= 2 else first_p['annual_consumption']):,.0f}"),
        ('___CONSUMP___',      f'{agg_consump:,.0f}'),
        ('5,257,418',          f'{agg_consump:,.0f}'),
        ('___MT_CO2___',       f'{int(round(mt)):,}'),
        ('___ENV1___',         f'{env1:,}'),
        ('___ENV2___',         f'{env2:,}'),
        ('___ENV3___',         f'{env3:,}'),
        ('ABBREVIATION',       abbr),
        ('___COMPANY___',      co),
        ('___KW___',           f'{kw:,.0f}'),
        ('___PRICE___',        fd(first_pur['system_price'])),
        ('___CPW___',          f'${cpw:.2f}/W'),
        ('___KWH___',          f'{kwh:,.0f}'),
        ('___APP_TYPE___',     first_p.get('application_type', 'Ground Mount')),
        ('___INSTALL_DATE___', install_date),
        ('___LCOE_PUR___',     fc(first_pur['lcoe'])),
    ])

    # Save the document
    doc.save(out_path)

    # Post-save patch: replace any placeholders that python-docx failed to persist
    # (body paragraphs in complex nesting structures, section headings, etc.)
    # Uses safe regex that only replaces inside <w:t> text content
    sn2 = site_labels[1] if n_sites >= 2 else ''
    _patch_saved_docx(out_path, [
        ('___POC___',               poc),
        ('___DATE___',              today),
        ('Dear ___POC___,',         f'Dear {poc},'),
        ('2.0 System Purchase \u2013 ___SITE1_NAME___',
                       f'2.0 System Purchase \u2013 {sn1}'),
        ('2.1 System Purchase \u2013 Pro Forma \u2013 ___SITE1_NAME___',
                       f'2.1 System Purchase \u2013 Pro Forma \u2013 {sn1}'),
        # ___SECTION_PPA_S1___ handled via direct run edit in build_proposal
        ('3.0 System Purchase \u2013 ___SECTION_S2_PUR___',
                       f'3.0 System Purchase \u2013 {sn2}' if sn2 else ''),
        ('___SECTION_S2_PROFORMA___', sn2 if sn2 else ''),
        ('5.0 Power-Purchase-Agreement \u2013 ___SECTION_S2_PPA___',
                       f'5.0 Power-Purchase-Agreement \u2013 {sn2}' if sn2 else ''),
        ('___MT_CO2___',            f'{int(round(mt)):,}'),
        ('___ENV1___',              f'{env1:,}'),
        ('___ENV2___',              f'{env2:,}'),
        ('___ENV3___',              f'{env3:,}'),
        ('___KWH___',               f'{kwh:,.0f}'),
        ('___CONSUMP_AGG___',        f'{agg_consump:,.0f}'),
        ('___CONSUMP_S1___',         f'{first_p["annual_consumption"]:,.0f}'),
        ('___CONSUMP_S2___',         f"{(all_site_results[1][2]['annual_consumption'] if n_sites >= 2 else first_p['annual_consumption']):,.0f}"),
        ('___CONSUMP___',           f'{agg_consump:,.0f}'),
        ('___TOTAL_BENEFIT_PUR___',  fd(total_pur_benefit)),
        ('___TOTAL_BENEFIT_PPA___',  fd(total_ppa_benefit)),
        ('___LCOE_PUR___',          fc(first_pur['lcoe'])),
    ])

    print(f'  ✓ Proposal saved: {os.path.basename(out_path)}')



# ═══════════════════════════════════════════════════════════════════════════
# MAIN RUNNER
# ═══════════════════════════════════════════════════════════════════════════

def generate_proposal(params):
    """
    params: {
      # Company-level (top-level, apply to all sites)
      company_name, abbreviation, prepared_for,
      # Site list — each site can override any project param
      sites: [
        {
          name, address, utility,       # display info
          system_kw, annual_kwh, cost_per_watt, itc_pct, bonus_dep_pct,
          rebate, cash_grants, other_incentives,
          ppa_rate, ppa_escalator, ppa_term, state, om_per_kw,
          utility_company, utility_rate, annual_consumption,
          capacity_tag, transmission_tag, utility_escalator,
          include_cap_trans, client_tax_rate,
          application_type, target_install_date,
        },
        ...
      ]
    }
    """
    co   = params['company_name']
    slug = re.sub(r'[^a-zA-Z0-9]','_', co)[:20]
    wdir = f'/home/claude/proposal_{slug}'
    os.makedirs(wdir, exist_ok=True)
    doc_out = os.path.join(wdir, f'CRP_Proposal_{slug}.docx')

    sites = params.get('sites', [])
    if not sites:
        raise ValueError('At least one site required in params["sites"]')

    # Install dateutil if needed
    try:
        from dateutil.relativedelta import relativedelta
    except ImportError:
        import subprocess as _sp
        _sp.run(['pip','install','python-dateutil','--break-system-packages','-q'])
        from dateutil.relativedelta import relativedelta

    print(f'\n{"="*64}')
    print(f'  CRP Solar Proposal — {co}')
    print(f'  {len(sites)} site(s): {", ".join(s.get("name","?") for s in sites)}')
    print(f'{"="*64}')

    all_site_results = []
    all_xl = []

    for si, site in enumerate(sites):
        sname = site.get('name', f'Site #{si+1}')
        print(f'\n  Site {si+1}: {sname}')

        # Merge top-level params with site-specific (site takes priority)
        site_p = {**params, **site}
        # target_install_date default: 12 months out
        if 'target_install_date' not in site_p:
            try:
                from dateutil.relativedelta import relativedelta as _rd
                target = date.today() + _rd(months=12)
                q = (target.month - 1) // 3 + 1
                site_p['target_install_date'] = f'Q{q} {target.year}'
            except: site_p['target_install_date'] = 'Q4 2026'

        xl_out = os.path.join(wdir, f'CRP_Financials_{slug}_site{si+1}.xlsx')
        all_xl.append(xl_out)

        print(f'  [1] Writing inputs & recalculating Excel...')
        ppa, pur = run_site_model(site_p, xl_out)

        print(f'  [2] Generating charts...')
        chart_dir = os.path.join(wdir, f'charts_site{si+1}')
        charts = make_charts(ppa, pur, site_p, chart_dir, sname)
        print(f'      ✓ {len(charts)} charts')

        all_site_results.append((ppa, pur, site_p, charts))

        # Print site summary
        irr_str = fp(pur['irr'])
        print(f'  Results:')
        print(f'    Purchase: {fd(pur["system_price"])} | Net {fd(pur["net_cost"])} | IRR {irr_str} | Payback {fyr(pur["payback"])}')
        print(f'    PPA:      Yr1 supply sav {fd(ppa["yr1_supply_sav"])} | 30yr {fd(ppa["total_30yr_sav"])}')

    print(f'\n  Building Word proposal...')
    build_proposal(params, all_site_results, doc_out)

    print(f'\n  Proposal: {doc_out}')
    for xl in all_xl: print(f'  Excel:    {xl}')
    print()

    return {'proposal_docx': doc_out, 'financials': all_xl,
            'site_results': all_site_results}


# ── Test run ───────────────────────────────────────────────────────────────
if __name__ == '__main__':
    try:
        from dateutil.relativedelta import relativedelta
    except ImportError:
        import subprocess as _sp
        _sp.run(['pip','install','python-dateutil','--break-system-packages','-q'])

    generate_proposal({
        # Company level
        'company_name':   'Thermo Fisher Scientific',
        'abbreviation':   'TFS',
        'prepared_for':   'Facilities Team',

        # Sites list
        'sites': [
            {
                'name':              'Marietta Plant',
                'address':           '1400 Shelby Drive, Marietta PA 17547',
                'utility':           'PPL Electric',
                # Project params
                'system_kw':         5420,
                'annual_kwh':        10_157_400,
                'cost_per_watt':     3.00,
                'itc_pct':           30,
                'bonus_dep_pct':     40,
                'rebate':            0,
                'cash_grants':       0,
                'other_incentives':  0,
                'ppa_rate':          0.085,
                'ppa_escalator':     1.0,
                'ppa_term':          25,
                'state':             'PA',
                'om_per_kw':         10.0,
                # Customer params
                'utility_company':   'PPL Electric',
                'utility_rate':      0.114,
                'annual_consumption':5_257_418,
                'capacity_tag':      152,
                'transmission_tag':  200,
                'utility_escalator': 3.0,
                'include_cap_trans': True,
                'client_tax_rate':   0.26,
                'application_type':  'Ground Mount',
                # target_install_date not set → auto 12 months
            },
        ],
    })


# ═══════════════════════════════════════════════════════════════════════════
# MULTI-SITE INSERTION — sites 3 through 8
# ═══════════════════════════════════════════════════════════════════════════

def _make_heading_para(doc, text, style_source_para):
    """Create a new paragraph with same style/formatting as source, with given text."""
    from copy import deepcopy
    from lxml import etree

    # Deep copy the source element to preserve all formatting (font, size, spacing, etc.)
    new_elem = deepcopy(style_source_para._element)

    # Clear all runs and set new text in the first run
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    for r in new_elem.findall(f'{{{W}}}r'):
        new_elem.remove(r)

    # Create a single run with the text
    r_elem = deepcopy(style_source_para._element.findall(f'{{{W}}}r')[0])
    # Set all text in this run
    for t in r_elem.findall(f'{{{W}}}t'):
        r_elem.remove(t)
    t_elem = etree.SubElement(r_elem, f'{{{W}}}t')
    t_elem.text = text
    t_elem.set('{http://www.w3.org/XML/1998/namespace}space', 'preserve')
    new_elem.append(r_elem)

    return new_elem


def _make_blank_table_copy(source_table):
    """
    Deep copy a table, clearing all value cells (col index 1).
    Row 0 (header) and col 0 (labels) are preserved.
    """
    from copy import deepcopy
    new_tbl = deepcopy(source_table._element)

    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    rows = new_tbl.findall(f'{{{W}}}tr')
    for ri, row in enumerate(rows):
        cells = row.findall(f'{{{W}}}tc')
        for ci, cell in enumerate(cells):
            if ci > 0 and ri > 0:  # clear value cells only (not header row or label col)
                for para in cell.findall(f'{{{W}}}p'):
                    for r in para.findall(f'{{{W}}}r'):
                        for t in r.findall(f'{{{W}}}t'):
                            t.text = ''
    return new_tbl


def _make_blank_para(style_source_para):
    """Create a blank paragraph matching source style."""
    from copy import deepcopy
    W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
    new_elem = deepcopy(style_source_para._element)
    for r in new_elem.findall(f'{{{W}}}r'):
        new_elem.remove(r)
    return new_elem


def _insert_before(body, ref_elem, new_elem):
    """Insert new_elem immediately before ref_elem in body."""
    children = list(body)
    idx = children.index(ref_elem)
    body.insert(idx, new_elem)


def insert_extra_site_sections(doc, extra_sites, all_site_results, n_sites):
    """
    For sites 3+ (indices 2, 3, ... n_sites-1):
    - Insert purchase section (heading + table + energy/srec lines + pro forma heading)
      before the PPA Site 1 heading element.
    - Insert PPA section (heading + PPA table) before Key Takeaways.
    Then fill all new tables with site data.

    extra_sites: list of (site_index, site_p, ppa, pur) tuples for sites 3+
    """
    if not extra_sites:
        return

    body = doc.element.body

    # ── Find anchor elements ────────────────────────────────────────────────
    ppa_s1_para = None
    key_takeaways_para = None
    energy_sav_para = None   # second occurrence (site 2 area)
    srec_30_para = None

    for para in doc.paragraphs:
        t = para.text
        if 'Power-Purchase-Agreement' in t and ppa_s1_para is None:
            ppa_s1_para = para
        if 'Key Takeaways' in t and key_takeaways_para is None:
            key_takeaways_para = para
    # Use energy/srec paras from site 2 area as style source
    energy_sav_paras = [p for p in doc.paragraphs if 'Total Energy Savings from Adopting Solar' in p.text]
    srec_paras = [p for p in doc.paragraphs if 'Total Value of Renewable Energy Credits' in p.text]
    energy_style_src = energy_sav_paras[-1] if energy_sav_paras else None
    srec_style_src   = srec_paras[-1]       if srec_paras       else None

    # Source tables for blank copies
    pur_tbl_src = doc.tables[2]   # Site 1 purchase — structure to copy
    ppa_tbl_src = doc.tables[4]   # Site 1 PPA — structure to copy
    pur_heading_src = None         # Style source for section headings
    ppa_heading_src = None

    for para in doc.paragraphs:
        if '2.0 System Purchase' in para.text and pur_heading_src is None:
            pur_heading_src = para
        if 'Power-Purchase-Agreement' in para.text and ppa_heading_src is None:
            ppa_heading_src = para

    new_pur_tables = []   # Track inserted purchase tables (in order of site)
    new_ppa_tables = []   # Track inserted PPA tables

    for si, site_p, ppa, pur in extra_sites:
        sname   = site_p.get('name', f'Site #{si+1}')
        sec_pur = si + 1           # e.g. site 3 → 4.0, site 4 → 5.0 ...
        # Purchase section number: site 1=2.0, 2=3.0, 3=4.0, N=(N+1).0
        pur_sec = si + 2
        # We'll fix all numbers after insertion via the main numbering logic

        # ── 1. Purchase block → insert before PPA S1 heading ─────────────
        ref = ppa_s1_para._element

        # Blank spacer paragraph
        _insert_before(body, ref, _make_blank_para(pur_heading_src))

        # Purchase heading: "X.0 System Purchase – SiteName"
        heading_text = f'{pur_sec}.0 System Purchase \u2013 {sname}'
        _insert_before(body, ref, _make_heading_para(doc, heading_text, pur_heading_src))

        # Purchase table (blank copy)
        new_pur_tbl_elem = _make_blank_table_copy(pur_tbl_src)
        _insert_before(body, ref, new_pur_tbl_elem)
        new_pur_tables.append(new_pur_tbl_elem)

        # Energy savings lines
        if energy_style_src:
            e_para = _make_heading_para(
                doc, f'Total Energy Savings from Adopting Solar  =  {fd(pur["energy_sav_30"])}',
                energy_style_src)
            _insert_before(body, ref, e_para)
        if srec_style_src:
            s_para = _make_heading_para(
                doc, f'Total Value of Renewable Energy Credits  =  {fd(pur["srec_30"])}',
                srec_style_src)
            _insert_before(body, ref, s_para)

        # Pro forma heading
        pf_text = f'{pur_sec}.1 System Purchase \u2013 Pro Forma \u2013 {sname}'
        _insert_before(body, ref, _make_blank_para(pur_heading_src))
        _insert_before(body, ref, _make_heading_para(doc, pf_text, pur_heading_src))
        _insert_before(body, ref, _make_blank_para(pur_heading_src))

        # ── 2. PPA block → insert before Key Takeaways ───────────────────
        ref_kt = key_takeaways_para._element
        ppa_sec = si + n_sites + 2  # formula: site_idx + n_sites + 2

        _insert_before(body, ref_kt, _make_blank_para(ppa_heading_src))
        ppa_heading_text = f'{ppa_sec}.0 Power-Purchase-Agreement \u2013 {sname}'
        _insert_before(body, ref_kt, _make_heading_para(doc, ppa_heading_text, ppa_heading_src))

        new_ppa_tbl_elem = _make_blank_table_copy(ppa_tbl_src)
        _insert_before(body, ref_kt, new_ppa_tbl_elem)
        new_ppa_tables.append(new_ppa_tbl_elem)
        _insert_before(body, ref_kt, _make_blank_para(ppa_heading_src))

    # ── Fill the new tables with site data ──────────────────────────────────
    # After all insertions, re-enumerate doc.tables to find our new ones
    all_tables = doc.tables
    new_pur_doc_tables = [t for t in all_tables if t._element in new_pur_tables]
    new_ppa_doc_tables = [t for t in all_tables if t._element in new_ppa_tables]

    for i, (si, site_p, ppa, pur) in enumerate(extra_sites):
        if i < len(new_pur_doc_tables):
            _fill_pur_table(new_pur_doc_tables[i], site_p, pur)
        if i < len(new_ppa_doc_tables):
            _fill_ppa_table(new_ppa_doc_tables[i], site_p, ppa)



# ═══════════════════════════════════════════════════════════════════════════
# IRR SENSITIVITY ANALYSIS — Uses actual CRP Investment Model via LibreOffice
# ═══════════════════════════════════════════════════════════════════════════

INTERNAL_INVESTMENT_MODEL = '/home/claude/internal_investment_template.xlsm'
RECALC_SCRIPT = '/mnt/skills/public/xlsx/scripts/recalc.py'

# ── PA Luminace SREC de-escalation proportions (Year 1 = 1.0) ───────────────
# Extracted from CRP_Investment_Model Portfolio Assumptions sheet, row 22
# Apply to current spot price to get year-by-year SREC revenue schedule
SREC_PROPORTIONS = {
    'PA': [
        1.000000, 0.972000, 0.924165, 0.876330, 0.828496,
        0.780661, 0.737134, 0.708908, 0.665382, 0.641464,
        0.613239, 0.565188, 0.524799, 0.519217, 0.493256,
        0.468594, 0.445164, 0.422906, 0.401761, 0.381673,
        0.362589, 0.344460, 0.327237, 0.310875, 0.295331,
        0.278216, 0.242777, 0.183607, 0.187279, 0.190745,
    ],
    # Other states: flat -4%/yr pending extraction from model
    'NJ': [max(0, 1.0 - 0.04 * i) for i in range(30)],
    'MD': [max(0, 1.0 - 0.04 * i) for i in range(30)],
    'VA': [max(0, 1.0 - 0.05 * i) for i in range(30)],
    'NY': [max(0, 1.0 - 0.04 * i) for i in range(30)],
    'MA': [max(0, 1.0 - 0.03 * i) for i in range(30)],
    'CT': [max(0, 1.0 - 0.04 * i) for i in range(30)],
    'DEFAULT': [max(0, 1.0 - 0.05 * i) for i in range(30)],
}


def _write_inv_model_inputs(site_p, ppa_rate_kwh, srec_yr1_mwh, xl_path):
    """Write project-specific inputs to Investment Model Quick Inputs section."""
    wb = load_workbook(xl_path, keep_vba=False)
    ws_as = wb['Assumptions Summary']
    ws_in = wb['Input']

    kw = float(site_p['system_kw'])
    mw = kw / 1000.0

    # ── Quick Inputs (Assumptions Summary E50-E56) ────────────────────────
    ws_as['E50'] = kw
    ws_as['E51'] = float(site_p['annual_kwh'])
    ws_as['E52'] = float(site_p['cost_per_watt'])
    ws_as['E53'] = float(site_p.get('ppa_term', 25))
    ws_as['E54'] = float(ppa_rate_kwh)                       # $/kWh
    ws_as['E55'] = float(site_p.get('ppa_escalator', 1.0)) / 100.0
    ws_as['E56'] = float(site_p.get('rebate', 0) or 0)

    # ── SREC custom price schedule ────────────────────────────────────────
    state = site_p.get('state', 'PA')
    props = SREC_PROPORTIONS.get(state, SREC_PROPORTIONS['DEFAULT'])
    if srec_yr1_mwh and srec_yr1_mwh > 0:
        ws_in['G388'] = 1   # Use custom REC schedule = TRUE
        for i, prop in enumerate(props[:30]):
            ws_in.cell(row=389 + i, column=7).value = float(srec_yr1_mwh) * prop
    else:
        ws_in['G388'] = 0   # Use built-in Luminace curve

    # ── Lease inputs ──────────────────────────────────────────────────────
    # Use density lookup to compute acres from app type if not supplied
    DENSITY_KW_AC = {
        'Ground (Fixed)': 340, 'Ground (Tracker)': 225,
        'Roof (Ballasted)': 512, 'Roof (Standing Seam)': 700,
        'Carport': 700, 'Ground Mount': 340,
        'Roof Mount': 512, 'Other': 340,
    }
    app = site_p.get('application_type', 'Ground Mount')
    density = DENSITY_KW_AC.get(app, 340)
    acres = float(site_p.get('acres', kw / density))
    acres_per_mw = acres / mw if mw > 0 else 5.0

    ws_in['G497'] = acres * 2500.0     # Lease Cost ($/yr)
    ws_in['G498'] = 2500.0             # Lease Cost ($/acre/yr)
    ws_in['G503'] = acres_per_mw       # Acres per MW

    wb.save(xl_path)
    wb.close()


def _read_pf_unlevered_irr(xl_path):
    """
    Read Unlevered IRR from Pro Forma column AE (Cash Flow / unlevered sponsor).
    Column AE = index 27 from col D (0-indexed) in the Pro Forma sheet.
    Computes IRR in Python from the model's actual annual cash flows.
    """
    wb = load_workbook(xl_path, data_only=True)
    ws = wb['Pro Forma']
    cfs = []
    for row in ws.iter_rows(min_row=5, max_row=53, min_col=4, max_col=31):
        ae = row[27].value   # column AE
        if ae is not None and ae != 0:
            try:
                cfs.append(float(ae))
            except (TypeError, ValueError):
                pass
    wb.close()

    if len(cfs) < 5:
        return float('nan')

    def _npv(r, cs):
        return sum(c / (1 + r) ** t for t, c in enumerate(cs))

    if _npv(0.0001, cfs) < 0:
        return float('nan')  # Can't achieve positive IRR

    lo, hi = 0.0001, 5.0
    for _ in range(100):
        mid = (lo + hi) / 2
        if _npv(mid, cfs) > 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2



def _run_libreoffice_popen(xl_path, timeout=195):
    """
    Run LibreOffice recalc via Popen with polling loop.
    Returns unlevered IRR (float) or nan on failure.
    Uses the macro installed at ~/.config/libreoffice/.../Module1.xba
    """
    from pathlib import Path
    abs_xl = str(Path(xl_path).absolute())
    cmd = [
        'soffice', '--headless', '--norestore',
        'vnd.sun.star.script:Standard.Module1.RecalculateAndSave'
        '?language=Basic&location=application',
        abs_xl,
    ]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            env=os.environ.copy())
    print(f"      LibreOffice PID={proc.pid}  (timeout={timeout}s)", flush=True)
    polls = timeout // 10 + 1
    for _ in range(polls):
        time.sleep(10)
        elapsed = time.time() - t0
        if proc.poll() is not None:
            print(f"      rc={proc.returncode}  t={elapsed:.0f}s", flush=True)
            break
        print(f"      t={elapsed:.0f}s…", flush=True)
    else:
        proc.terminate()
        print(f"      TIMEOUT after {timeout}s — terminated", flush=True)
        return float('nan')
    if proc.returncode != 0:
        return float('nan')
    return _read_pf_unlevered_irr(xl_path)


def analyze_irr_sensitivity(params, srec_yr1_per_mwh=0.0):
    """
    Calibrated IRR sensitivity — ONE Investment Model run, instant extrapolation.

    Workflow
    --------
    1. irr_engine (Python, instant): solve PPA at 10%, 11%, 12%, 14%
       using internal model constants (degradation, lease esc, O&M, asset life).
    2. ONE LibreOffice recalc at the Python 10%-target PPA → actual Investment
       Model IRR (includes bonus dep, tax equity, full Pro Forma formula chain).
    3. Calibration: delta = (irr_actual − 10%)  →  PPA correction using Python slope.
    4. Extrapolate 11%, 12%, 14% by shifting the calibrated 10% anchor with the
       Python model's slope (dPPA/dIRR).  Slope is accurate even when absolute
       level differs, because it's driven by generation, degradation, escalation.

    Total runtime: ~180–200 s (one LibreOffice recalc).

    Parameters
    ----------
    params            : standard CRP params dict
    srec_yr1_per_mwh  : SREC spot price $/MWh (Flett Exchange)

    Returns
    -------
    list of dicts: [{target_irr, ppa_rate, vs_utility, pct_below, source}]
    """
    import importlib, sys as _sys
    _sys.path.insert(0, '/home/claude')
    import irr_engine as _eng
    importlib.reload(_eng)

    if not os.path.exists(INTERNAL_INVESTMENT_MODEL):
        raise FileNotFoundError(
            f"Investment Model not found at {INTERNAL_INVESTMENT_MODEL}."
        )

    sites  = params.get('sites', [])
    if not sites:
        raise ValueError("No sites in params.")
    site_p = {**params, **sites[0]}
    state  = site_p.get('state', 'PA')
    util   = float(site_p.get('utility_rate', 0.10))

    # ── Estimate cap/trans from tags if present ────────────────────────────
    # Conservative PJM ATSI/FirstEnergy estimate; confirmed by financials template
    # on full proposal run.
    cap_trans_yr1 = 0.0
    if site_p.get('include_cap_trans'):
        cap_kw   = float(site_p.get('capacity_tag', 0))
        trans_kw = float(site_p.get('transmission_tag', 0))
        # PJM ATSI capacity ~$60/MW-day conservative midpoint
        cap_trans_yr1 = cap_kw * 60 * 365 / 1000 + trans_kw * 18

    print(f"\n  {'='*60}")
    print(f"  CRP IRR Sensitivity  —  Calibrated (1 model run)")
    print(f"  Company : {params.get('company_name','')}")
    print(f"  Site    : {sites[0].get('name','')}")
    print(f"  SREC    : ${srec_yr1_per_mwh:.2f}/MWh  ({state} Luminace curve)")
    if cap_trans_yr1:
        print(f"  Cap/Trans est: ${cap_trans_yr1:,.0f}/yr  (confirmed on full run)")
    print(f"  {'='*60}")

    # ── Step 1: Python estimates (instant) ────────────────────────────────
    print(f"\n  [1/2] Python engine: solving all four IRR targets…")
    model_assumptions = _eng.read_model_assumptions()
    py_results = _eng.analyze_irr_sensitivity(
        params,
        srec_yr1_per_mwh=srec_yr1_per_mwh,
        cap_trans_yr1=cap_trans_yr1,
        cap_trans_esc=0.03,
        model_assumptions=model_assumptions,
    )
    ppa_py = {r['target_irr']: r['ppa_rate'] for r in py_results}
    print(f"    10%=${ppa_py[0.10]:.4f}  11%=${ppa_py[0.11]:.4f}  "
          f"12%=${ppa_py[0.12]:.4f}  14%=${ppa_py[0.14]:.4f}")

    # Python slope: $/kWh per 1% additional IRR (used for calibrated extrapolation)
    slope = ppa_py[0.11] - ppa_py[0.10]   # per +1% IRR
    print(f"    Python slope: {slope*100:.4f}¢/kWh per 1% IRR")

    # ── Step 2: ONE LibreOffice run at py 10% estimate ────────────────────
    slug   = re.sub(r'[^a-zA-Z0-9]', '_', params.get('company_name', 'proj'))[:15]
    xl     = f'/home/claude/irr_cal_{slug}.xlsm'
    shutil.copy(INTERNAL_INVESTMENT_MODEL, xl)
    _write_inv_model_inputs(site_p, ppa_py[0.10], srec_yr1_per_mwh, xl)

    print(f"\n  [2/2] Investment Model recalc at PPA=${ppa_py[0.10]:.4f}…")
    irr_actual = _run_libreoffice_popen(xl, timeout=195)

    try:
        os.remove(xl)
    except Exception:
        pass

    # ── Step 3: Calibration ───────────────────────────────────────────────
    if not math.isnan(irr_actual):
        delta_irr      = irr_actual - 0.10          # how far actual is from 10%
        ppa_correction = delta_irr * slope          # $ to shift PPA anchor
        ppa_anchor     = ppa_py[0.10] - ppa_correction
        anchor_source  = 'Investment Model (calibrated)'
        print(f"    Actual IRR at ${ppa_py[0.10]:.4f} = {irr_actual*100:.2f}%")
        print(f"    Delta: {delta_irr*100:+.2f}%  →  PPA correction: {ppa_correction*100:+.4f}¢")
        print(f"    Calibrated 10% anchor: ${ppa_anchor:.4f}/kWh")
    else:
        ppa_anchor    = ppa_py[0.10]
        anchor_source = 'Python estimate (model read failed)'
        print(f"    ⚠  Could not read Investment Model IRR — using Python uncalibrated")

    # ── Step 4: Extrapolate all four targets ─────────────────────────────
    results = []
    for target in [0.10, 0.11, 0.12, 0.14]:
        py_delta  = ppa_py[target] - ppa_py[0.10]   # Python's relative shift
        ppa_final = ppa_anchor + py_delta
        vs        = util - ppa_final
        pct       = vs / util if util > 0 else 0
        src = anchor_source if target == 0.10 else 'Extrapolated (model-anchored slope)'
        results.append({
            'target_irr': target,
            'ppa_rate'  : round(ppa_final, 5),
            'vs_utility': round(vs, 5),
            'pct_below' : round(pct, 4),
            'source'    : src,
        })

    # ── Summary table ─────────────────────────────────────────────────────
    print(f"\n  {'─'*64}")
    print(f"  {'Target IRR':<12} {'PPA Rate':<16} {'vs Utility':<22} Source")
    print(f"  {'─'*64}")
    for r in results:
        vs    = r['vs_utility']
        sign  = f"-{abs(vs)*100:.2f}¢ below" if vs >= 0 else f"+{abs(vs)*100:.2f}¢ ABOVE"
        src_s = 'Model' if 'Model' in r['source'] else 'Extrap.'
        print(f"  {r['target_irr']*100:.0f}%          "
              f"${r['ppa_rate']:.4f}/kWh    {sign:<22}  {src_s}")
    print(f"  {'─'*64}\n")

    return results


