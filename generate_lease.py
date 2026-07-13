#!/usr/bin/env python3
"""
CRP Solar Lease Option Term Sheet Generator
============================================
Self-contained: only requires lxml (pip install lxml)
Template file: CRP_Solar_Lease_Option_-_Template.docx (same directory)

Usage:
  python generate_lease.py params.json
  python generate_lease.py  (reads JSON from stdin)
"""

import sys, json, os, re, zipfile, shutil
from copy import deepcopy
from io import BytesIO

try:
    from lxml import etree
except ImportError:
    print("ERROR: lxml not installed. Run: pip install lxml")
    sys.exit(1)

# ── Namespace helpers ──────────────────────────────────────────────────────
W_NS = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML_NS = 'http://www.w3.org/XML/1998/namespace'
NS = {'w': W_NS}

def wtag(name):
    return f'{{{W_NS}}}{name}'

def get_t(run):
    t = run.find(wtag('t'))
    return (t.text or '') if t is not None else ''

def set_t(run, text):
    t = run.find(wtag('t'))
    if t is None:
        t = etree.SubElement(run, wtag('t'))
    t.text = text
    space_key = f'{{{XML_NS}}}space'
    if text and (text[0] == ' ' or text[-1] == ' '):
        t.set(space_key, 'preserve')
    elif space_key in t.attrib:
        del t.attrib[space_key]

def rpr_sig(run):
    rpr = run.find(wtag('rPr'))
    return etree.tostring(rpr, encoding='unicode') if rpr is not None else ''

def is_highlighted(run):
    rpr = run.find(wtag('rPr'))
    if rpr is None:
        return False
    return rpr.find(wtag('highlight')) is not None

# ── Run merging ────────────────────────────────────────────────────────────
def merge_runs_in_paragraph(para):
    """Merge consecutive runs with identical rPr formatting."""
    children = list(para)
    i = 0
    while i < len(children) - 1:
        cur = children[i]
        if cur.tag != wtag('r'):
            i += 1
            continue
        j = i + 1
        while j < len(children):
            nxt = children[j]
            if nxt.tag != wtag('r'):
                break
            if rpr_sig(cur) == rpr_sig(nxt):
                set_t(cur, get_t(cur) + get_t(nxt))
                para.remove(nxt)
                children.pop(j)
            else:
                break
        i += 1

def merge_all_runs(tree):
    for para in tree.iter(wtag('p')):
        merge_runs_in_paragraph(para)

# ── Math helpers ───────────────────────────────────────────────────────────
def fmt(n):
    return f"{n:,.0f}"

def compute_total(rate, acres, esc_pct, years):
    yr1 = rate * acres
    total = 0.0
    r = esc_pct / 100
    for y in range(years):
        total += yr1 * ((1 + r) ** y)
    return total

_ONES = ["", "one", "two", "three", "four", "five", "six", "seven", "eight",
         "nine", "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen",
         "sixteen", "seventeen", "eighteen", "nineteen"]
_TENS = ["", "", "twenty", "thirty", "forty", "fifty", "sixty", "seventy",
         "eighty", "ninety"]

def num_words(n):
    if n < 20:   return _ONES[n]
    if n < 100:  return _TENS[n//10] + ('-' + _ONES[n%10] if n%10 else '')
    if n < 1000: return _ONES[n//100] + ' hundred' + (' ' + num_words(n%100) if n%100 else '')
    return str(n)

def xml_esc(s):
    return s.replace('&','&amp;').replace('<','&lt;').replace('>','&gt;').replace('"','&quot;')

# ── Core substitution ──────────────────────────────────────────────────────
def substitute(tree, params):
    acres       = float(params['acres'])
    rate        = float(params['rate_per_acre'])
    esc         = float(params['escalation_pct'])
    lease_yrs   = int(params.get('lease_term_years', 25))
    opt_months  = int(params.get('option_term_months', 24))
    ext_opts    = int(params.get('extension_options', 2))
    ext_yrs     = int(params.get('extension_years', 5))
    option_fee  = float(params['option_fee'])
    landlord    = params['landlord_name'].strip()
    prop_addr   = params['property_address'].strip()
    acres_int   = int(round(acres))
    year1       = rate * acres
    total       = compute_total(rate, acres, esc, lease_yrs)
    sq_ft       = int(acres * 43560)
    esc_str     = f"{esc:.0f}" if esc == int(esc) else str(esc)

    # Walk all highlighted runs in document order, replace in sequence
    highlighted = []
    for para in tree.iter(wtag('p')):
        for run in para.findall(wtag('r')):
            if is_highlighted(run):
                highlighted.append(run)

    # After merging, the highlighted runs map to:
    # 0: Ken Deal (header)        → landlord
    # 1: Ken Deal (body)          → landlord
    # 2: 907 Matlick... full addr → prop_addr
    # 3: 100 (option fee)         → option_fee
    # 4: $1,500 (rate)            → $rate
    # 5: 23 (acres)               → acres_int
    # 6: 34,500 (year1)           → year1
    # 7: 3 (escalation)           → esc
    # 8: 1,257,845 (total)        → total
    # 9: 1,500 (variability)      → rate
    # 10: 975,000 (sq ft)         → sq_ft
    # 11: Ken Deal (signature)    → landlord
    # 12: 907 Matlick... (sig)    → prop_addr

    replacements = [
        landlord,                   # 0
        landlord,                   # 1
        prop_addr,                  # 2
        fmt(option_fee),            # 3
        f"${fmt(int(rate))}",       # 4
        str(acres_int),             # 5
        fmt(year1),                 # 6
        esc_str,                    # 7
        fmt(total),                 # 8
        fmt(int(rate)),             # 9
        fmt(sq_ft),                 # 10
        landlord,                   # 11
        prop_addr,                  # 12
    ]

    for i, (run, val) in enumerate(zip(highlighted, replacements)):
        set_t(run, val)

    # ── Non-highlighted text substitutions ──
    # "Total Base Rent (Initial 25-Year Term):" label
    # "Twenty-five (25) years" lease term
    # Extension clause
    for para in tree.iter(wtag('p')):
        for run in para.findall(wtag('r')):
            t = run.find(wtag('t'))
            if t is None or not t.text:
                continue
            txt = t.text

            if 'Initial 25-Year Term' in txt:
                t.text = txt.replace('Initial 25-Year Term', f'Initial {lease_yrs}-Year Term')

            if lease_yrs != 25 and 'Twenty-five (25) years' in txt:
                w = num_words(lease_yrs).capitalize()
                t.text = txt.replace('Twenty-five (25) years', f'{w} ({lease_yrs}) years')

            if (ext_opts != 2 or ext_yrs != 5) and 'two (2) additional five (5) year extension' in txt:
                ew = num_words(ext_opts)
                eyw = num_words(ext_yrs)
                t.text = txt.replace(
                    'two (2) additional five (5) year extension',
                    f'{ew} ({ext_opts}) additional {eyw} ({ext_yrs}) year extension'
                )

            if opt_months != 24:
                mw = num_words(opt_months).capitalize()
                if 'Twenty-four (24) months from the Effective Date' in txt:
                    t.text = txt.replace('Twenty-four (24) months from the Effective Date',
                                         f'{mw} ({opt_months}) months from the Effective Date')
                if 'twenty-four (24) months to complete construction' in txt:
                    t.text = txt.replace('twenty-four (24) months to complete construction',
                                         f'{num_words(opt_months)} ({opt_months}) months to complete construction')

# ── Main ───────────────────────────────────────────────────────────────────
def generate(params, template_path=None, output_path=None):
    if template_path is None:
        here = os.path.dirname(os.path.abspath(__file__))
        template_path = os.path.join(here, 'CRP_Solar_Lease_Option_-_Template.docx')
    if not os.path.exists(template_path):
        raise FileNotFoundError(f"Template not found: {template_path}")

    # Load all files from zip
    with zipfile.ZipFile(template_path, 'r') as zin:
        info_list = zin.infolist()
        files = {info.filename: zin.read(info.filename) for info in info_list}

    # Parse and process document.xml
    doc_bytes = files['word/document.xml']
    tree = etree.fromstring(doc_bytes)
    merge_all_runs(tree)
    substitute(tree, params)

    # Serialise back
    xml_out = etree.tostring(tree, xml_declaration=True, encoding='UTF-8', standalone=True)
    files['word/document.xml'] = xml_out

    # Write output docx
    if output_path is None:
        slug = re.sub(r'[^a-zA-Z0-9]', '_', params['landlord_name'])
        output_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                   f'CRP_Lease_Option_{slug}.docx')

    buf = BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED) as zout:
        for info in info_list:
            zout.writestr(info, files[info.filename])
    with open(output_path, 'wb') as f:
        f.write(buf.getvalue())

    return output_path


if __name__ == '__main__':
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            params = json.load(f)
    else:
        params = json.load(sys.stdin)
    out = generate(params)
    print(f"✓ Generated: {out}")
