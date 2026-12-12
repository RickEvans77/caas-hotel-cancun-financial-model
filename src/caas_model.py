"""
Cooling-as-a-Service (CaaS) financial model - Python mirror of the Excel workbook
==============================================================================

Hotel chiller retrofit in Cancun, Mexico. Three options for the hotel:
    A  keep the legacy chiller (status quo)
    B  buy a high-efficiency chiller with a commercial loan
    C  Cooling-as-a-Service: an SPV owns/operates the chiller, pays the electricity,
       and charges a fixed fee per TR per month + a variable fee per TRh

Every function mirrors a sheet of `model/CaaS_Hotel_Cancun.xlsx` row by row, so the
base case reconciles with Excel to the dollar (see notebooks/monte_carlo.ipynb).

All functions are VECTORISED: any input may be a scalar or a NumPy array of shape
(n, 1). Arrays broadcast against the 15-year timeline (shape (n, 15)), which is how
the Monte Carlo runs 10,000 scenarios at once without a Python loop.

Conventions
-----------
* Year index t = 1..15 (2027-2041); year 0 (2026) = CAPEX / loan drawdown.
* Nominal US$; electricity enters in MXN/kWh and is converted with an FX path.
* Inputs are a plain dict (`BASE`); `scenario()` and `stress()` return modified copies.
"""
from __future__ import annotations

import copy
import numpy as np

T = 15
YEARS = np.arange(1, T + 1)  # 1..15

# --------------------------------------------------------------------------- inputs
BASE: dict = {
    # A. timing & macro
    "start_year": 2027, "term": 15, "inflation": 0.035, "cpi_uplift": 1.31,
    # B. hotel & demand
    "rooms": 400, "cap_tr": 400.0, "hours": 8760.0, "load_factor": 0.55, "occ_ref": 0.70,
    "fixed_share": 0.50, "occupancy": 0.70, "ac_share": 0.47,
    # C. technical
    "eff_legacy": 1.30, "deg_legacy": 0.01, "eff_new": 0.65, "deg_new": 0.005,
    "eff_contract": 0.70, "emission_factor": 0.444,
    # D. prices & FX
    "price_mxn": 4.09, "price_esc": 0.05, "fx_spot": 18.62, "fx_dep": 0.015,
    # E. CAPEX & O&M (CFL 2019 values / 3)
    "equip_tr": 1083.0, "install_tr": 333.0, "om_corr_legacy": 66667.0, "om_prev_legacy": 20000.0,
    "om_prev_new": 20000.0, "om_corr_new_pct": 0.20, "ins_pct": 0.01, "residual_pct": 0.10,
    # F. finance
    "disc_hotel": 0.10, "disc_project": 0.12, "loan_rate": 0.15, "tenor": 7, "tax_rate": 0.30,
    "dep_years": 10, "dscr_target": 1.30, "equity_target": 0.18,
    "fee_fixed": 40.77,                 # US$/TR/month (Goal Seek result)
    "debt_lock": 1, "debt_locked": 407932.0,  # lenders fix the loan at financial close
    # G. stress multipliers (1 = neutral) and default year (0 = none)
    "demand_mult": 1.0, "price_mult": 1.0, "capex_mult": 1.0, "fx_mult": 1.0, "default_year": 0,
}

# Base / Downside / Upside values of the seven scenario inputs (Inputs sheet columns D/E/F)
SCENARIO_VALUES = {
    "occupancy":  (0.70, 0.60, 0.74),
    "eff_legacy": (1.30, 1.20, 1.30),
    "eff_new":    (0.65, 0.75, 0.60),
    "price_mxn":  (4.09, 3.72, 4.47),
    "price_esc":  (0.05, 0.03, 0.08),
    "fx_dep":     (0.015, 0.04, 0.0),
    "equip_tr":   (1083.0, 1500.0, 750.0),
}

# Financing structures compared on the Blended sheet
STRUCTURES = {
    "S1 Commercial":       dict(rate=0.15,      tenor=7,  dscr=1.30),
    "S2 PCG 50%":          dict(rate=0.12625,   tenor=10, dscr=1.30),
    "S3 PCG + concessional": dict(rate=0.1021875, tenor=10, dscr=1.30),
}


def structure_rates(p_guar_cover=0.50, guaranteed_rate=0.0925, guarantee_fee=0.01,
                    commercial_rate=0.15, conc_share=0.25, conc_rate=0.03):
    """All-in cost of debt for the three structures (Inputs block H).

    S2: the guaranteed half is priced like a low-risk loan (Banxico 6.25% + 3 pp) plus
        a 1% p.a. guarantee fee; the unguaranteed half stays at the commercial 15%.
    S3: 25% of the debt comes from a concessional lender at 3%, the rest as in S2.
    """
    s2 = p_guar_cover * (guaranteed_rate + guarantee_fee) + (1 - p_guar_cover) * commercial_rate
    s3 = conc_share * conc_rate + (1 - conc_share) * s2
    return commercial_rate, s2, s3


def scenario(i: int, p: dict | None = None) -> dict:
    """Return inputs for scenario 1 = Base, 2 = Downside, 3 = Upside."""
    q = copy.deepcopy(p or BASE)
    for k, vals in SCENARIO_VALUES.items():
        q[k] = vals[i - 1]
    return q


STRESS_CASES = [  # id, name, scenario, demand, price, capex, fx, default year
    (1, "Base", 1, 1.0, 1.0, 1.0, 1.0, 0),
    (2, "Downside scenario", 2, 1.0, 1.0, 1.0, 1.0, 0),
    (3, "Upside scenario", 3, 1.0, 1.0, 1.0, 1.0, 0),
    (4, "Demand -30% (tourism shock)", 1, 0.70, 1.0, 1.0, 1.0, 0),
    (5, "Electricity price +50%", 1, 1.0, 1.50, 1.0, 1.0, 0),
    (6, "CAPEX +25%", 1, 1.0, 1.0, 1.25, 1.0, 0),
    (7, "MXN -20% (FX x1.25)", 1, 1.0, 1.0, 1.0, 1.25, 0),
    (8, "Hotel payment default, year 4", 1, 1.0, 1.0, 1.0, 1.0, 4),
    (9, "Combined: demand -30% + default yr 4", 1, 0.70, 1.0, 1.0, 1.0, 4),
]


def stress(case_id: int, p: dict | None = None) -> dict:
    c = [s for s in STRESS_CASES if s[0] == case_id][0]
    q = scenario(c[2], p)
    q.update(demand_mult=c[3], price_mult=c[4], capex_mult=c[5], fx_mult=c[6], default_year=c[7])
    return q


# --------------------------------------------------------------------------- helpers
def _col(x):
    """Scalar -> array (1,1); array (n,) -> (n,1). Lets everything broadcast with YEARS."""
    a = np.asarray(x, dtype=float)
    return a.reshape(-1, 1) if a.ndim <= 1 else a


def pmt(rate, nper, pv):
    """Excel PMT(rate, nper, -pv) for a positive loan pv (vectorised)."""
    rate = np.asarray(rate, float)
    return np.where(rate == 0, pv / nper, pv * rate / (1 - (1 + rate) ** (-nper)))


def pv_annuity(rate, nper, payment):
    """Excel PV(rate, nper, -payment): loan a constant payment can repay."""
    rate = np.asarray(rate, float)
    return np.where(rate == 0, payment * nper, payment * (1 - (1 + rate) ** (-nper)) / rate)


def npv(rate, cf_1_to_T):
    """Excel NPV(): first column discounted ONE period (years 1..T)."""
    cf = np.atleast_2d(cf_1_to_T)
    df = 1.0 / (1.0 + _col(rate)) ** YEARS[: cf.shape[1]]
    return (cf * df).sum(axis=1)


def irr(cf_0_to_T, lo=-0.95, hi=3.0, iters=80):
    """Vectorised IRR by bisection (cash flows: year 0 negative, then mostly positive).
    Returns NaN when NPV has no sign change on [lo, hi]."""
    cf = np.atleast_2d(cf_0_to_T)
    t = np.arange(cf.shape[1])

    def f(r):
        return (cf / (1.0 + r[:, None]) ** t).sum(axis=1)

    lo_v = np.full(cf.shape[0], lo)
    hi_v = np.full(cf.shape[0], hi)
    f_lo = f(lo_v)
    ok = np.sign(f_lo) != np.sign(f(hi_v))
    for _ in range(iters):
        mid = (lo_v + hi_v) / 2
        f_mid = f(mid)
        left = np.sign(f_mid) == np.sign(f_lo)
        lo_v = np.where(left, mid, lo_v)
        f_lo = np.where(left, f_mid, f_lo)
        hi_v = np.where(left, hi_v, mid)
    out = (lo_v + hi_v) / 2
    return np.where(ok, out, np.nan)


# --------------------------------------------------------------------------- the model
def technical(p):
    """Technical sheet: cooling demand (TRh), kWh, CO2."""
    dfac = p["fixed_share"] + (1 - p["fixed_share"]) * _col(p["occupancy"]) / p["occ_ref"]
    trh = _col(p["cap_tr"]) * p["hours"] * _col(p["load_factor"]) * dfac * _col(p["demand_mult"]) * np.ones(T)
    eff_leg = _col(p["eff_legacy"]) * (1 + _col(p["deg_legacy"])) ** (YEARS - 1)
    eff_new = _col(p["eff_new"]) * (1 + _col(p["deg_new"])) ** (YEARS - 1)
    kwh_leg, kwh_new = trh * eff_leg, trh * eff_new
    co2 = (kwh_leg - kwh_new) / 1000 * p["emission_factor"]
    return dict(trh=trh, eff_leg=eff_leg, eff_new=eff_new, kwh_leg=kwh_leg, kwh_new=kwh_new, co2=co2)


def drivers(p, fx_path=None):
    """Customer sheet section 1: FX, electricity price, O&M index, CAPEX.
    fx_path (optional, shape (n,15)) replaces the deterministic FX path (Monte Carlo)."""
    if fx_path is None:
        fx = _col(p["fx_spot"]) * _col(p["fx_mult"]) * (1 + _col(p["fx_dep"])) ** (YEARS - 1)
    else:
        fx = np.atleast_2d(fx_path) * _col(p["fx_mult"])
    p_mxn = _col(p["price_mxn"]) * _col(p["price_mult"]) * (1 + _col(p["price_esc"])) ** (YEARS - 1)
    p_usd = p_mxn / fx
    om_idx = (1 + p["inflation"]) ** (YEARS - 1)
    capex = (_col(p["equip_tr"]) + p["install_tr"]) * p["cap_tr"] * p["cpi_uplift"] * _col(p["capex_mult"])
    return dict(fx=fx, p_mxn=p_mxn, p_usd=p_usd, om_idx=om_idx, capex=capex)


def customer(p, tech, drv, fee=None):
    """Customer sheet: annual cost and NPV for options A, B, C (hotel view, pre-tax)."""
    fee = p["fee_fixed"] if fee is None else fee
    capex, p_usd, om = drv["capex"], drv["p_usd"], drv["om_idx"]
    a = tech["kwh_leg"] * p_usd + (p["om_corr_legacy"] + p["om_prev_legacy"]) * p["cpi_uplift"] * om
    loan = np.where(YEARS <= p["tenor"], pmt(_col(p["loan_rate"]), p["tenor"], capex), 0.0)
    om_new = (p["om_prev_new"] + p["om_corr_new_pct"] * p["om_corr_legacy"]) * p["cpi_uplift"] * om
    ins = p["ins_pct"] * capex * np.ones(T)
    res = np.where(YEARS == p["term"], -p["residual_pct"] * capex, 0.0)
    b_elec = tech["kwh_new"] * p_usd
    b = loan + b_elec + om_new + ins + res
    c_fix = _col(fee) * p["cap_tr"] * 12 * np.ones(T)
    c_rate = p["eff_contract"] * p_usd
    c_var = c_rate * tech["trh"]
    c = c_fix + c_var
    npv_a, npv_b, npv_c = (npv(p["disc_hotel"], x) for x in (a, b, c))
    return dict(a=a, b=b, c=c, c_fix=c_fix, c_var=c_var, c_rate=c_rate, b_elec=b_elec, om_new=om_new,
                ins=ins, npv_a=npv_a, npv_b=npv_b, npv_c=npv_c,
                sav_c_vs_a=1 - npv_c / npv_a, prem_c_vs_b=npv_c / npv_b - 1, sav_b_vs_a=1 - npv_b / npv_a)


def spv_and_debt(p, cust, drv, rate=None, tenor=None, dscr=None, lock=None, locked=None,
                 default_mask=None):
    """SPV + Debt + Returns sheets for one financing structure.

    default_mask (n,15) of 0/1 overrides the single default year (Monte Carlo)."""
    rate = p["loan_rate"] if rate is None else rate
    tenor = p["tenor"] if tenor is None else tenor
    dscr = p["dscr_target"] if dscr is None else dscr
    lock = p["debt_lock"] if lock is None else lock
    locked = p["debt_locked"] if locked is None else locked
    rate = _col(rate)
    capex = drv["capex"]

    if default_mask is None:
        default_mask = (YEARS == p["default_year"]).astype(float) * np.ones((1, T))
    rev = (cust["c_fix"] + cust["c_var"]) * (1 - default_mask)
    # in a default year the provider suspends the service (CaaS contracts allow remote shut-off),
    # so it loses the fees but also stops paying for electricity; O&M and insurance continue
    opex = cust["b_elec"] * (1 - default_mask) + cust["om_new"] + cust["ins"]
    ebitda = rev - opex
    n = ebitda.shape[0]
    capex = capex * np.ones((n, 1))          # broadcast when only some inputs are simulated
    dep = np.where(YEARS <= p["dep_years"], capex / p["dep_years"], 0.0)
    ebit = ebitda - dep
    tax_u = p["tax_rate"] * np.maximum(0, ebit)
    cfads_s = ebitda - tax_u

    flag = YEARS <= tenor
    ds_max = np.where(flag, cfads_s, np.inf).min(axis=1, keepdims=True) / dscr
    debt_sized = np.maximum(0.0, pv_annuity(rate, tenor, ds_max))
    debt = np.where(lock == 1, locked, debt_sized) * np.ones((n, 1))
    annuity = pmt(rate, tenor, debt)

    interest, principal = np.zeros((n, T)), np.zeros((n, T))
    bal = debt[:, 0].copy()
    for i in range(T):
        if i < tenor:
            interest[:, i] = bal * rate[:, 0]
            principal[:, i] = annuity[:, 0] - interest[:, i]
            bal = bal - principal[:, i]
    ds = interest + principal
    tax = p["tax_rate"] * np.maximum(0, ebit - interest)
    cfads = ebitda - tax
    with np.errstate(divide="ignore", invalid="ignore"):
        dscr_t = np.where(ds > 0, cfads / ds, np.nan)
    res = np.where(YEARS == p["term"], p["residual_pct"] * capex, 0.0)
    proj = np.concatenate([-capex, ebitda - tax_u + res], axis=1)
    eq = np.concatenate([-(capex - debt), cfads - ds + res], axis=1)
    return dict(rev=rev, ebitda=ebitda, dep=dep, tax=tax, tax_u=tax_u, cfads=cfads, cfads_s=cfads_s,
                ds_max=ds_max, debt_sized=debt_sized, debt=debt, annuity=annuity, interest=interest,
                principal=principal, ds=ds, dscr=dscr_t, min_dscr=np.nanmin(dscr_t, axis=1),
                avg_dscr=np.nanmean(dscr_t, axis=1), proj_cf=proj, eq_cf=eq,
                proj_irr=irr(proj), eq_irr=irr(eq),
                proj_npv=proj[:, 0] + npv(p["disc_project"], proj[:, 1:]),
                eq_npv=eq[:, 0] + npv(p["equity_target"], eq[:, 1:]),
                gearing=(debt / capex)[:, 0])


def run(p: dict, fee=None, fx_path=None, default_mask=None, **debt_kw) -> dict:
    """Run the full model for one set of inputs.

    fee          fixed fee override (US$/TR/month); default p["fee_fixed"]
    fx_path      optional simulated FX paths, shape (n, 15)
    default_mask optional 0/1 array (n, 15): years in which the hotel pays nothing
    debt_kw      rate, tenor, dscr, lock, locked - financing structure overrides
    """
    tech = technical(p)
    drv = drivers(p, fx_path)
    cust = customer(p, tech, drv, fee)
    fin = spv_and_debt(p, cust, drv, default_mask=default_mask, **debt_kw)
    return dict(tech=tech, drv=drv, cust=cust, fin=fin)


def headline(r: dict) -> dict:
    """The KPIs shown on the Returns / Dashboard sheets (first simulation if vectorised)."""
    c, f, t = r["cust"], r["fin"], r["tech"]
    g = lambda x: float(np.asarray(x).ravel()[0])
    return {
        "CAPEX": g(r["drv"]["capex"]), "NPV A": g(c["npv_a"]), "NPV B": g(c["npv_b"]), "NPV C": g(c["npv_c"]),
        "C saves vs A": g(c["sav_c_vs_a"]), "C premium vs B": g(c["prem_c_vs_b"]),
        "Debt": g(f["debt"]), "Gearing": g(f["gearing"]), "Min DSCR": g(f["min_dscr"]),
        "Avg DSCR": g(f["avg_dscr"]), "Project IRR": g(f["proj_irr"]), "Project NPV@12%": g(f["proj_npv"]),
        "Equity IRR": g(f["eq_irr"]), "Equity NPV@18%": g(f["eq_npv"]),
        "CO2 15y": float(t["co2"][0].sum()),
    }


def solve_fee(p: dict, target_irr: float = 0.18, lo=10.0, hi=120.0, **debt_kw) -> float:
    """Goal Seek in Python: fixed fee (US$/TR/month) giving the target equity IRR."""
    for _ in range(100):
        mid = (lo + hi) / 2
        if run(p, fee=mid, **debt_kw)["fin"]["eq_irr"][0] < target_irr:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2
