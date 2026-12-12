# Cooling-as-a-Service Financial Model: Hotel Chiller Retrofit in Cancún, Mexico (Excel + Python)

A project-finance model of **Cooling-as-a-Service (CaaS)** for a 400-room beach resort in Cancún: a provider (SPV) installs, owns, operates and maintains a high-efficiency 400 TR chiller and sells cooling to the hotel per unit, instead of the hotel buying the machine. The model compares three options for the hotel, sizes the SPV's debt on a DSCR covenant, stress-tests the deal, quantifies how a **partial credit guarantee** and a **concessional tranche** change the price of cooling, and runs a **10,000-path Monte Carlo** in a Python twin that reconciles with Excel to the cent.

> **Illustrative portfolio project based on public benchmarks** (mainly the Global Innovation Lab for Climate Finance's *Cooling as a Service – Instrument Analysis*, 2019). Not a real client or transaction.

## Executive summary

Replacing the hotel's 1.30 kW/TR legacy chiller with a 0.65 kW/TR unit halves the chiller's electricity use, saving **20.9 GWh** and avoiding **9,265 tCO2** over 15 years. CAPEX is **US$741,984**. Under CaaS the hotel pays a fixed **US$40.77 per TR per month** plus **US$0.154 per TRh** (indexed to the tariff). It pays no CAPEX and saves **34.3%** versus keeping the old chiller (NPV at 10%). The SPV borrows **US$407,932** (55% gearing), sized at a **1.30x minimum DSCR**. It earns an **18.0% equity IRR** and a 15.2% project IRR, with a **minimum DSCR of 1.34x**.

With purely commercial debt, CaaS costs the hotel **+7.6%** more than buying the chiller with a 15% loan. **A 50% partial credit guarantee cuts the fee to US$37.31 (−8.5%) and the premium to +4.4%; adding a concessional tranche cuts it to US$35.50 and +2.7%.** De-risking lowers the cost of capital, and that lowers the price of cooling. In the Monte Carlo, using the guarantee to keep the fee and loan unchanged instead lifts the P50 equity IRR from 12.7% to 14.3% and cuts the probability of a minimum DSCR below 1.20x from 40.2% to 26.5%.

## How the money flows

```mermaid
flowchart LR
    H[Hotel<br/>Cancún resort] -- "fixed fee US$/TR/month<br/>+ variable fee US$/TRh" --> S[CaaS provider SPV<br/>owns & operates chiller]
    S -- "cooling (TRh)" --> H
    S -- "pays electricity" --> U[CFE utility]
    L[Commercial lender] -- "loan US$408k" --> S
    S -- "debt service<br/>min DSCR 1.30x" --> L
    E[Equity investor] -- "equity US$334k" --> S
    S -- "dividends, target IRR 18%" --> E
    G[Guarantor<br/>e.g. philanthropic / DFI] -. "50% partial credit guarantee" .-> L
    S -. "guarantee fee 1% p.a." .-> G
```

## Repository

```
caas-hotel-cancun-financial-model/
├── README.md
├── model/CaaS_Hotel_Cancun.xlsx     ← the Excel model (11 sheets, live formulas, data tables)
├── notebooks/monte_carlo.ipynb      ← Python twin, reconciliation with Excel, 10,000-run Monte Carlo
├── src/caas_model.py                ← vectorised cash-flow functions (mirror the Excel sheets)
├── figures/                         ← charts used below and in the Excel dashboard
└── requirements.txt
```

### Run it (VS Code)

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

Open the folder in VS Code, open `notebooks/monte_carlo.ipynb`, choose the `.venv` kernel and click **Run All** (it takes about 10 seconds). Open the Excel file in **Microsoft Excel**: the Sensitivity and Scenarios sheets use What-If Data Tables, which Excel calculates on open.

## Excel model structure 

| Sheet | What it does |
|---|---|
| Cover | Purpose, sheet map, colour code (blue inputs · black formulas · green links · red imported values), key decisions, limitations |
| Dashboard | 8 KPI tiles, 4 live charts, Monte Carlo summary |
| Inputs | 50+ assumptions with unit, source and Base/Downside/Upside values; `INDEX` scenario switch; risk multipliers |
| Technical | Cooling demand (TRh), electricity legacy vs new, savings, CO2 |
| Customer | Hotel's cost under A (status quo), B (buy with loan), C (CaaS); NPV; levelised cost of cooling |
| SPV | Revenue → OPEX → EBITDA → tax → **CFADS**; payment-default switch |
| Debt | Debt sized on min DSCR (unlevered-tax CFADS avoids circularity); annuity schedule; DSCR per year; loan locked at financial close |
| Returns | Project/equity IRR and NPV, payback, discounted payback; Goal Seek on the fee |
| Sensitivity | Live Data Tables: tornado (8 drivers ±20%) on equity IRR and min DSCR; 3 two-way grids |
| Scenarios | Base/Downside/Upside + 6 stress tests in one live Data Table, with the lenders' covenant status |
| Blended | Commercial vs 50% PCG vs PCG + concessional tranche: debt, DSCR, fee, hotel cost |

## Key results (base case)

| Metric | Value |
|---|---|
| CAPEX | US$741,984 |
| CaaS fixed fee / variable fee (year 1) | US$40.77 per TR per month / US$0.1538 per TRh |
| Hotel NPV of cost @10%: status quo / buy / CaaS | US$6,410,976 / US$3,912,955 / US$4,210,926 |
| Hotel saving with CaaS vs status quo | 34.3% |
| CaaS vs buying (commercial debt) | +7.6% (break-even fee US$32.61) |
| SPV debt / gearing | US$407,932 / 55% |
| Min / average DSCR | 1.34x / 1.48x |
| Project IRR / NPV @12% | 15.2% / US$121,677 |
| Equity IRR | 18.0% |
| Payback (simple / discounted @12%) | 5.5 / 9.9 years |
| Electricity saved / CO2 avoided (15 years) | 20.9 GWh / 9,265 tCO2 |

![CFADS vs debt service](figures/dscr_profile.png)

### Financing structures: what de-risking does to the price of cooling

| Structure | All-in rate | Tenor | Fee for 18% equity IRR | Debt (gearing) | Min DSCR | Equity IRR | Hotel cost vs buying |
|---|---|---|---|---|---|---|---|
| S1 Commercial loan | 15.00% | 7 | $40.77 | US$407,932 (55%) | 1.34x | 18.0% | +7.6% |
| S2 50% partial credit guarantee | 12.63% | 10 | $37.31 | US$461,330 (62%) | 1.33x | 18.0% | +4.4% |
| S3 PCG + 25% concessional tranche | 10.22% | 10 | $35.50 | US$481,318 (65%) | 1.33x | 18.0% | +2.7% |

![Fee by structure](figures/fee_by_structure.png)

### Scenarios and stress tests (fee fixed, loan locked at US$407,932)

| Case | Hotel saves vs status quo | CaaS vs buying | SPV equity IRR | Min DSCR | Lenders |
|---|---|---|---|---|---|
| Base | 34.3% | +7.6% | 18.0% | 1.34x | OK |
| Downside scenario | 23.5% | -7.5% | 4.3% | 1.10x | breach (<1.30x) |
| Upside scenario | 39.0% | +18.2% | 47.4% | 1.63x | OK |
| Demand −30% (tourism shock) | 29.3% | +8.4% | 17.0% | 1.31x | OK |
| Electricity price +50% | 38.7% | +6.9% | 19.7% | 1.40x | OK |
| CAPEX +25% | 34.3% | +1.7% | 11.5% | 1.38x | OK |
| MXN −20% (FX ×1.25) | 31.3% | +8.1% | 17.3% | 1.32x | OK |
| Hotel payment default, year 4 | 34.3% | +7.6% | 12.5% | -0.57x | debt default (<1.00x) |
| Combined: demand −30% + default yr 4 | 29.3% | +8.4% | 11.7% | -0.57x | debt default (<1.00x) |

**Reading:** with a fixed fee, the **provider** absorbs cost, efficiency and demand shocks, and the hotel keeps most of its saving. That is the risk transfer CaaS promises. A 12-month payment default breaks the covenant in that year: this is the gap a debt-service reserve account or a partial credit guarantee is designed to fill.

### What drives the provider's return

![Tornado](figures/tornado_equity_irr.png)

Chiller efficiency and CAPEX dominate. Electricity price and demand barely matter to the SPV, because the variable fee passes the tariff through: the SPV only keeps the margin between the contractual 0.70 kW/TR and the actual ~0.65 kW/TR.

### Monte Carlo (10,000 runs)

Uncertain inputs: electricity escalation (normal), occupancy (beta), load factor, CAPEX and chiller efficiency (triangular), MXN/USD (log-normal random walk), and hotel payment default (Bernoulli, 2% per year). The fee and the loan are fixed at financial close. All cases share the same random draws.

| Metric | S1 Commercial | S2a PCG, same fee | S2b PCG, lower fee |
|---|---|---|---|
| Equity IRR - P10 | 5.4% | 5.6% | -0.5% |
| Equity IRR - P50 | 12.7% | 14.3% | 10.9% |
| Equity IRR - P90 | 18.6% | 21.3% | 18.8% |
| P(min DSCR < 1.20x) | 40.2% | 26.5% | 50.2% |
| P(project NPV @12% < 0) | 50.1% | 50.1% | 74.2% |
| P(debt-service shortfall) | 31.0% | 29.4% | 38.5% |
| Expected PV of lender loss (US$) | US$15,501 | US$8,262 | US$10,011 |

![Monte Carlo](figures/mc_equity_irr_hist.png)

S2a uses the guarantee to make the project **safer** (same fee and loan, cheaper and longer debt). S2b uses it to make cooling **cheaper** for the hotel (fee −8.5%, larger loan). The guarantee buys one or the other in full, not both. The P50 sits below the base case because the risks are asymmetric: overruns and underperformance are more likely than the reverse. In a real deal that argues for supplier performance guarantees and a debt-service reserve.

![CDF and DSCR](figures/mc_cdf_and_dscr.png)

## Key assumptions and sources

| Input | Value | Source / note |
|---|---|---|
| Plant size | 400 TR (⅓ of CFL's 1,200 TR Mexico case) | CFL *Cooling as a Service – Instrument Analysis* (2019) |
| Equipment / installation | US$1,083 / 333 per TR (2019), × CPI 1.31 | CFL; US BLS CPI-U |
| Efficiency legacy / new | 1.30 / 0.65 kW/TR (new seasonal = assumption) | CFL; ERIA hotel audit (0.575 kW/TR full load) |
| Maintenance | CFL US$200k + 60k per year for 1,200 TR, ÷3 | CFL |
| Electricity price | MXN 4.09/kWh, +5%/yr (escalation = assumption) | GlobalPetrolPrices, Mexico business price, Dec 2025 |
| FX | 18.62 MXN/USD, peso −1.5%/yr | Banxico FIX, 11 Nov 2026; depreciation = assumption |
| Occupancy | 70% (60–74% range) | Sectur / Sedetur 2024–26 |
| Grid emission factor | 0.444 tCO2/MWh | SEMARNAT, national grid 2024 |
| Discount rates / loan / tax / residual | 10% hotel, 12% provider, 15% loan (7 yrs), 30% tax, 10% residual | CFL |
| Guarantee | 50% cover; guaranteed tranche 9.25% (Banxico 6.25% + 3 pp); fee 1% p.a.; tenor 10 yrs | CFL (cover); MIGA ~1% p.a. (IMF WP/25/002); rest = assumptions |
| Concessional tranche | 25% of debt at 3% | Assumption (illustrative) |
| Min DSCR / lock-up | 1.30x / 1.10x | Project-finance practice |

Every input in the workbook carries an **S** (sourced) or **A** (assumption) tag and a source note.

## Limitations

- **Illustrative data:** public benchmarks scaled to a hypothetical hotel. There is no real counterparty, site survey or metering data.
- **Annual periods.** Tax is simplified: no loss carry-forward, untaxed residual value, straight-line 10-year depreciation.
- **Hotel view is pre-tax.** Status quo assumes no major overhaul of the old chiller over 15 years.
- **Debt is modelled in US$** while costs are partly in MXN. A real deal would need an FX hedge or local-currency debt. The guarantee fee is folded into an all-in rate.
- **Debt is a level annuity.** A sculpted repayment would raise debt capacity, and there's no DSRA or cash sweep.
- **Monte Carlo distributions are assumptions,** drawn independently (no correlation between occupancy and FX, for example). The default model is simple: one lost year per event.
- **Refrigerant (HFC) leakage emissions are not included.** CaaS would add further CO2e savings.

## Author

Ricardo Evans López — MSc Business & Economics (Data Science & Computational Economics), University of Basel · [github.com/RickEvans77](https://github.com/RickEvans77)
