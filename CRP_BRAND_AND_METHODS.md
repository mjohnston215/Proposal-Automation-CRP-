# Coral Reef Partners — brand palette & standing methods (updated 2026-12-01)

## Brand colors (Miles, 2026-12-01)
| Swatch | Hex | Role |
|---|---|---|
| CRP Blue | `#14649c` | Primary brand color: links, primary buttons |
| CRP Orange (sand) | `#e3b47c` | "CRP orange" — highlight for every interactive tool (Proposal Generator, Utility Bill Breakdown, Pricing & Rate Trends, uploads). Orange *text* uses the deeper shade `#b07a3c` for readability. |
| CRP Navy | `#2d3449` | Body text, nav labels, dark surfaces |
| CRP Coral | `#f0544f` | Sparing accent (e.g. Prime Roof Candidates) |
| CRP Sage | `#c6d8d3` | Soft backgrounds, dividers |
| CRP Cream | `#fdf0d5` | Light panels / interactive-page banners |

## ACOP (avoided cost of power)
- Customer basis: 1–5 GWh/yr band; priced at 2.5 GWh/yr (~634 kW), secondary, default supply. Many customers are larger — this is the measuring baseline.
- Why 1–5 GWh holds up (from the 50 tariffs read): most utilities' large/medium secondary general-service class tops out at ~1,000 kW (ComEd, Ameren, Pepco, APCo, Eversource CT/NH, O&R, CMP, Duke Progress) and starts at ~100–400 kW; fixed default supply ends at 100 kW (PA), 300 (O&R), 500 (NJ, Con Ed, CT) or 600 kW PLC (MD). At CRP's typical load factors (manufacturing 0.46–0.56, food 0.60) 1,000 kW ≈ 4.0–5.3 GWh/yr and 200 kW ≈ 0.8–1.0 GWh/yr — i.e. 1–5 GWh is the "large secondary" tier. Next build: a second ACOP tier for ≥1,000 kW / primary voltage (~5–20 GWh/yr).
- Counted: volumetric (per-kWh) charges only — default supply + per-kWh transmission + per-kWh distribution + per-kWh riders. Excluded: $/kW demand, customer, capacity/transmission tag charges, taxes.
- Supply: fixed default price for the class; where the class is hourly-priced, the nearest fixed default price (flagged ⏱). Seasonal quarterly prices are annualized (MA); December monthly prices in RI/NH are flagged as winter-high.
- Marginal rule (Miles 2026-12-01): tiered/block per-kWh charges are priced at the block the last kWh falls in.
- EIA Form 861 (2025 avg revenue/kWh, commercial bundled) is shown only as a linked comparison — median 5.4¢ above the tariff ACOP because it averages all commercial sizes and folds in demand/customer charges.

## Load factor (replaces the flat 45%)
Peak kW = annual kWh ÷ (LF × 8,760). Screening values by business type (DOE ITAC, NREL ComStock, DOE reference buildings, ORNL, E3): see research/acop/load_factors.json. Highlights: mfg 1-shift 0.35 · 2-shift 0.46 · 24x5 0.56 · 24x7 0.69 · food 0.60 · cold storage 0.55 · dry warehouse 0.30 · DC multi-shift 0.55 · data center 0.85 · hospital 0.60 · hotel 0.50 · office 0.35 · K-12 0.22 · campus 0.60 · big-box 0.28 · grocery 0.56 · water/wastewater 0.66. Electric heat roughly halves LF. Bills / interval data always win.

## Prime Roof Candidates
Value per kWh = tariff ACOP + state incentive (¢/kWh). Prime = ≥25¢ and a confirmed ≥100k sq ft roof, or a multi-site company in those territories (roofs to confirm). Strong = 20–25¢ with a confirmed ≥100k sq ft roof.
