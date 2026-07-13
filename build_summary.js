const fs = require('fs');
const {
  Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell,
  WidthType, BorderStyle, AlignmentType, ShadingType, HeadingLevel
} = require('docx');

const P = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const f = P.f, d = P.d;
const isLease = P.deal === 'lease';

// ---- palette / sizing ----
const NAVY = '1F3A5F', TEAL = '2E7D6B', GREY = '555555', LIGHT = 'EEF2F5';
const HALF = 8;   // 4pt font unit; docx uses half-points

const noBorder = { top:{style:BorderStyle.NONE,size:0}, bottom:{style:BorderStyle.NONE,size:0},
  left:{style:BorderStyle.NONE,size:0}, right:{style:BorderStyle.NONE,size:0} };

function txt(t, o={}) {
  return new TextRun({ text: t, size: o.size||16, bold:!!o.bold, italics:!!o.i,
    color: o.color||'000000', font:'Calibri' });
}
function line(runs, o={}) {
  return new Paragraph({ children: runs, spacing:{after:o.after??20, before:o.before??0,
    line: o.line??220}, alignment:o.align });
}

// ---- header ----
const header = [
  new Paragraph({ spacing:{after:10}, children:[
    txt('CORAL REEF PARTNERS', {size:15, bold:true, color:GREY})]}),
  new Paragraph({ spacing:{after:4}, children:[
    txt('Investment Committee Summary', {size:26, bold:true, color:NAVY})]}),
  new Paragraph({ spacing:{after:60}, border:{bottom:{style:BorderStyle.SINGLE,size:12,color:TEAL}},
    children:[ txt(`${P.project_name}  ·  ${P.market}  ·  ` , {size:16, color:GREY}),
      txt(isLease ? 'Land/Roof Lease (Community Solar)' : 'System Purchase / PPA',
          {size:16, bold:true, color:TEAL}),
      txt(`  ·  ${P.generated}`, {size:16, color:GREY}) ]}),
];

// ---- financial table helpers ----
function kvRow(k, v, o={}) {
  const shade = o.shade ? { fill: LIGHT, type: ShadingType.CLEAR, color:'auto' } : undefined;
  return new TableRow({ children:[
    new TableCell({ width:{size:2400,type:WidthType.DXA}, borders:noBorder, shading:shade,
      margins:{top:20,bottom:20,left:80,right:40},
      children:[ new Paragraph({children:[txt(k,{size:15,color:GREY})]}) ]}),
    new TableCell({ width:{size:2400,type:WidthType.DXA}, borders:noBorder, shading:shade,
      margins:{top:20,bottom:20,left:0,right:80},
      children:[ new Paragraph({children:[txt(v,{size:15,bold:!!o.bold,
        color:o.color||'000000'})]}) ]}),
  ]});
}

function twoColTable(leftRows, rightRows) {
  const n = Math.max(leftRows.length, rightRows.length);
  const rows = [];
  for (let i=0;i<n;i++){
    const L = leftRows[i]||['',''], R = rightRows[i]||['',''];
    const shade = (i%2===1) ? {fill:LIGHT,type:ShadingType.CLEAR,color:'auto'} : undefined;
    const cell = (k,v,vb)=> [
      new TableCell({width:{size:1750,type:WidthType.DXA},borders:noBorder,shading:shade,
        margins:{top:16,bottom:16,left:80,right:20},
        children:[new Paragraph({children:[txt(k,{size:14,color:GREY})]})]}),
      new TableCell({width:{size:1550,type:WidthType.DXA},borders:noBorder,shading:shade,
        margins:{top:16,bottom:16,left:0,right:40},
        children:[new Paragraph({children:[txt(v,{size:14,bold:!!vb})]})]}),
    ];
    rows.push(new TableRow({children:[...cell(L[0],L[1],L[2]), ...cell(R[0],R[1],R[2])]}));
  }
  return new Table({ width:{size:6600,type:WidthType.DXA},
    columnWidths:[1750,1550,1750,1550], borders:noBorder, rows });
}

function sectionHead(t){
  return new Paragraph({ spacing:{before:80,after:20},
    children:[ txt(t.toUpperCase(), {size:16, bold:true, color:NAVY}) ]});
}

// ---- RETURNS band (headline) ----
const returnsBand = new Table({ width:{size:9360,type:WidthType.DXA},
  columnWidths:[1872,1872,1872,1872,1872],
  borders:noBorder,
  rows:[ new TableRow({ children:
    [['IRR (asset life)',f.irr],['MOIC',f.moic],['Payback',f.payback],
     ['5-Yr Cash Yield',f.cy5],['10-Yr Cash Yield',f.cy10]].map(([k,v])=>
      new TableCell({ width:{size:1872,type:WidthType.DXA},
        shading:{fill:NAVY,type:ShadingType.CLEAR,color:'auto'},
        margins:{top:60,bottom:60,left:60,right:60}, borders:noBorder,
        children:[
          new Paragraph({alignment:AlignmentType.CENTER,spacing:{after:10},
            children:[txt(v,{size:24,bold:true,color:'FFFFFF'})]}),
          new Paragraph({alignment:AlignmentType.CENTER,
            children:[txt(k,{size:12,color:'DCE6F0'})]}),
        ]}))
  })]
});

// ---- PROJECT + COMMERCIAL columns ----
const projLeft = [
  ['System Size', f.kw, true],
  ['Nameplate', f.mw],
  ['Year-1 Gen', f.yr1_gen],
  ['Lifetime Gen', f.life_gen],
  ['Degradation', f.deg],
  ['Useful Life', f.life],
];
const commercialRight = isLease ? [
  ['Land Area', `${f.acres} ac`, true],
  ['Lease (30-yr eq.)', f.per_acre_30],
  ['EPC', f.epc_w],
  ['Total CapEx', f.total_capex],
  ['Utility Rebate', f.rebate],
  ['Sale Year', f.sale_yr],
] : [
  ['PPA Rate', f.ppa_rate, true],
  ['PPA Escalator', f.ppa_esc],
  ['PPA Term', f.ppa_len],
  ['EPC', f.epc_w],
  ['Total CapEx', f.total_capex],
  ['Utility Rebate', f.rebate],
];

// ---- FINANCIALS (lifetime) + SCHEDULE columns ----
const finLeft = [
  ['Lifetime Revenue', f.life_rev, true],
  ['ITC (transferred)', f.life_itc],
  ['REC/SREC', f.life_rec],
  ['State Rebate', f.life_rebate],
  ['Lifetime EBITDA', f.life_ebitda, true],
];
const schedRight = [
  ['NTP', f.ntp, true],
  ['COD', f.cod],
  ['Debt (rate/amort)', `${f.debt_rate} / ${f.amort}`],
  ['DSCR', f.dscr],
  ['OpEx + Insurance', f.life_opex],
];

// ---- CONSIDERATIONS (adaptive) ----
const commonRisks = [
  'Interconnection queue timing and utility upgrade cost allocation are the primary schedule risks; confirm study status before IC approval.',
  'ITC transfer market pricing and buyer credit quality affect realized proceeds ~0.5 yr post-COD.',
  'MACRS 5-yr depreciation on 85% basis assumes 30% ITC with 50% haircut; verify domestic-content / energy-community adders are not double-counted.',
];
const leaseRisks = [
  `Host lease is a fixed operating cost escalating annually; confirm ${f.acres}-acre site control, title, and setback/zoning before NTP.`,
  'Community-solar subscription fill rate and churn drive revenue; underwrite conservative subscriber ramp.',
  'PA community solar program status / enabling legislation remains a policy dependency — monitor PUC dockets for enrollment cap and REC-value changes.',
];
const ppaRisks = [
  `Offtaker credit and ${f.ppa_len} PPA tenor concentrate revenue risk on a single counterparty; require credit support or step-in rights.`,
  'PPA escalator vs utility retail-rate trajectory determines savings durability; stress-test against flat utility rates.',
  'PA SREC/AEPS pricing (Luminace de-escalation curve) is a merchant-exposed revenue line — sensitivity to SREC floor should be shown to IC.',
];
const risks = [...(isLease?leaseRisks:ppaRisks), ...commonRisks];

const bullets = risks.map(r => new Paragraph({
  spacing:{after:24,line:210}, indent:{left:180,hanging:150},
  children:[ txt('▪  ', {size:14,color:TEAL}), txt(r,{size:14,color:'222222'}) ]
}));

// ---- assemble ----
const doc = new Document({ sections:[{
  properties:{ page:{ size:{width:12240,height:15840},
    margin:{top:720,bottom:600,left:900,right:900} } },
  children:[
    ...header,
    returnsBand,
    sectionHead('Project'),
    twoColTable(projLeft, commercialRight),
    sectionHead('Financials & Schedule'),
    twoColTable(finLeft, schedRight),
    sectionHead('Development & Implementation Considerations'),
    ...bullets,
  ]
}]});

Packer.toBuffer(doc).then(buf=>{
  fs.writeFileSync(P.out, buf);
  console.log('docx built');
});
