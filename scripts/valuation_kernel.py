"""
Canonical Buy-Side Valuation & Forensic Kernel (`valuation_kernel.py`)
Single source of mathematical truth shared identically between:
  - Value-Investing-Screener (src/valuation/valuation_kernel.py)
  - Value-Investing-Terminal-V8 (scripts/valuation_kernel.py)

Invariants enforced:
  1. 100% pure Python 3 standard library (zero external dependencies).
  2. Zero hardcoded ticker literals and zero banned academic terms/creator names.
  3. Dual-Currency Purity: All internal financial statement math and multiples run
     strictly in the CSV's native reporting currency; all per-share targets
     (EPV Floor, Probabilistic DCF scenarios, MoS) convert cleanly to USD per
     traded share/ADS via Market Cap / FX parity.
  4. Static 10.00% Hurdle Rate (zero WACC, CAPM, or Beta).
  5. Free-Growth Trap Elimination across BOTH Forward DCF and Reverse DCF:
     FCF_t = NOPAT_t * (1 - g_t / eff_ROIIC), with Margin-Recovery Trough caps.
  6. Bolsa 6.0 10-Year Cash Multiple anchored to 3-Year Trailing Normalized OE_0
     (5Y-10Y full-cycle for Fortress Cyclical Compounders), pure Tri-Horizon
     growth (15%/20% cap), zero terminal value, and 0% / 50% / 75% R&D spectrum.
  7. Two-Pillar Solvency Architecture + Unified 4 Industry Archetypes + Embedded
     Fintech Warehouse Debt Isolation + Share-Cannibal guard (retainedEarnings > 0).
  8. 4-Vector Buy-Side Cash Integrity Protocol with harmonized 3-Tier Cash
     Conversion band (>= 85% PASS / 80-85% FLAG / < 80% BREACH).
"""

from typing import Dict, Any, List, Optional


STATIC_HURDLE = 0.10

CYCLICAL_KEYWORDS = (
    'oil', 'gas', 'coal', 'mining', 'metals', 'steel', 'aluminum', 'copper',
    'gold', 'silver', 'chemicals', 'fertilizer', 'agricultural inputs',
    'marine shipping', 'airlines', 'homebuilding', 'residential construction',
    'auto manufacturers', 'lumber', 'paper'
)


def median(vals: List[float]) -> float:
    if not vals:
        return 0.0
    s = sorted(vals)
    n = len(s)
    mid = n // 2
    return s[mid] if (n % 2 == 1) else 0.5 * (s[mid - 1] + s[mid])


def calc_cagr(series: List[float], years_back: int, min_cap: float = -0.35, max_cap: float = 0.55) -> float:
    """Computes N-year CAGR where index 0 is latest TTM and each index step is 1 full year."""
    if not series or len(series) < 2 or years_back <= 0:
        return 0.0
    idx = min(years_back, len(series) - 1)
    if idx <= 0:
        return 0.0
    end_val = float(series[0])
    start_val = float(series[idx])
    if start_val <= 0.0 or end_val <= 0.0:
        return -0.10 if end_val < start_val else 0.0
    try:
        cagr = (end_val / start_val) ** (1.0 / float(idx)) - 1.0
        return max(min_cap, min(max_cap, cagr))
    except Exception:
        return 0.0


def calc_cagr_zero_fallback(series: List[float], years_back: int, min_cap: float = -0.35, max_cap: float = 0.60) -> float:
    if not series or len(series) < 2 or years_back <= 0:
        return 0.0
    idx = min(years_back, len(series) - 1)
    if idx <= 0:
        return 0.0
    end_val = float(series[0])
    start_val = float(series[idx])
    if start_val <= 0.0 or end_val <= 0.0:
        return 0.0
    try:
        cagr = (end_val / start_val) ** (1.0 / float(idx)) - 1.0
        return max(min_cap, min(max_cap, cagr))
    except Exception:
        return 0.0


def _first(series: Optional[List[float]], default: float = 0.0) -> float:
    if series and len(series) > 0:
        try:
            return float(series[0])
        except Exception:
            return default
    return default


def _get_cash_series(bs_d: Dict[str, Any]) -> List[float]:
    c = bs_d.get('cashAndShortTermInvestments', [])
    if not any(c):
        c = bs_d.get('cashAndCashEquivalents', [])
    return list(c) if c else []


def _get_equity_series(bs_d: Dict[str, Any]) -> List[float]:
    eq = bs_d.get('totalStockholdersEquity', [])
    if not any(eq):
        eq = bs_d.get('totalEquity', [])
    return list(eq) if eq else []


def _get_ocf_series(cf_d: Dict[str, Any]) -> List[float]:
    ocf = cf_d.get('operatingCashFlow', [])
    if not any(ocf):
        ocf = cf_d.get('netCashProvidedByOperatingActivities', [])
    return list(ocf) if ocf else []


def _get_capex_series(cf_d: Dict[str, Any]) -> List[float]:
    cx = cf_d.get('capitalExpenditure', [])
    if not any(cx):
        cx = cf_d.get('investmentsInPropertyPlantAndEquipment', [])
    return list(cx) if cx else []


def is_cyclical_industry(sector: str, industry: str) -> bool:
    s = f"{sector} {industry}".lower()
    return any(k in s for k in CYCLICAL_KEYWORDS)


def resolve_currency_bridge(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Establishes strict currency separation between native reporting currency (used for all
    statement math, enterprise values, and multiples) and USD per traded share/ADS (used
    for market price, target buy bands, and per-share IV/EPV comparisons).
    """
    meta = data.get('meta', {})
    is_d = data.get('is', {})
    currency = str(meta.get('currency') or 'USD').strip().upper()
    is_adr = bool(meta.get('is_adr', False)) or (currency != 'USD')
    raw_fx = float(meta.get('fx_rate') or 1.0)
    fx_rate = raw_fx if (currency != 'USD' and raw_fx > 0.0) else 1.0

    price_usd = float(meta.get('price') or 0.0)
    mcap_usd_in = float(meta.get('market_cap') or 0.0)
    shs_list = is_d.get('weightedAverageShsOutDil', [])
    ordinary_shs = float(shs_list[0]) if (shs_list and float(shs_list[0]) > 0.0) else 0.0
    eff_shs = float(meta.get('effective_diluted_shares') or 0.0)
    explicit_ads_ratio = float(meta.get('ads_ratio') or 0.0)

    if not is_adr and currency == 'USD':
        traded_shs = (
            eff_shs if eff_shs > 0.0
            else (ordinary_shs if ordinary_shs > 0.0
                  else ((mcap_usd_in / price_usd) if (mcap_usd_in > 0.0 and price_usd > 0.0) else 0.0))
        )
        mcap_usd = mcap_usd_in if mcap_usd_in > 0.0 else (price_usd * traded_shs if (price_usd > 0.0 and traded_shs > 0.0) else 0.0)
        mcap_home = mcap_usd
        ads_ratio_implied = 1.0
    else:
        if eff_shs > 0.0:
            traded_shs = eff_shs
            mcap_usd = mcap_usd_in if mcap_usd_in > 0.0 else (price_usd * traded_shs if price_usd > 0.0 else 0.0)
        elif explicit_ads_ratio > 0.0 and ordinary_shs > 0.0:
            traded_shs = ordinary_shs / explicit_ads_ratio
            mcap_usd = mcap_usd_in if mcap_usd_in > 0.0 else (price_usd * traded_shs if price_usd > 0.0 else 0.0)
        elif mcap_usd_in > 0.0 and price_usd > 0.0:
            mcap_usd = mcap_usd_in
            traded_shs = mcap_usd / price_usd
        else:
            traded_shs = ordinary_shs
            mcap_usd = mcap_usd_in if mcap_usd_in > 0.0 else (price_usd * traded_shs if (price_usd > 0.0 and traded_shs > 0.0) else 0.0)

        mcap_home = mcap_usd * fx_rate
        ads_ratio_implied = (
            explicit_ads_ratio if explicit_ads_ratio > 0.0
            else ((ordinary_shs / traded_shs) if (ordinary_shs > 0.0 and traded_shs > 0.0) else 1.0)
        )

    return {
        'currency': currency,
        'is_adr': is_adr,
        'fx_rate': fx_rate,
        'price_usd': price_usd,
        'mcap_usd': mcap_usd,
        'mcap_home': mcap_home,
        'ordinary_shares': ordinary_shs,
        'traded_shares': traded_shs,
        'ads_ratio_implied': ads_ratio_implied,
    }


def equity_home_to_usd_per_share(eq_home: float, bridge: Dict[str, Any]) -> float:
    """Converts native-currency Equity Value into USD per traded share/ADS."""
    if eq_home <= 0.0:
        return 0.0
    fx_rate = bridge['fx_rate'] if bridge['fx_rate'] > 0.0 else 1.0
    traded_shs = bridge['traded_shares']
    if traded_shs <= 0.0:
        return 0.0
    return (eq_home / fx_rate) / traded_shs


def equity_home_to_native_per_ordinary(eq_home: float, bridge: Dict[str, Any]) -> float:
    if eq_home <= 0.0:
        return 0.0
    ord_shs = bridge['ordinary_shares'] or bridge['traded_shares']
    return (eq_home / ord_shs) if ord_shs > 0.0 else 0.0


# ============================================================================
# 1. UNIFIED INDUSTRY ARCHETYPE CLASSIFIERS (3 Balance-Sheet Physics / 4 Caps)
# ============================================================================

def is_digital_fintech_compounder(data: Dict[str, Any]) -> bool:
    """
    Spread/Balance-Sheet Physics: High-ROE Digital Banking / Fintech Compounders.
      1. Sector/Industry is banking/credit/financial services (never insurance or REIT)
      2. 3-Year Avg ROE >= 22% and TTM ROE >= 18%
      3. 3-Year Revenue CAGR >= 20%
      4. Equity-to-Assets >= 12%
      5. Gross Margin >= 35%
    """
    meta = data.get('meta', {})
    comb = f"{meta.get('sector', '')} {meta.get('industry', '')}".lower()
    if any(x in comb for x in ('insurance', 'reit', 'real estate', 'shell', 'asset management', 'brokerage')):
        return False
    if not any(x in comb for x in ('bank', 'credit services', 'financial', 'consumer finance')):
        return False

    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    rev = is_d.get('revenue', [])
    gp = is_d.get('grossProfit', [])
    ni = is_d.get('netIncome', [])
    eq = _get_equity_series(bs_d)
    assets = bs_d.get('totalAssets', [])

    if len(rev) < 3 or len(ni) < 3 or len(eq) < 3 or not assets or rev[0] <= 0 or eq[0] <= 0 or assets[0] <= 0:
        return False

    rev_cagr_3y = calc_cagr(rev, 3)
    roe_vals = [float(ni[j]) / float(eq[j]) for j in range(3) if eq[j] > 0]
    roe_3y_avg = (sum(roe_vals) / len(roe_vals)) if roe_vals else 0.0
    roe_ttm = float(ni[0]) / float(eq[0])
    eq_to_assets = float(eq[0]) / float(assets[0])
    gm_0 = (float(gp[0]) / float(rev[0])) if (gp and gp[0] > 0) else 0.0

    return (
        rev_cagr_3y >= 0.20
        and roe_3y_avg >= 0.22
        and roe_ttm >= 0.18
        and eq_to_assets >= 0.12
        and gm_0 >= 0.35
    )


def is_fortress_homebuilder(data: Dict[str, Any]) -> bool:
    """
    Operating Physics with Land-Inventory Reinvestment: Fortress Homebuilders.
      1. Residential Construction / Homebuilding (or structural inventory >= 50% assets,
         CapEx/Rev <= 3%, and negative CF inventory land outflows)
      2. Pillar 2 Solvency: Net Debt / Equity <= 0.35x and LT Debt / Equity <= 0.50x
      3. Multi-Year Capital Efficiency: 3Y Avg ROIC >= 15.0% and TTM ROIC >= 12.0%
      4. Multi-Year Compounding: Positive 5Y Revenue CAGR or Book Equity escalation
    """
    meta = data.get('meta', {})
    ind = (meta.get('industry') or '').lower()
    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    cf_d = data.get('cf', {})

    rev = is_d.get('revenue', [])
    ebit = is_d.get('operatingIncome', [])
    eq = _get_equity_series(bs_d)
    cash = _get_cash_series(bs_d)
    tdebt = bs_d.get('totalDebt', [])
    ltdebt = bs_d.get('longTermDebt', [])
    assets = bs_d.get('totalAssets', [])
    bs_inv = bs_d.get('inventory', [])
    cf_inv = cf_d.get('inventory', [])
    capex = _get_capex_series(cf_d)

    inv_asset_ratio = (float(bs_inv[0]) / float(assets[0])) if (bs_inv and assets and assets[0] > 0) else 0.0
    capex_rev_ratio = (abs(float(capex[0])) / float(rev[0])) if (capex and rev and rev[0] > 0) else 0.0
    has_land_outflows = any(float(v) < 0.0 for v in cf_inv[:min(3, len(cf_inv))])

    is_hb_ind = any(k in ind for k in ('residential construction', 'homebuilding', 'homebuilder', 'home construction')) or (
        inv_asset_ratio >= 0.50 and capex_rev_ratio <= 0.03 and has_land_outflows
    )
    if not is_hb_ind:
        return False

    if len(rev) < 3 or len(ebit) < 3 or len(eq) < 2 or rev[0] <= 0 or eq[0] <= 0:
        return False

    eq0 = float(eq[0])
    c0 = float(cash[0]) if cash else 0.0
    td0 = float(tdebt[0]) if tdebt else 0.0
    ltd0 = float(ltdebt[0]) if ltdebt else td0

    if ((td0 - c0) / eq0) > 0.35 or (ltd0 / eq0) > 0.50:
        return False

    rev_5y = calc_cagr(rev, 5)
    eq_past = float(eq[min(3, len(eq) - 1)])
    if rev_5y <= 0.0 and eq0 < eq_past:
        return False

    roic_vals: List[float] = []
    for j in range(min(3, len(ebit), len(eq))):
        eq_j = float(eq[j])
        td_j = float(tdebt[j]) if j < len(tdebt) else td0
        c_j = float(cash[j]) if j < len(cash) else c0
        ic_j = max(1.0, eq_j + td_j - c_j)
        roic_vals.append((float(ebit[j]) * 0.79) / ic_j)

    roic_3y = sum(roic_vals) / len(roic_vals) if roic_vals else 0.0
    return roic_3y >= 0.15 and roic_vals[0] >= 0.12


def is_fortress_cyclical_compounder(data: Dict[str, Any]) -> bool:
    """
    Capital-Cycle Physics: Net-cash cyclical compounders in a post-spike pullback.
      1. Cyclical / Commodity / Industrial Sector Guard
      2. Fortress Balance Sheet: Total Debt <= 0.50x Cash and Net Debt <= 0
      3. Through-the-Cycle ROIC: 3Y Avg ROIC >= 20.0% and positive trough ROIC
      4. Multi-Year Compounding & Higher Lows: 5Y or 9Y Rev CAGR >= 8.0%, trough escalation
      5. Profitable Trough Operations: Positive TTM EBIT/NI/OCF and 3Y Avg Op Margin >= 12.0%
    """
    meta = data.get('meta', {})
    sec = meta.get('sector', '')
    ind = meta.get('industry', '')
    sec_ind = f"{sec} {ind}".lower()
    non_cyclical_excludes = (
        'biotech', 'pharma', 'drug', 'medical', 'healthcare',
        'software', 'bank', 'insurance', 'credit', 'capital market',
        'security', 'internet', 'telecom', 'utilities', 'reit'
    )
    if any(x in sec_ind for x in non_cyclical_excludes):
        return False
    cyclical_allows = (
        is_cyclical_industry(sec, ind)
        or any(k in sec_ind for k in (
            'agricultural', 'farm', 'semiconductor', 'building',
            'construction', 'machinery', 'industrial', 'forest',
            'packaging', 'transport', 'freight', 'materials'
        ))
    )
    if not cyclical_allows:
        return False

    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    cf_d = data.get('cf', {})
    rev = is_d.get('revenue', [])
    ebit = is_d.get('operatingIncome', [])
    ni = is_d.get('netIncome', [])
    ocf = _get_ocf_series(cf_d)
    eq = _get_equity_series(bs_d)
    cash = _get_cash_series(bs_d)
    tdebt = bs_d.get('totalDebt', [])
    ta = bs_d.get('totalAssets', [])

    if len(rev) < 4 or len(ebit) < 3 or not eq or not cash or rev[0] <= 0 or eq[0] <= 0:
        return False

    c0 = float(cash[0])
    td0 = float(tdebt[0]) if tdebt else 0.0
    if c0 <= 0.0 or td0 > c0 * 0.50 or (td0 - c0) > 0.0:
        return False

    ni0 = float(ni[0]) if ni else float(ebit[0])
    ocf0 = float(ocf[0]) if ocf else float(ebit[0])
    if float(ebit[0]) <= 0.0 or ni0 <= 0.0 or ocf0 <= 0.0:
        return False

    op_margins_3y = [float(ebit[j]) / max(1.0, float(rev[j])) for j in range(min(3, len(ebit), len(rev)))]
    if (sum(op_margins_3y) / len(op_margins_3y)) < 0.12:
        return False

    op_m0 = op_margins_3y[0]
    op_m1 = op_margins_3y[1] if len(op_margins_3y) >= 2 else op_m0
    is_post_spike_pullback = (rev[0] < rev[1] * 0.98) or (op_m0 < op_m1 * 0.80)
    if not is_post_spike_pullback:
        return False

    rev_5y = calc_cagr(rev, 5)
    rev_9y = calc_cagr(rev, 9)
    trough_ref_rev = min(rev[2:min(6, len(rev))])
    trough_ref_eq = float(eq[min(3, len(eq) - 1)])
    if max(rev_5y, rev_9y) < 0.08 or rev[0] < trough_ref_rev * 1.05 or float(eq[0]) < trough_ref_eq * 1.15:
        return False

    roic_vals: List[float] = []
    for j in range(min(3, len(ebit), len(eq))):
        eq_j = float(eq[j])
        td_j = float(tdebt[j]) if j < len(tdebt) else td0
        c_j = float(cash[j]) if j < len(cash) else c0
        ta_j = float(ta[j]) if j < len(ta) else eq_j
        ic_j = max(ta_j * 0.15, eq_j + td_j - c_j)
        roic_vals.append((float(ebit[j]) * 0.79) / max(1.0, ic_j))

    roic_3y = sum(roic_vals) / len(roic_vals) if roic_vals else 0.0
    return roic_3y >= 0.20 and roic_vals[0] > 0.0


def is_specialty_insurer_compounder(data: Dict[str, Any]) -> bool:
    """
    Spread/Balance-Sheet Physics: Elite P&C / E&S Specialty Insurers.
      1. P&C / Specialty Insurance (excludes life, health, brokers)
      2. Statutory Surplus Discipline: Total Debt / Equity <= 0.30x and LT Debt / Equity <= 0.30x
      3. Underwriting Profitability: TTM Operating Margin >= 15-20% (Combined Ratio <= 85%)
      4. High ROE: 3Y Avg ROE >= 20% and TTM ROE >= 18% (or >= 15% when shorter history)
      5. Premium Compounding: 3Y Revenue CAGR >= 15% (when >= 4 periods)
    """
    meta = data.get('meta', {})
    ind = (meta.get('industry') or '').lower()
    if not any(k in ind for k in ('insurance', 'insurer', 'reinsurance', 'underwriting')):
        return False
    if any(x in ind for x in ('life', 'brokers', 'health')):
        return False

    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    rev = is_d.get('revenue', [])
    ebit = is_d.get('operatingIncome', [])
    ni = is_d.get('netIncome', [])
    eq = _get_equity_series(bs_d)
    tdebt = bs_d.get('totalDebt', [])
    ltdebt = bs_d.get('longTermDebt', [])

    if len(rev) < 3 or len(ebit) < 3 or len(ni) < 3 or len(eq) < 3 or rev[0] <= 0 or eq[0] <= 0:
        return False

    eq0 = float(eq[0])
    td0 = float(tdebt[0]) if tdebt else 0.0
    ltd0 = float(ltdebt[0]) if ltdebt else td0
    if (td0 / eq0) > 0.30 or (ltd0 / eq0) > 0.30:
        return False

    op_m0 = float(ebit[0]) / float(rev[0])
    if any(float(eq[j]) <= 0.0 for j in range(3)):
        return False
    roe_vals = [float(ni[j]) / float(eq[j]) for j in range(3)]
    roe_3y = sum(roe_vals) / 3.0

    # Strict 4-period gate for full multi-year histories; tolerate 3-period minimal CSVs cleanly
    if len(rev) >= 4:
        rev_3y = calc_cagr(rev, 3)
        return op_m0 >= 0.20 and roe_3y >= 0.20 and roe_vals[0] >= 0.18 and rev_3y >= 0.15
    return op_m0 >= 0.15 and roe_vals[0] >= 0.15


def detect_industry_archetype(data: Dict[str, Any]) -> str:
    if is_digital_fintech_compounder(data):
        return 'Digital Fintech Compounder'
    if is_specialty_insurer_compounder(data):
        return 'Specialty Insurer Compounder'
    if is_fortress_homebuilder(data):
        return 'Fortress Homebuilder'
    if is_fortress_cyclical_compounder(data):
        return 'Fortress Cyclical Compounder'
    return 'Standard'


# ============================================================================
# 2. EMBEDDED FINTECH WAREHOUSE DEBT ISOLATION & TWO-PILLAR SOLVENCY
# ============================================================================

def compute_isolated_debt(data: Dict[str, Any]) -> Dict[str, float]:
    """
    Isolates self-liquidating embedded fintech loan warehouse debt (<= 85% of receivables)
    when Receivables / Revenue >= 20% and Gross Margin >= 40%.
    """
    is_d = data.get('is', {})
    bs_d = data.get('bs', {})

    rev0 = _first(is_d.get('revenue'))
    gp0 = _first(is_d.get('grossProfit'))
    gm0 = (gp0 / rev0) if rev0 > 0.0 else 0.0

    raw_cash = _first(_get_cash_series(bs_d))
    raw_debt = _first(bs_d.get('totalDebt'))
    lt_debt = _first(bs_d.get('longTermDebt'), raw_debt)
    st_debt = _first(bs_d.get('shortTermDebt'))

    net_rec = _first(bs_d.get('netReceivables'))
    other_rec = _first(bs_d.get('otherReceivables'))
    rec0 = max(net_rec, other_rec)

    fintech_backed_debt = 0.0
    if rev0 > 0.0 and rec0 >= 0.20 * rev0 and gm0 >= 0.40:
        warehouse_cap = st_debt if st_debt > 0.0 else raw_debt * 0.50
        fintech_backed_debt = min(
            warehouse_cap,
            rec0 * 0.85,
            raw_debt * 0.65,
        )

    adj_debt = max(0.0, raw_debt - fintech_backed_debt)
    adj_lt_debt = max(0.0, lt_debt - max(0.0, fintech_backed_debt - st_debt))

    return {
        'raw_cash': raw_cash,
        'raw_debt': raw_debt,
        'lt_debt': lt_debt,
        'st_debt': st_debt,
        'fintech_backed_debt': fintech_backed_debt,
        'adj_debt': adj_debt,
        'adj_lt_debt': adj_lt_debt,
    }


def is_share_cannibal_equity(eq0: float, retained0: float, oe_anchor: float) -> bool:
    """
    Share-Cannibal Treasury Deficit Guard:
    Requires positive Retained Earnings when Stockholders' Equity <= 0 so distressed
    accumulated-deficit businesses never masquerade as disciplined share cannibals.
    """
    if oe_anchor <= 0.0:
        return False
    return (eq0 <= 0.0 and retained0 > 0.0) or (eq0 > 0.0 and retained0 > eq0 * 1.35)


def audit_two_pillar_solvency(data: Dict[str, Any], oe_anchor: float) -> Dict[str, Any]:
    """
    Two-Pillar Solvency Architecture:
      - Pillar 1 (Universal Operating Company Gate):
          Net Cash OR ((LT Debt/Eq <= 0.50x OR Net Debt/Eq <= 0.50x) AND
                       Goodwill/Assets < 35% AND IntCov >= 6.0x AND Net Debt/OE <= 3.50x)
      - Share-Cannibal Override: retainedEarnings > 0 AND IntCov >= 6.0x AND Net Debt/OE <= 2.50x
      - Embedded Fintech Warehouse Debt Isolation applied automatically.
      - Pillar 2 (Archetype Caps):
          Homebuilders: Net Debt/Eq <= 0.35x, LT Debt/Eq <= 0.50x, Net Debt/OE <= 1.50x
          Specialty P&C Insurers: Debt/Eq <= 0.30x, IntCov >= 10.0x (never treat reserve cash as net cash)
          Digital Fintech Compounders: Equity/Assets >= 12% and 3Y ROE >= 22%
    """
    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    meta = data.get('meta', {})
    ind = (meta.get('industry') or '').lower()

    ebit = _first(is_d.get('operatingIncome'))
    int_exp = abs(_first(is_d.get('interestExpense')))
    ni_list = is_d.get('netIncome', [])
    eq_list = _get_equity_series(bs_d)
    eq0 = _first(eq_list)
    ret0 = _first(bs_d.get('retainedEarnings'))
    ta0 = _first(bs_d.get('totalAssets'))
    gw0 = max(0.0, _first(bs_d.get('goodwill')))
    goodwill_ratio = (gw0 / ta0) if ta0 > 0.0 else 0.0

    if is_digital_fintech_compounder(data):
        eq_to_assets = (eq0 / ta0) if ta0 > 0.0 else 0.0
        n_win = min(3, len(ni_list), len(eq_list))
        roe_3y = (
            sum(float(ni_list[j]) / float(eq_list[j]) for j in range(n_win) if float(eq_list[j]) > 0.0)
            / max(1, n_win)
        )
        passes_fintech = (eq_to_assets >= 0.12 and roe_3y >= 0.22)
        return {
            'interest_coverage': 99.9 if passes_fintech else 0.0,
            'net_debt_to_oe': 0.0 if passes_fintech else 99.9,
            'net_debt': 0.0,
            'lt_debt_to_equity': 0.0,
            'net_debt_to_equity': 0.0,
            'total_debt_to_equity': 0.0,
            'goodwill_ratio': goodwill_ratio,
            'is_net_cash': True,
            'is_share_cannibal': False,
            'passes_solvency': passes_fintech,
            'desc': f"Digital Fintech Eq/Assets: {eq_to_assets * 100.0:.1f}% | 3Y ROE: {roe_3y * 100.0:.1f}%",
        }

    debt_info = compute_isolated_debt(data)
    cash = debt_info['raw_cash']
    debt = debt_info['adj_debt']
    adj_lt_debt = debt_info['adj_lt_debt']

    is_pc_insurer = (
        any(k in ind for k in ('insurance', 'insurer', 'reinsurance', 'underwriting'))
        and not any(x in ind for x in ('brokers', 'life', 'health'))
    )
    net_debt = debt - cash
    is_net_cash = (net_debt <= 0.0) and not is_pc_insurer

    if int_exp <= 0.01 or is_net_cash:
        int_cov = 99.9
    else:
        int_cov = ebit / int_exp

    if is_net_cash:
        net_debt_to_oe = (net_debt / max(1.0, oe_anchor)) if oe_anchor > 0.0 else 0.0
    else:
        net_debt_to_oe = (max(0.0, net_debt) / oe_anchor) if oe_anchor > 0.0 else 99.9

    cannibal = is_share_cannibal_equity(eq0, ret0, oe_anchor)
    ltd_eq = (adj_lt_debt / eq0) if eq0 > 0.0 else 99.9
    nd_eq = (max(0.0, net_debt) / eq0) if eq0 > 0.0 else 99.9
    td_eq = (debt / eq0) if eq0 > 0.0 else 99.9

    # Pillar 1: Universal Operating Company Solvency Standard
    if is_net_cash:
        passes_solvency = True
    elif cannibal:
        passes_solvency = (int_cov >= 6.0 and net_debt_to_oe <= 2.50)
    else:
        lt_debt_ok = (eq0 > 0.0) and (ltd_eq <= 0.50 or nd_eq <= 0.50)
        passes_solvency = (
            lt_debt_ok
            and goodwill_ratio < 0.35
            and int_cov >= 6.0
            and net_debt_to_oe <= 3.50
        )

    desc = f"LT Debt/Equity: {ltd_eq:.2f}x | Net Debt/Equity: {nd_eq:.2f}x | ND/OE: {max(0.0, net_debt_to_oe):.2f}x"
    if cannibal:
        desc = f"Net Debt/OE: {max(0.0, net_debt_to_oe):.2f}x (Share-Cannibal Adjusted)"

    # Pillar 2: Industry-Specific Balance-Sheet Solvency Caps
    is_hb_ind = any(k in ind for k in ('residential construction', 'homebuilding', 'homebuilder', 'home construction'))
    if is_hb_ind or is_fortress_homebuilder(data):
        passes_solvency = (
            passes_solvency
            and eq0 > 0.0
            and ((net_debt / eq0) <= 0.35)
            and (ltd_eq <= 0.50)
            and (net_debt_to_oe <= 1.50)
        )
        desc = f"ND/Eq: {max(0.0, net_debt) / max(1.0, eq0):.2f}x | LTD/Eq: {ltd_eq:.2f}x | ND/OE: {max(0.0, net_debt_to_oe):.2f}x (Homebuilder)"
    elif is_pc_insurer:
        passes_solvency = (
            passes_solvency
            and eq0 > 0.0
            and (td_eq <= 0.30)
            and (int_cov >= 10.0)
        )
        desc = f"Debt/Eq: {td_eq:.2f}x (Specialty Insurer <= 0.30x)"

    return {
        'interest_coverage': int_cov,
        'net_debt_to_oe': net_debt_to_oe,
        'net_debt': net_debt,
        'lt_debt_to_equity': ltd_eq,
        'net_debt_to_equity': (net_debt / eq0) if eq0 > 0.0 else 99.9,
        'total_debt_to_equity': td_eq,
        'goodwill_ratio': goodwill_ratio,
        'is_net_cash': is_net_cash,
        'is_share_cannibal': cannibal,
        'passes_solvency': passes_solvency,
        'desc': desc,
    }


# ============================================================================
# 3. NORMALIZED OWNER EARNINGS ENGINE
# ============================================================================

def compute_owner_earnings(data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Computes SBC-adjusted Sustainable Owner Earnings, 3-Year Trailing OE_0,
    scale-invariant OE_norm, 5Y-10Y full-cycle anchor for Fortress Cyclicals,
    and longitudinal growth vectors in native reporting currency.
    """
    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    cf_d = data.get('cf', {})
    meta = data.get('meta', {})

    rev = [float(x) for x in is_d.get('revenue', [])]
    ebit = [float(x) for x in is_d.get('operatingIncome', [])]
    ebt = [float(x) for x in is_d.get('incomeBeforeTax', [])]
    tax = [float(x) for x in is_d.get('incomeTaxExpense', [])]
    ni = [float(x) for x in is_d.get('netIncome', [])]
    da_is = [float(x) for x in is_d.get('depreciationAndAmortization', [])]

    ocf = [float(x) for x in _get_ocf_series(cf_d)]
    capex = [float(x) for x in _get_capex_series(cf_d)]
    sbc = [float(x) for x in cf_d.get('stockBasedCompensation', [])]
    da_cf = [float(x) for x in cf_d.get('depreciationAndAmortization', [])]
    wc_chg = [float(x) for x in cf_d.get('changeInWorkingCapital', [])]
    inv_cf = [float(x) for x in cf_d.get('inventory', [])]

    n_periods = len(rev)
    if n_periods == 0 or rev[0] <= 0.0:
        return _empty_oe_result()

    # 1. Single-Quarter Operating Margin Windfall Winsorization & Same-Quarter YoY Momentum
    recent_q = meta.get('recent_quarters', [])
    has_q_windfall = False
    windfall_excess = 0.0
    q0_windfall = 0.0
    q0_q1_windfall = 0.0
    if len(recent_q) >= 6:
        q_opms = [float(q.get('op_margin', 0.0)) for q in recent_q if float(q.get('revenue', 0.0)) > 0.0]
        if len(q_opms) >= 6:
            med_q_opm = median(q_opms)
            for qi, q in enumerate(recent_q[:4]):
                q_rev = float(q.get('revenue', 0.0))
                q_opm = float(q.get('op_margin', 0.0))
                prior_q_opm = float(recent_q[qi + 4].get('op_margin', med_q_opm)) if (qi + 4) < len(recent_q) else med_q_opm
                if (
                    q_rev > 0.0
                    and med_q_opm > 0.0
                    and q_opm > max(med_q_opm + 0.12, med_q_opm * 1.25)
                    and q_opm > prior_q_opm + 0.10
                ):
                    baseline_opm = max(med_q_opm, prior_q_opm)
                    ex = (q_opm - (baseline_opm + 0.05)) * q_rev
                    if ex > 0.0:
                        windfall_excess += ex
                        has_q_windfall = True
                        if qi == 0:
                            q0_windfall = ex
                        if qi in (0, 1):
                            q0_q1_windfall += ex
            if windfall_excess > 0.0 and ebit:
                ebit[0] = max(0.0, ebit[0] - windfall_excess)

    recent_q0_rev_yoy = 0.0
    recent_q0_ebit_yoy = 0.0
    recent_2q_rev_yoy = 0.0
    recent_2q_ebit_yoy = 0.0
    if len(recent_q) >= 6:
        r_q0, r_q4 = float(recent_q[0].get('revenue', 0.0)), float(recent_q[4].get('revenue', 0.0))
        e_q0 = max(0.0, float(recent_q[0].get('operatingIncome', 0.0)) - q0_windfall)
        e_q4 = float(recent_q[4].get('operatingIncome', 0.0))
        if r_q4 > 0.0:
            recent_q0_rev_yoy = (r_q0 / r_q4) - 1.0
        if e_q4 > 0.0:
            recent_q0_ebit_yoy = (e_q0 / e_q4) - 1.0

        r_2q_curr = float(recent_q[0].get('revenue', 0.0)) + float(recent_q[1].get('revenue', 0.0))
        r_2q_prev = float(recent_q[4].get('revenue', 0.0)) + float(recent_q[5].get('revenue', 0.0))
        e_2q_curr = max(0.0, (float(recent_q[0].get('operatingIncome', 0.0)) + float(recent_q[1].get('operatingIncome', 0.0))) - q0_q1_windfall)
        e_2q_prev = float(recent_q[4].get('operatingIncome', 0.0)) + float(recent_q[5].get('operatingIncome', 0.0))
        if r_2q_prev > 0.0:
            recent_2q_rev_yoy = (r_2q_curr / r_2q_prev) - 1.0
        if e_2q_prev > 0.0:
            recent_2q_ebit_yoy = (e_2q_curr / e_2q_prev) - 1.0

    is_digital_fintech = is_digital_fintech_compounder(data)
    is_homebuilder = is_fortress_homebuilder(data)
    is_cyclical_fortress = is_fortress_cyclical_compounder(data)
    is_specialty_insurer = is_specialty_insurer_compounder(data)
    archetype = detect_industry_archetype(data)

    nopat_series: List[float] = []
    cash_oe_series: List[float] = []
    oe_series: List[float] = []
    ocf_effective_series: List[float] = []
    oe_margin_series: List[float] = []
    op_margin_series: List[float] = []
    fcf_series: List[float] = []
    maint_capex_series: List[float] = []
    growth_capex_series: List[float] = []

    for i in range(n_periods):
        r_i = rev[i] if i < len(rev) else 0.0
        ebit_i = ebit[i] if i < len(ebit) else 0.0
        ebt_i = ebt[i] if i < len(ebt) else 0.0
        tax_i = tax[i] if i < len(tax) else 0.0
        ni_i = ni[i] if i < len(ni) else 0.0
        ocf_i = ocf[i] if i < len(ocf) else 0.0
        capex_i = abs(capex[i]) if i < len(capex) else 0.0
        sbc_i = max(0.0, sbc[i]) if i < len(sbc) else 0.0
        da_i = abs(da_cf[i]) if (i < len(da_cf) and da_cf[i] != 0.0) else (abs(da_is[i]) if i < len(da_is) else 0.0)
        wc_i = wc_chg[i] if i < len(wc_chg) else 0.0
        inv_cf_i = inv_cf[i] if i < len(inv_cf) else 0.0

        eff_tax = 0.21
        if ebt_i > 0.0 and tax_i >= 0.0:
            eff_tax = max(0.15, min(0.30, tax_i / ebt_i))

        # 2-Step Empirical Bounded Maintenance CapEx Protocol (1.0x - 1.05x D&A cap)
        maint_capex = min(capex_i, da_i * 1.05) if da_i > 0.0 else capex_i
        growth_capex_i = max(0.0, capex_i - maint_capex)
        maint_capex_series.append(maint_capex)
        growth_capex_series.append(growth_capex_i)

        if is_digital_fintech:
            excess_maint = max(0.0, maint_capex - da_i)
            levered_oe_i = ni_i - excess_maint
            nopat_sbc_adj = levered_oe_i
            cash_oe = levered_oe_i
            oe_i = levered_oe_i
            fcf_i = ni_i + da_i - capex_i
            ocf_effective_series.append(ni_i - maint_capex)
        elif is_specialty_insurer:
            amort_excess = max(0.0, min(da_i * 0.35, da_i - maint_capex))
            nopat_sbc_adj = (ebit_i + amort_excess) * (1.0 - eff_tax)
            cash_oe = nopat_sbc_adj
            oe_i = nopat_sbc_adj
            fcf_i = nopat_sbc_adj - growth_capex_i
            ocf_effective_series.append(ocf_i)
        else:
            amort_excess = max(0.0, min(da_i * 0.35, da_i - maint_capex))
            nopat_sbc_adj = (ebit_i + amort_excess) * (1.0 - eff_tax)

            if is_homebuilder:
                land_outflow_addback = -min(0.0, inv_cf_i)
                ocf_adj_i = ocf_i + land_outflow_addback
                wc_adj_i = wc_i + land_outflow_addback
            else:
                ocf_adj_i = ocf_i
                wc_adj_i = wc_i

            ocf_effective_series.append(ocf_adj_i)
            excess_wc_float = max(0.0, wc_adj_i - r_i * 0.05) if r_i > 0.0 else 0.0
            ocf_clean_i = ocf_adj_i - excess_wc_float
            cash_oe = ocf_clean_i - sbc_i - maint_capex

            if nopat_sbc_adj > 0.0 and cash_oe > 0.0:
                oe_i = 0.60 * nopat_sbc_adj + 0.40 * cash_oe
            elif is_cyclical_fortress and nopat_sbc_adj > 0.0 and ocf_i > 0.0:
                oe_i = nopat_sbc_adj
            else:
                oe_i = min(nopat_sbc_adj, cash_oe) if (nopat_sbc_adj < 0.0 or cash_oe < 0.0) else (0.50 * nopat_sbc_adj + 0.50 * cash_oe)
            fcf_i = ocf_clean_i - capex_i - sbc_i

        nopat_series.append(nopat_sbc_adj)
        cash_oe_series.append(cash_oe)
        oe_series.append(oe_i)
        fcf_series.append(fcf_i)

        if r_i > 0.0:
            op_margin_series.append(ebit_i / r_i)
            oe_margin_series.append(oe_i / r_i)
        else:
            op_margin_series.append(0.0)
            oe_margin_series.append(0.0)

    oe_ttm = oe_series[0]
    m_ttm = oe_margin_series[0]
    m_3y = sum(oe_margin_series[:min(3, n_periods)]) / min(3, n_periods)
    m_5y = sum(oe_margin_series[:min(5, n_periods)]) / min(5, n_periods)

    oe_3y_slice = oe_series[:min(3, n_periods)]
    oe_3y_mean = sum(oe_3y_slice) / len(oe_3y_slice)
    oe_3y_med = median(oe_3y_slice)
    oe_3y_anchor = 0.50 * oe_3y_mean + 0.50 * oe_3y_med

    oe_5y_slice = oe_series[:min(5, n_periods)]
    oe_10y_slice = oe_series[:min(10, n_periods)]
    oe_5y_norm = 0.50 * (sum(oe_5y_slice) / len(oe_5y_slice)) + 0.50 * median(oe_5y_slice)
    oe_10y_norm = 0.50 * (sum(oe_10y_slice) / len(oe_10y_slice)) + 0.50 * median(oe_10y_slice)
    full_cycle_oe0 = 0.50 * oe_5y_norm + 0.50 * oe_10y_norm
    oe_0_out = full_cycle_oe0 if is_cyclical_fortress else oe_3y_mean

    norm_margin = (0.45 * m_3y) + (0.35 * m_5y) + (0.20 * m_ttm)

    rev_cagr_3y = calc_cagr(rev, 3)
    rev_cagr_5y = calc_cagr(rev, 5)
    rev_cagr_9y = calc_cagr(rev, 9)
    csv_weighted_rev_g = 0.50 * rev_cagr_3y + 0.30 * rev_cagr_5y + 0.20 * rev_cagr_9y

    if is_cyclical_fortress:
        rev_shrinking = False
    else:
        rev_shrinking = (
            rev_cagr_3y < -0.002
            or (n_periods >= 3 and rev[0] < rev[2] * 0.98)
            or (n_periods >= 2 and rev[0] < rev[1] * 0.97)
        )
    if m_ttm < norm_margin and rev_shrinking:
        norm_margin = m_ttm

    is_cyclical = is_cyclical_industry(meta.get('sector', ''), meta.get('industry', ''))
    mean_rev_3y = sum(rev[:min(3, n_periods)]) / min(3, n_periods)
    if is_cyclical and rev[0] > mean_rev_3y * 1.12:
        sustainable_rev = mean_rev_3y * 1.05
    else:
        sustainable_rev = rev[0]

    scale_invariant_oe = sustainable_rev * norm_margin

    is_decelerating_sharply = (
        len(recent_q) >= 6
        and (
            (
                (recent_q0_ebit_yoy < -0.05 or recent_2q_ebit_yoy < -0.04)
                and recent_2q_rev_yoy < max(0.04, rev_cagr_3y * 0.40)
            )
            or (
                rev_cagr_3y >= 0.12
                and recent_2q_rev_yoy < min(0.05, rev_cagr_3y * 0.30)
            )
        )
    )

    gp_cagr_3y = calc_cagr(is_d.get('grossProfit', []), 3)
    is_reinvesting_compounder = (
        rev_cagr_3y >= 0.18
        and gp_cagr_3y >= 0.15
        and not rev_shrinking
        and (len(recent_q) < 6 or recent_2q_rev_yoy >= 0.15)
        and m_ttm < m_3y * 0.90
    )

    if is_cyclical_fortress:
        oe_norm = min(scale_invariant_oe, full_cycle_oe0)
    elif is_decelerating_sharply or is_homebuilder:
        oe_norm = min(scale_invariant_oe, oe_3y_anchor)
    elif is_reinvesting_compounder and scale_invariant_oe > oe_ttm * 1.15:
        oe_norm = 0.50 * oe_ttm + 0.50 * scale_invariant_oe
    else:
        oe_norm = scale_invariant_oe

    op_m_ttm = op_margin_series[0]
    op_m_3y = sum(op_margin_series[:min(3, n_periods)]) / min(3, n_periods)
    op_m_5y = sum(op_margin_series[:min(5, n_periods)]) / min(5, n_periods)
    q_stabilizing = True
    if len(recent_q) >= 2:
        q_stabilizing = float(recent_q[0].get('op_margin', 0.0)) >= float(recent_q[1].get('op_margin', 0.0)) - 0.005

    is_margin_trough = (
        (
            op_m_5y >= 0.10
            and op_m_ttm > 0.02
            and op_m_ttm < (op_m_5y * 0.72)
            and not rev_shrinking
            and q_stabilizing
        )
        or is_reinvesting_compounder
        or is_cyclical_fortress
    )

    ebit_cagr_3y = calc_cagr(ebit, 3)
    ebit_cagr_5y = calc_cagr(ebit, 5)
    oe_cagr_3y = calc_cagr(oe_series, 3)
    oe_cagr_5y = calc_cagr(oe_series, 5)
    oe_cagr_9y = calc_cagr(oe_series, 9)
    csv_weighted_oe_g = 0.50 * oe_cagr_3y + 0.30 * oe_cagr_5y + 0.20 * oe_cagr_9y

    g_3y = 0.55 * rev_cagr_3y + 0.45 * min(ebit_cagr_3y, rev_cagr_3y + 0.06) if rev_cagr_3y > -0.20 else rev_cagr_3y
    g_5y = 0.55 * rev_cagr_5y + 0.45 * min(ebit_cagr_5y, rev_cagr_5y + 0.05) if rev_cagr_5y > -0.20 else rev_cagr_5y
    hist_growth = 0.60 * g_3y + 0.40 * g_5y

    if is_cyclical_fortress:
        hist_growth = min(0.10, max(0.04, 0.50 * rev_cagr_5y + 0.50 * rev_cagr_9y))
    else:
        if is_decelerating_sharply:
            recent_vel = max(0.0, 0.60 * recent_2q_rev_yoy + 0.40 * max(-0.05, recent_q0_ebit_yoy))
            hist_growth = 0.48 * hist_growth + 0.52 * recent_vel
        if max(rev_cagr_3y, rev_cagr_5y) <= 0.01:
            hist_growth = min(hist_growth, max(rev_cagr_3y, rev_cagr_5y))

    return {
        'oe_ttm': oe_ttm,
        'oe_0': oe_0_out,
        'oe_3y_mean': oe_3y_mean,
        'oe_norm': oe_norm,
        'oe_3y_anchor': oe_3y_anchor,
        'oe_series': oe_series,
        'nopat_series': nopat_series,
        'cash_oe_series': cash_oe_series,
        'ocf_effective_series': ocf_effective_series,
        'fcf_series': fcf_series,
        'maint_capex_ttm': maint_capex_series[0] if maint_capex_series else 0.0,
        'growth_capex_ttm': growth_capex_series[0] if growth_capex_series else 0.0,
        'op_margin_series': op_margin_series,
        'oe_margin_series': oe_margin_series,
        'op_margin_ttm': op_m_ttm,
        'op_margin_3y': op_m_3y,
        'op_margin_5y': op_m_5y,
        'norm_margin': norm_margin,
        'is_margin_trough': is_margin_trough,
        'is_reinvesting_compounder': is_reinvesting_compounder,
        'is_digital_fintech': is_digital_fintech,
        'is_fortress_homebuilder': is_homebuilder,
        'is_fortress_cyclical': is_cyclical_fortress,
        'is_specialty_insurer': is_specialty_insurer,
        'archetype': archetype,
        'is_decelerating_sharply': is_decelerating_sharply,
        'has_q_windfall': has_q_windfall,
        'rev_shrinking': rev_shrinking,
        'rev_cagr_3y': rev_cagr_3y,
        'gp_cagr_3y': gp_cagr_3y,
        'rev_cagr_5y': rev_cagr_5y,
        'rev_cagr_9y': rev_cagr_9y,
        'csv_weighted_rev_g': csv_weighted_rev_g,
        'csv_weighted_oe_g': csv_weighted_oe_g,
        'recent_2q_rev_yoy': recent_2q_rev_yoy,
        'recent_q0_ebit_yoy': recent_q0_ebit_yoy,
        'fcf_cagr_3y': oe_cagr_3y,
        'fcf_cagr_5y': oe_cagr_5y,
        'hist_growth': hist_growth,
    }


def _empty_oe_result() -> Dict[str, Any]:
    return {
        'oe_ttm': 0.0, 'oe_0': 0.0, 'oe_3y_mean': 0.0, 'oe_norm': 0.0, 'oe_3y_anchor': 0.0,
        'oe_series': [], 'nopat_series': [], 'cash_oe_series': [], 'ocf_effective_series': [],
        'fcf_series': [], 'maint_capex_ttm': 0.0, 'growth_capex_ttm': 0.0,
        'op_margin_series': [], 'oe_margin_series': [],
        'op_margin_ttm': 0.0, 'op_margin_3y': 0.0, 'op_margin_5y': 0.0,
        'norm_margin': 0.0, 'is_margin_trough': False,
        'is_reinvesting_compounder': False, 'is_digital_fintech': False,
        'is_fortress_homebuilder': False, 'is_fortress_cyclical': False,
        'is_specialty_insurer': False, 'archetype': 'Standard',
        'is_decelerating_sharply': False, 'has_q_windfall': False, 'rev_shrinking': False,
        'rev_cagr_3y': 0.0, 'gp_cagr_3y': 0.0, 'rev_cagr_5y': 0.0, 'rev_cagr_9y': 0.0,
        'csv_weighted_rev_g': 0.0, 'csv_weighted_oe_g': 0.0,
        'recent_2q_rev_yoy': 0.0, 'recent_q0_ebit_yoy': 0.0,
        'fcf_cagr_3y': 0.0, 'fcf_cagr_5y': 0.0, 'hist_growth': 0.0,
    }


# ============================================================================
# 4. REINVESTMENT EFFICIENCY (ROIC, ECONOMIC RORC & MARGINAL ROIIC)
# ============================================================================

def compute_roiic(data: Dict[str, Any]) -> Dict[str, Any]:
    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    cf_d = data.get('cf', {})

    ebit = is_d.get('operatingIncome', [])
    ebt = is_d.get('incomeBeforeTax', [])
    tax = is_d.get('incomeTaxExpense', [])
    ni = is_d.get('netIncome', [])
    da_is = is_d.get('depreciationAndAmortization', [])

    total_assets = bs_d.get('totalAssets', [])
    cash = _get_cash_series(bs_d)
    curr_liab = bs_d.get('totalCurrentLiabilities', [])
    st_debt = bs_d.get('shortTermDebt', [])
    total_equity = _get_equity_series(bs_d)
    total_debt = bs_d.get('totalDebt', [])
    goodwill = bs_d.get('goodwillAndIntangibleAssets', [])
    if not any(goodwill):
        goodwill = bs_d.get('goodwill', [])

    capex = _get_capex_series(cf_d)
    da_cf = cf_d.get('depreciationAndAmortization', [])
    div_paid = cf_d.get('commonDividendsPaid', [])
    if not any(div_paid):
        div_paid = cf_d.get('netDividendsPaid', [])

    n_periods = min(len(ebit), max(len(total_assets), len(total_equity)))
    if n_periods == 0:
        return {
            'roic_ttm': 0.12, 'roic_3y_avg': 0.12, 'roic_5y_avg': 0.12, 'roic_10y_avg': 0.12,
            'marginal_roiic': 0.12, 'economic_rorc': 0.12, 'ic_ttm': 0.0, 'nopat_ttm': 0.0,
            'roic_series': [], 'is_capital_destructive': False,
        }

    dig_fin = is_digital_fintech_compounder(data)
    spec_ins = is_specialty_insurer_compounder(data)

    nopat_series: List[float] = []
    ic_series: List[float] = []
    tangible_ic_series: List[float] = []
    roic_series: List[float] = []

    for i in range(n_periods):
        ebit_i = float(ebit[i]) if i < len(ebit) else 0.0
        ebt_i = float(ebt[i]) if i < len(ebt) else 0.0
        tax_i = float(tax[i]) if i < len(tax) else 0.0
        ni_i = float(ni[i]) if i < len(ni) else 0.0
        capex_i = abs(float(capex[i])) if i < len(capex) else 0.0
        da_i = abs(float(da_cf[i])) if (i < len(da_cf) and da_cf[i] != 0) else (abs(float(da_is[i])) if i < len(da_is) else 0.0)

        eff_tax = 0.21
        if ebt_i > 0.0 and tax_i >= 0.0:
            eff_tax = max(0.15, min(0.30, tax_i / ebt_i))

        maint_i = min(capex_i, da_i * 1.05) if da_i > 0.0 else capex_i
        ta_i = float(total_assets[i]) if i < len(total_assets) else 0.0
        c_i = float(cash[i]) if i < len(cash) else 0.0
        cl_i = float(curr_liab[i]) if i < len(curr_liab) else 0.0
        std_i = float(st_debt[i]) if i < len(st_debt) else 0.0
        eq_i = float(total_equity[i]) if i < len(total_equity) else 0.0
        td_i = float(total_debt[i]) if i < len(total_debt) else 0.0
        gw_i = max(0.0, float(goodwill[i])) if i < len(goodwill) else 0.0

        if dig_fin:
            nopat_i = ni_i - maint_i
            eq_next = float(total_equity[i + 1]) if (i + 1 < len(total_equity) and float(total_equity[i + 1]) > 0.0) else eq_i
            avg_eq_i = 0.5 * (eq_i + eq_next) if eq_i > 0.0 else max(1.0, ta_i * 0.12)
            ic_i = max(1.0, avg_eq_i - gw_i)
            tang_ic = ic_i
        elif spec_ins:
            nopat_i = ebit_i * (1.0 - eff_tax)
            eq_next = float(total_equity[i + 1]) if (i + 1 < len(total_equity) and float(total_equity[i + 1]) > 0.0) else eq_i
            avg_eq_i = 0.5 * (eq_i + eq_next) if eq_i > 0.0 else max(1.0, ta_i * 0.15)
            ic_i = max(1.0, avg_eq_i + td_i - 0.50 * gw_i)
            tang_ic = ic_i
        else:
            nopat_i = ebit_i * (1.0 - eff_tax)
            non_debt_cl = max(0.0, cl_i - std_i)
            ic_op = (ta_i - non_debt_cl - c_i) if ta_i > 0.0 else 0.0
            ic_fin = td_i + eq_i - c_i
            ic_i = max(ic_op, ic_fin)
            floor_ic = max(1.0, ta_i * 0.15) if ta_i > 0.0 else max(1.0, abs(nopat_i) * 2.0)
            if ic_i <= max(1.0, ta_i * 0.08):
                ic_i = floor_ic
            tang_ic = max(ta_i * 0.10 if ta_i > 0.0 else 1.0, ic_i - 0.50 * gw_i)

        nopat_series.append(nopat_i)
        ic_series.append(ic_i)
        tangible_ic_series.append(tang_ic)
        r_i = (nopat_i / tang_ic) if tang_ic > 0.0 else 0.0
        roic_series.append(max(-0.50, min(1.00, r_i)))

    roic_ttm = roic_series[0]
    roic_3y_avg = sum(roic_series[:min(3, len(roic_series))]) / min(3, len(roic_series))
    roic_5y_avg = sum(roic_series[:min(5, len(roic_series))]) / min(5, len(roic_series))
    roic_10y_avg = sum(roic_series[:min(10, len(roic_series))]) / min(10, len(roic_series))

    economic_rorc = roic_3y_avg
    span = min(len(ni) - 1, len(nopat_series) - 1, 5)
    delta_nopat = 0.0
    if span >= 3 and len(nopat_series) > span:
        cum_retained_ni = 0.0
        for j in range(span):
            ni_j = float(ni[j]) if j < len(ni) else 0.0
            div_j = abs(float(div_paid[j])) if j < len(div_paid) else 0.0
            cum_retained_ni += (ni_j - div_j)

        end_nopat = 0.5 * nopat_series[0] + 0.5 * (sum(nopat_series[:min(3, len(nopat_series))]) / min(3, len(nopat_series)))
        start_nopat = 0.5 * nopat_series[span] + 0.5 * nopat_series[max(0, span - 1)]
        delta_nopat = end_nopat - start_nopat
        if cum_retained_ni > max(10.0, abs(start_nopat) * 0.20):
            economic_rorc = max(-0.20, min(0.45, delta_nopat / cum_retained_ni))

    inc_roiic = roic_3y_avg
    if span >= 3 and len(tangible_ic_series) > span:
        end_ic = 0.5 * tangible_ic_series[0] + 0.5 * tangible_ic_series[1]
        start_ic = 0.5 * tangible_ic_series[span] + 0.5 * tangible_ic_series[max(0, span - 1)]
        delta_ic = max(1.0, end_ic - start_ic)
        if delta_ic > tangible_ic_series[span] * 0.08:
            inc_roiic = max(-0.20, min(0.45, delta_nopat / delta_ic))

    long_term_nopat_growing = (
        len(nopat_series) >= 5
        and nopat_series[0] > nopat_series[-1] * 1.10
        and roic_3y_avg >= 0.15
        and roic_ttm >= 0.12
    )
    is_capital_destructive = (
        delta_nopat < 0.0
        and (economic_rorc < 0.08 or inc_roiic < 0.08)
        and not long_term_nopat_growing
    )

    if is_capital_destructive:
        marginal_roiic = max(0.05, min(0.08, roic_3y_avg * 0.50))
    else:
        best_eff = max(inc_roiic, economic_rorc)
        blended = 0.50 * best_eff + 0.50 * roic_3y_avg
        marginal_roiic = min(0.45, max(min(blended, roic_3y_avg * 1.25), roic_3y_avg * 0.80))

    return {
        'roic_ttm': roic_ttm,
        'roic_3y_avg': roic_3y_avg,
        'roic_5y_avg': roic_5y_avg,
        'roic_10y_avg': roic_10y_avg,
        'marginal_roiic': marginal_roiic,
        'economic_rorc': economic_rorc,
        'ic_ttm': ic_series[0],
        'nopat_ttm': nopat_series[0],
        'roic_series': roic_series,
        'is_capital_destructive': is_capital_destructive,
    }


# ============================================================================
# 5. ZERO-GROWTH EPV FLOOR (NATIVE OPS -> USD PER ADS OUTPUT)
# ============================================================================

def compute_epv_floor(data: Dict[str, Any], oe_results: Dict[str, Any]) -> Dict[str, Any]:
    bridge = resolve_currency_bridge(data)
    bs_d = data.get('bs', {})

    oe_norm = float(oe_results.get('oe_norm', 0.0))
    oe_ttm = float(oe_results.get('oe_ttm', 0.0))
    is_reinv_compounder = bool(oe_results.get('is_reinvesting_compounder', False))
    dig_fin = bool(oe_results.get('is_digital_fintech', False))
    spec_ins = bool(oe_results.get('is_specialty_insurer', False))

    eq0 = _first(_get_equity_series(bs_d))
    assets0 = _first(bs_d.get('totalAssets'))
    debt_info = compute_isolated_debt(data)
    cash = debt_info['raw_cash']

    if dig_fin:
        excess_cap = max(0.0, eq0 - 0.12 * assets0)
        debt = 0.0
        net_cash = excess_cap
        sustainable_cf = oe_norm
    elif spec_ins:
        debt = debt_info['raw_debt']
        net_cash = min(0.0, cash - debt)
        sustainable_cf = min(oe_norm, 0.75 * oe_norm + 0.25 * oe_ttm) if oe_ttm > 0.0 else oe_norm
    else:
        debt = debt_info['adj_debt']
        net_cash = cash - debt
        if is_reinv_compounder:
            sustainable_cf = oe_norm
        else:
            sustainable_cf = min(oe_norm, 0.75 * oe_norm + 0.25 * oe_ttm) if oe_ttm > 0.0 else oe_norm

    epv_ops = max(0.0, sustainable_cf / STATIC_HURDLE)
    epv_equity = max(0.0, epv_ops + net_cash)

    epv_per_share_usd = equity_home_to_usd_per_share(epv_equity, bridge)
    epv_per_share_native = equity_home_to_native_per_ordinary(epv_equity, bridge)

    price_usd = bridge['price_usd']
    mcap_home = bridge['mcap_home']
    epv_ratio = 0.0
    if mcap_home > 0.0 and epv_equity > 0.0:
        epv_ratio = epv_equity / mcap_home
    elif price_usd > 0.0 and epv_per_share_usd > 0.0:
        epv_ratio = epv_per_share_usd / price_usd

    return {
        'epv_ops': epv_ops,
        'epv_equity': epv_equity,
        'epv_per_share': epv_per_share_usd,
        'epv_per_share_native': epv_per_share_native,
        'epv_ratio': epv_ratio,
        'net_cash': net_cash,
        'cash': cash,
        'debt': debt,
        'diluted_shares': bridge['traded_shares'],
        'ordinary_shares': bridge['ordinary_shares'],
        'ads_ratio_implied': bridge['ads_ratio_implied'],
    }


# ============================================================================
# 6. BOLSA 6.0 10-YEAR CASH MULTIPLE & 13 OKRs (NATIVE CURRENCY PURE)
# ============================================================================

def compute_bolsa_6_0(
    data: Dict[str, Any],
    oe_results: Dict[str, Any],
    epv_results: Dict[str, Any],
    reinv_results: Dict[str, Any],
) -> Dict[str, Any]:
    bridge = resolve_currency_bridge(data)
    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    cf_d = data.get('cf', {})

    mcap_home = bridge['mcap_home']
    rev = [float(x) for x in is_d.get('revenue', [])]
    ni = [float(x) for x in is_d.get('netIncome', [])]
    rd_raw = [max(0.0, float(x)) for x in is_d.get('researchAndDevelopmentExpenses', [])]
    ocf = [float(x) for x in _get_ocf_series(cf_d)]

    equity = [float(x) for x in _get_equity_series(bs_d)]
    retained = [float(x) for x in bs_d.get('retainedEarnings', [])]
    curr_assets = [float(x) for x in bs_d.get('totalCurrentAssets', [])]
    curr_liab = [float(x) for x in bs_d.get('totalCurrentLiabilities', [])]

    slices_oe = [float(x) for x in oe_results.get('oe_series', [])]
    if not slices_oe:
        return _empty_bolsa_result()

    # Universal 3-Year Trailing Average OE_0 (5Y-10Y full-cycle for Fortress Cyclical Compounders)
    if oe_results.get('is_fortress_cyclical') and float(oe_results.get('oe_0') or 0.0) > 0.0:
        oe_0 = float(oe_results['oe_0'])
    else:
        oe_3y_window = slices_oe[:min(3, len(slices_oe))]
        oe_0 = sum(oe_3y_window) / float(len(oe_3y_window)) if oe_3y_window else 0.0

    rev_cagr_3y = float(oe_results.get('rev_cagr_3y', calc_cagr_zero_fallback(rev, 3)))
    rev_cagr_5y = float(oe_results.get('rev_cagr_5y', calc_cagr_zero_fallback(rev, 5)))
    rev_cagr_7y = calc_cagr_zero_fallback(rev, 7) if len(rev) >= 2 else rev_cagr_5y
    roic_3y_avg = float(reinv_results.get('roic_3y_avg', 0.12))
    roic_5y_avg = float(reinv_results.get('roic_5y_avg', roic_3y_avg))

    def get_ma3(offset: int) -> float:
        sub = slices_oe[offset: offset + 3]
        return (sum(sub) / float(len(sub))) if sub else 0.0

    ma3_0 = oe_0
    ma3_3 = get_ma3(3)
    ma3_5 = get_ma3(5)
    ma3_7 = get_ma3(7)

    def get_variation(base_ma: float, past_ma: float, horizon_yrs: int, rev_fallback: float) -> float:
        if past_ma <= 0.0 or base_ma <= 0.0:
            return rev_fallback
        try:
            v = (base_ma / past_ma) ** (1.0 / float(horizon_yrs)) - 1.0
            return max(-0.30, min(0.50, v))
        except Exception:
            return rev_fallback

    var_3y = get_variation(ma3_0, ma3_3, 3, rev_cagr_3y)
    var_5y = get_variation(ma3_0, ma3_5, 5, rev_cagr_5y)
    var_7y = get_variation(ma3_0, ma3_7, 7, rev_cagr_7y)

    g_bolsa_raw = (var_3y + var_5y + var_7y) / 3.0
    is_high_grower = (rev_cagr_3y >= 0.20 and roic_3y_avg >= 0.15)
    g_bolsa_cap = 0.20 if is_high_grower else 0.15
    g_bolsa_capped = max(-0.15, min(g_bolsa_cap, g_bolsa_raw))

    # Canonical Bolsa 6.0 10-Year Discounted Cash Sum (zero residual/terminal value)
    pv_10 = (
        sum((oe_0 * ((1.0 + g_bolsa_capped) ** t)) / ((1.0 + STATIC_HURDLE) ** t) for t in range(1, 11))
        if oe_0 > 0.0 else 0.0
    )
    bolsa_multiple = (mcap_home / pv_10) if (pv_10 > 0.0 and mcap_home > 0.0) else 999.0
    bolsa_tier = (
        "PRIME BUY (<= 0.70x / 30%+ MoS on 10-Yr Cash Alone)" if bolsa_multiple <= 0.70
        else "SELECT EXCEPTIONAL ONLY (0.71x – 1.00x)" if bolsa_multiple <= 1.00
        else "EXCEEDS 10-YR CASH PARITY (> 1.00x / Terminal Value Dependent)"
    )

    # Secondary read-only diagnostic: Reinvestment-adjusted PV_10 (never modifies OKR 5 or primary verdict)
    eff_roic_diag = max(0.08, float(reinv_results.get('marginal_roiic', roic_3y_avg)), roic_3y_avg)
    diag_rr = min(0.65, max(0.0, g_bolsa_capped / eff_roic_diag)) if g_bolsa_capped > 0.0 else 0.0
    pv_10_reinv_adj = pv_10 * (1.0 - diag_rr)
    bolsa_reinv_adj_multiple = (mcap_home / pv_10_reinv_adj) if (pv_10_reinv_adj > 0.0 and mcap_home > 0.0) else 999.0

    # Dynamic Tech R&D Capitalization Mechanical Spectrum (0% | 50% | 75%) with 5-year amortization drag
    rd_spectrum: Dict[str, Any] = {}
    has_rd = (len(rd_raw) > 0 and rd_raw[0] > 0.0)
    for pct_label, alpha in [("0% (GAAP)", 0.00), ("50% (Baseline)", 0.50), ("75% (Expansion)", 0.75)]:
        if not has_rd or alpha == 0.0:
            rd_spectrum[pct_label] = {
                'alpha': alpha,
                'oe_0': round(oe_0, 2),
                'pv_10': round(pv_10, 2),
                'bolsa_multiple': round(bolsa_multiple, 2),
                'tier': bolsa_tier,
            }
        else:
            slices_oe_rd: List[float] = []
            for s_i in range(len(slices_oe)):
                rd_curr = rd_raw[s_i] if s_i < len(rd_raw) else 0.0
                prior_5_rd = rd_raw[s_i + 1: s_i + 6]
                amort_drag = (sum(prior_5_rd) / float(len(prior_5_rd))) if prior_5_rd else rd_curr * 0.75
                net_rd_addition = alpha * (1.0 - 0.21) * (rd_curr - amort_drag)
                slices_oe_rd.append(slices_oe[s_i] + net_rd_addition)

            win_rd = slices_oe_rd[:min(3, len(slices_oe_rd))]
            oe_0_rd = sum(win_rd) / float(len(win_rd)) if win_rd else 0.0
            pv_10_rd = (
                sum((oe_0_rd * ((1.0 + g_bolsa_capped) ** t)) / ((1.0 + STATIC_HURDLE) ** t) for t in range(1, 11))
                if oe_0_rd > 0.0 else 0.0
            )
            bm_rd = (mcap_home / pv_10_rd) if (pv_10_rd > 0.0 and mcap_home > 0.0) else 999.0
            tier_rd = (
                "PRIME BUY (<= 0.70x)" if bm_rd <= 0.70
                else "SELECT EXCEPTIONAL ONLY (0.71x – 1.00x)" if bm_rd <= 1.00
                else "EXCEEDS 10-YR CASH PARITY (> 1.00x)"
            )
            rd_spectrum[pct_label] = {
                'alpha': alpha,
                'oe_0': round(oe_0_rd, 2),
                'pv_10': round(pv_10_rd, 2),
                'bolsa_multiple': round(bm_rd, 2),
                'tier': tier_rd,
            }

    # 13 Quantitative Bolsa 6.0 OKRs (100% Native Currency — zero USD mixing!)
    solv = audit_two_pillar_solvency(data, oe_0)
    debt_info = compute_isolated_debt(data)
    raw_cash = debt_info['raw_cash']
    raw_debt = debt_info['raw_debt']

    eq_val_0 = equity[0] if equity else 0.0
    retained_0 = retained[0] if retained else 0.0
    curr_a_0 = curr_assets[0] if curr_assets else 0.0
    curr_l_0 = curr_liab[0] if curr_liab else 1.0
    ocf_0 = ocf[0] if ocf else 0.0
    ni_0 = ni[0] if ni else 0.0

    cannibal = is_share_cannibal_equity(eq_val_0, retained_0, oe_0)
    effective_equity = (
        retained_0 if (eq_val_0 <= 0.0 and retained_0 > 0.0)
        else (max(1.0, eq_val_0) if eq_val_0 > 0.0 else 0.0)
    )

    gw_intang_0 = max(0.0, _first(bs_d.get('goodwillAndIntangibleAssets'), _first(bs_d.get('goodwill'))))
    if eq_val_0 > 0.0:
        tangible_eq = eq_val_0 - gw_intang_0
        effective_tangible_eq = max(1.0, tangible_eq) if tangible_eq > 0.0 else effective_equity
    else:
        effective_tangible_eq = effective_equity

    okr1_val = (oe_0 / effective_tangible_eq) * 100.0 if effective_tangible_eq > 0.0 else 0.0
    okr1_pass = (okr1_val >= 20.0)
    okr2_val = (oe_0 / effective_equity) * 100.0 if effective_equity > 0.0 else 0.0
    okr2_pass = (okr2_val >= 12.0)

    okr3_pass = bool(solv['passes_solvency'])
    okr3_desc = str(solv['desc'])

    # OKR 4, 12, 13 strictly use mcap_home against native oe_0 and native ni_0!
    p_oe = (mcap_home / oe_0) if (oe_0 > 0.0 and mcap_home > 0.0) else 999.0
    okr4_pass = (p_oe < 15.0)
    okr5_pass = (bolsa_multiple <= 0.70)
    okr6_pass = (g_bolsa_raw >= 0.15)
    okr7_pass = (var_3y > 0.0 and var_5y > 0.0 and var_7y > 0.0)

    mean_rev_g = (rev_cagr_3y + rev_cagr_5y + rev_cagr_7y) / 3.0
    okr8_pass = (mean_rev_g >= 0.06)

    raw_cr = (curr_a_0 / curr_l_0) if curr_l_0 > 0.0 else 0.0
    is_neg_wc_float = (raw_cr < 2.0 and ocf_0 > 0.0 and raw_cash > raw_debt)
    okr9_pass = (raw_cr > 2.0 or is_neg_wc_float)
    okr9_desc = f"{raw_cr:.2f}x (Negative-WC Float Model)" if is_neg_wc_float else f"{raw_cr:.2f}x"

    okr10_pass = (roic_3y_avg >= 0.12 and roic_5y_avg >= 0.12)

    roe_vals = [
        float(ni[j]) / float(equity[j])
        for j in range(min(5, len(ni), len(equity)))
        if float(equity[j]) > 0.0
    ]
    if cannibal and not roe_vals:
        roe_3y_avg = roic_3y_avg
        roe_5y_avg = roic_5y_avg
    else:
        roe_3y_slice = roe_vals[:min(3, len(roe_vals))]
        roe_3y_avg = (sum(roe_3y_slice) / len(roe_3y_slice)) if roe_3y_slice else 0.0
        roe_5y_avg = (sum(roe_vals) / len(roe_vals)) if roe_vals else 0.0
    okr11_pass = (roe_3y_avg >= 0.12 and roe_5y_avg >= 0.12)

    oe_yield = (oe_0 / mcap_home) * 100.0 if mcap_home > 0.0 else 0.0
    okr12_val = ((oe_yield + g_bolsa_capped * 100.0) / p_oe) if (0.0 < p_oe < 900.0) else 0.0
    okr12_pass = (okr12_val >= 2.0)

    pe_ratio = (mcap_home / ni_0) if (ni_0 > 0.0 and mcap_home > 0.0) else 999.0
    e_yield = (ni_0 / mcap_home) * 100.0 if (ni_0 > 0.0 and mcap_home > 0.0) else 0.0
    okr13_val = ((e_yield + g_bolsa_capped * 100.0) / pe_ratio) if (0.0 < pe_ratio < 900.0) else 0.0
    okr13_pass = (okr13_val >= 2.0)

    okr_scorecard = [
        {"id": "KR-1", "name": "OE / Net Tangible Equity >= 20%", "value": f"{okr1_val:.1f}%", "passed": okr1_pass, "target": ">= 20.0%"},
        {"id": "KR-2", "name": "OE / Stockholders' Equity >= 12%", "value": f"{okr2_val:.1f}%", "passed": okr2_pass, "target": ">= 12.0%"},
        {"id": "KR-3", "name": "Two-Pillar Solvency (Debt / Equity & Debt / OE)", "value": okr3_desc, "passed": okr3_pass, "target": "<= 0.50x & ND/OE <= 3.5x"},
        {"id": "KR-4", "name": "Valuation (P / OE_0 < 15.0x)", "value": f"{p_oe:.1f}x", "passed": okr4_pass, "target": "< 15.0x"},
        {"id": "KR-5", "name": "Bolsa 6.0 10-Yr Cash Multiple <= 0.70x", "value": f"{bolsa_multiple:.2f}x", "passed": okr5_pass, "target": "<= 0.70x"},
        {"id": "KR-6", "name": "Tri-Horizon OE Growth Average >= 15.0%", "value": f"{g_bolsa_raw * 100.0:.1f}%", "passed": okr6_pass, "target": ">= 15.0%"},
        {"id": "KR-7", "name": "3 Consecutive Positive Annual OE Variations", "value": "Positive Trend" if okr7_pass else "Declining Horizon", "passed": okr7_pass, "target": "All > 0%"},
        {"id": "KR-8", "name": "Tri-Horizon Revenue Growth Average >= 6.0%", "value": f"{mean_rev_g * 100.0:.1f}%", "passed": okr8_pass, "target": ">= 6.0%"},
        {"id": "KR-9", "name": "Liquidity (Current Ratio > 2.0x)", "value": okr9_desc, "passed": okr9_pass, "target": "> 2.0x"},
        {"id": "KR-10", "name": "5Y vs 3Y Return on Capital Stability", "value": f"{roic_5y_avg * 100.0:.1f}% / {roic_3y_avg * 100.0:.1f}%", "passed": okr10_pass, "target": "Stable >= 12%"},
        {"id": "KR-11", "name": "5Y vs 3Y Return on Equity Stability", "value": f"{roe_5y_avg * 100.0:.1f}% / {roe_3y_avg * 100.0:.1f}%", "passed": okr11_pass, "target": "Stable >= 12%"},
        {"id": "KR-12", "name": "Cash-Return Lynch Ratio >= 2.0", "value": f"{okr12_val:.2f}", "passed": okr12_pass, "target": ">= 2.0"},
        {"id": "KR-13", "name": "Earnings-Return Lynch Ratio >= 2.0", "value": f"{okr13_val:.2f}", "passed": okr13_pass, "target": ">= 2.0"},
    ]
    okr_passed_count = sum(1 for o in okr_scorecard if o["passed"])

    return {
        'oe_0': oe_0,
        'ma3_0': ma3_0, 'ma3_3': ma3_3, 'ma3_5': ma3_5, 'ma3_7': ma3_7,
        'var_3y': var_3y, 'var_5y': var_5y, 'var_7y': var_7y,
        'g_bolsa_raw': g_bolsa_raw,
        'g_bolsa_capped': g_bolsa_capped,
        'g_bolsa_cap': g_bolsa_cap,
        'g_bolsa_raw_pct': g_bolsa_raw * 100.0,
        'g_bolsa_capped_pct': g_bolsa_capped * 100.0,
        'pv_10': pv_10,
        'bolsa_multiple': bolsa_multiple,
        'bolsa_reinv_adj_multiple': round(bolsa_reinv_adj_multiple, 2),
        'bolsa_tier': bolsa_tier,
        'p_oe': p_oe,
        'lynch_cash_ratio': okr12_val,
        'lynch_earnings_ratio': okr13_val,
        'is_share_cannibal_equity': cannibal,
        'is_neg_wc_float': is_neg_wc_float,
        'solvency': solv,
        'okr_scorecard': okr_scorecard,
        'okr_passed_count': okr_passed_count,
        'okr_score_str': f"{okr_passed_count}/13",
        'has_rd': has_rd,
        'rd_spectrum': rd_spectrum,
    }


def _empty_bolsa_result() -> Dict[str, Any]:
    return {
        'oe_0': 0.0, 'ma3_0': 0.0, 'ma3_3': 0.0, 'ma3_5': 0.0, 'ma3_7': 0.0,
        'var_3y': 0.0, 'var_5y': 0.0, 'var_7y': 0.0,
        'g_bolsa_raw': 0.0, 'g_bolsa_capped': 0.0, 'g_bolsa_cap': 0.15,
        'g_bolsa_raw_pct': 0.0, 'g_bolsa_capped_pct': 0.0,
        'pv_10': 0.0, 'bolsa_multiple': 999.0, 'bolsa_reinv_adj_multiple': 999.0,
        'bolsa_tier': 'EXCEEDS 10-YR CASH PARITY (> 1.00x / Terminal Value Dependent)',
        'p_oe': 999.0, 'lynch_cash_ratio': 0.0, 'lynch_earnings_ratio': 0.0,
        'is_share_cannibal_equity': False, 'is_neg_wc_float': False,
        'solvency': {}, 'okr_scorecard': [], 'okr_passed_count': 0,
        'okr_score_str': '0/13', 'has_rd': False, 'rd_spectrum': {},
    }


# ============================================================================
# 7. 3-STAGE PROBABILISTIC DCF & REINVESTMENT-ADJUSTED REVERSE DCF
# ============================================================================

def project_3stage_scenario(
    base_nopat: float,
    g_s1: float, rr_s1: float,
    g_s2: float, rr_s2: float,
    g_s3: float, rr_s3: float,
    g_term: float, rr_term: float,
) -> float:
    """
    3-Stage 10-Year CAP Decay DCF (Years 1-3, Years 4-6, Years 7-10) at static 10.0%
    hurdle rate with explicit Free-Growth Trap reinvestment drag: FCF_t = NOPAT_t * (1 - rr_t).
    """
    r = STATIC_HURDLE
    pv_sum = 0.0
    curr_nopat = base_nopat
    for yr in range(1, 11):
        if yr <= 3:
            g, rr = g_s1, rr_s1
        elif yr <= 6:
            g, rr = g_s2, rr_s2
        else:
            g, rr = g_s3, rr_s3
        curr_nopat = curr_nopat * (1.0 + g)
        fcf_t = curr_nopat * (1.0 - rr)
        pv_sum += fcf_t / ((1.0 + r) ** yr)

    nopat_y11 = curr_nopat * (1.0 + g_term)
    fcf_y11 = nopat_y11 * (1.0 - rr_term)
    tv = fcf_y11 / (r - g_term)
    pv_tv = tv / ((1.0 + r) ** 10)
    return pv_sum + pv_tv


def _dcf_shared_parameters(
    data: Dict[str, Any],
    oe_results: Dict[str, Any],
    reinv_results: Dict[str, Any],
    bolsa_results: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    meta = data.get('meta', {})
    rev_series = data.get('is', {}).get('revenue', [])
    gp_series = data.get('is', {}).get('grossProfit', [])
    gm_0 = (float(gp_series[0]) / float(rev_series[0])) if (rev_series and gp_series and float(rev_series[0]) > 0.0) else 0.50

    sector = meta.get('sector', '')
    industry = meta.get('industry', '')
    is_cyc = is_cyclical_industry(sector, industry) or ('engineering' in industry.lower()) or ('construction' in industry.lower())

    marginal_roiic = float(reinv_results.get('marginal_roiic', 0.12))
    economic_rorc = float(reinv_results.get('economic_rorc', marginal_roiic))
    roic_3y = float(reinv_results.get('roic_3y_avg', 0.10))

    eff_roiic = max(0.05, marginal_roiic, economic_rorc, roic_3y * 0.85)
    if gm_0 < 0.35 or is_cyc:
        eff_roiic = min(0.38, eff_roiic)

    oe_norm = float(oe_results.get('oe_norm', 0.0))
    oe_0 = float((bolsa_results.get('oe_0') if bolsa_results else None) or oe_results.get('oe_0') or oe_results.get('oe_3y_anchor', oe_norm))

    rev_spiked = False
    if rev_series and len(rev_series) >= 3 and float(rev_series[0]) > 0.0:
        rev_mean_3y = sum(float(x) for x in rev_series[:3]) / 3.0
        is_steady_monotonic_grower = (
            len(rev_series) >= 4
            and float(rev_series[3]) > 0.0
            and float(rev_series[0]) > float(rev_series[1]) * 1.12
            and float(rev_series[1]) > float(rev_series[2]) * 1.12
            and float(rev_series[2]) > float(rev_series[3]) * 1.10
        )
        if float(rev_series[0]) > (rev_mean_3y * 1.25) and not is_steady_monotonic_grower:
            rev_spiked = True

    base_start_oe = (0.50 * oe_0 + 0.50 * oe_norm) if (rev_spiked and oe_0 > 0.0) else oe_norm

    return {
        'eff_roiic': eff_roiic,
        'term_roiic': max(0.15, min(0.30, eff_roiic)),
        'roic_3y': roic_3y,
        'oe_0': oe_0,
        'oe_norm': oe_norm,
        'rev_spiked': rev_spiked,
        'base_start_oe': base_start_oe,
    }


def _calc_reinvestment_rate(g_rate: float, eff_roiic: float, is_trough: bool = False) -> float:
    if g_rate <= 0.0:
        return 0.0
    raw_rr = g_rate / max(0.05, eff_roiic)
    if is_trough:
        return min(0.30, raw_rr * 0.65)
    return min(0.65, max(0.0, raw_rr))


def compute_probabilistic_dcf(
    data: Dict[str, Any],
    oe_results: Dict[str, Any],
    reinv_results: Dict[str, Any],
    epv_results: Dict[str, Any],
    bolsa_results: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    25% Bear / 50% Base / 25% Bull 3-Stage 10-Year CAP Decay DCF.
    Enterprise & Equity Values run strictly in native reporting currency;
    per-share outputs convert cleanly to USD per traded share/ADS.
    """
    bridge = resolve_currency_bridge(data)
    oe_norm = float(oe_results.get('oe_norm', 0.0))
    oe_ttm = float(oe_results.get('oe_ttm', oe_norm))
    is_trough = bool(oe_results.get('is_margin_trough', False))
    rev_shrinking = bool(oe_results.get('rev_shrinking', False))
    hist_growth = float(oe_results.get('hist_growth', 0.0))
    csv_rev_g = float(oe_results.get('csv_weighted_rev_g', oe_results.get('rev_cagr_3y', 0.0)))
    net_cash = float(epv_results.get('net_cash', 0.0))

    if oe_norm <= 0.0 or bridge['traded_shares'] <= 0.0:
        return {
            'iv_bear': 0.0, 'iv_base': 0.0, 'iv_bull': 0.0,
            'iv_expected': 0.0, 'iv_expected_native': 0.0,
            'eq_expected': 0.0, 'mos_pct': -100.0,
            'reinv_rate_base': 0.0, 'g_base': 0.0,
        }

    p = _dcf_shared_parameters(data, oe_results, reinv_results, bolsa_results)
    eff_roiic = p['eff_roiic']
    term_roiic = p['term_roiic']
    roic_3y = p['roic_3y']
    oe_0 = p['oe_0']
    base_start_oe = p['base_start_oe']

    g_base_s1 = max(0.02, min(0.20, hist_growth * 0.85))
    if rev_shrinking:
        g_base_s1 = min(g_base_s1, 0.03)
    if p['rev_spiked'] and oe_0 > 0.0:
        g_base_s1 = min(0.18, max(0.02, min(g_base_s1, csv_rev_g * 0.65)))

    g_base_s2 = max(0.02, min(0.14, g_base_s1 * 0.72))
    g_base_s3 = max(0.02, min(0.09, g_base_s1 * 0.48))
    g_base_term = 0.03 if (roic_3y >= 0.18 and not rev_shrinking) else (0.025 if not rev_shrinking else 0.01)

    rr_base_s1 = _calc_reinvestment_rate(g_base_s1, eff_roiic, is_trough)
    rr_base_s2 = _calc_reinvestment_rate(g_base_s2, eff_roiic, False)
    rr_base_s3 = _calc_reinvestment_rate(g_base_s3, eff_roiic, False)
    rr_base_term = min(0.30, max(0.0, g_base_term / term_roiic))

    bear_start_oe = min(oe_ttm, oe_0) * 0.95 if oe_0 > 0.0 else (min(oe_ttm, oe_norm) * 0.95 if oe_ttm > 0.0 else oe_norm * 0.95)
    g_bear_s1 = max(-0.02, min(0.08, g_base_s1 * 0.45))
    g_bear_s2 = max(0.0, g_bear_s1 * 0.70)
    g_bear_s3 = max(0.0, g_bear_s1 * 0.50)
    g_bear_term = 0.02 if not rev_shrinking else 0.0

    g_bull_s1 = min(0.24, g_base_s1 * 1.25)
    g_bull_s2 = min(0.17, g_base_s2 * 1.25)
    g_bull_s3 = min(0.11, g_base_s3 * 1.20)
    g_bull_term = min(0.035, g_base_term + 0.005)

    ev_bear = project_3stage_scenario(
        bear_start_oe,
        g_bear_s1, _calc_reinvestment_rate(g_bear_s1, eff_roiic, is_trough),
        g_bear_s2, _calc_reinvestment_rate(g_bear_s2, eff_roiic, False),
        g_bear_s3, _calc_reinvestment_rate(g_bear_s3, eff_roiic, False),
        g_bear_term, min(0.25, g_bear_term / term_roiic),
    )
    ev_base = project_3stage_scenario(
        base_start_oe,
        g_base_s1, rr_base_s1,
        g_base_s2, rr_base_s2,
        g_base_s3, rr_base_s3,
        g_base_term, rr_base_term,
    )
    ev_bull = project_3stage_scenario(
        oe_norm,
        g_bull_s1, _calc_reinvestment_rate(g_bull_s1, eff_roiic, is_trough),
        g_bull_s2, _calc_reinvestment_rate(g_bull_s2, eff_roiic, False),
        g_bull_s3, _calc_reinvestment_rate(g_bull_s3, eff_roiic, False),
        g_bull_term, min(0.28, g_bull_term / term_roiic),
    )

    eq_bear = max(0.0, ev_bear + net_cash)
    eq_base = max(0.0, ev_base + net_cash)
    eq_bull = max(0.0, ev_bull + net_cash)
    eq_expected = 0.25 * eq_bear + 0.50 * eq_base + 0.25 * eq_bull

    iv_bear = equity_home_to_usd_per_share(eq_bear, bridge)
    iv_base = equity_home_to_usd_per_share(eq_base, bridge)
    iv_bull = equity_home_to_usd_per_share(eq_bull, bridge)
    iv_expected = equity_home_to_usd_per_share(eq_expected, bridge)
    iv_expected_native = equity_home_to_native_per_ordinary(eq_expected, bridge)

    price_usd = bridge['price_usd']
    mcap_home = bridge['mcap_home']
    mos_pct = 0.0
    if price_usd > 0.0 and iv_expected > 0.0:
        mos_pct = ((iv_expected - price_usd) / iv_expected) * 100.0
    elif mcap_home > 0.0 and eq_expected > 0.0:
        mos_pct = ((eq_expected - mcap_home) / eq_expected) * 100.0

    return {
        'iv_bear': iv_bear,
        'iv_base': iv_base,
        'iv_bull': iv_bull,
        'iv_expected': iv_expected,
        'iv_expected_native': iv_expected_native,
        'eq_expected': eq_expected,
        'mos_pct': mos_pct,
        'reinv_rate_base': rr_base_s1,
        'g_base': g_base_s1,
    }


def compute_reverse_dcf(
    data: Dict[str, Any],
    oe_results: Dict[str, Any],
    reinv_results: Dict[str, Any],
    epv_results: Dict[str, Any],
    bolsa_results: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """
    Reinvestment-Adjusted Reverse DCF Solver (100% Native Currency):
    Inverts Native Enterprise Value (mcap_home - net_cash_home) to solve for
    implied 10-year organic growth rate (g_implied) with explicit Free-Growth Trap
    reinvestment drag. Guarantees exact parity with compute_probabilistic_dcf.
    """
    bridge = resolve_currency_bridge(data)
    mcap_home = bridge['mcap_home']
    oe_norm = float(oe_results.get('oe_norm', 0.0))
    is_trough = bool(oe_results.get('is_margin_trough', False))
    hist_growth = float(oe_results.get('hist_growth', 0.0))
    rev_shrinking = bool(oe_results.get('rev_shrinking', False))
    net_cash = float(epv_results.get('net_cash', 0.0))

    if mcap_home <= 0.0 or oe_norm <= 0.0:
        return {
            'g_implied': 0.0,
            'hist_growth': hist_growth,
            'expectation_gap': 0.0,
            'is_disconnected': False,
        }

    target_ev = mcap_home - net_cash
    if target_ev <= 0.0:
        return {
            'g_implied': -0.25,
            'hist_growth': hist_growth,
            'expectation_gap': -0.25 - hist_growth,
            'is_disconnected': True,
        }

    p = _dcf_shared_parameters(data, oe_results, reinv_results, bolsa_results)
    eff_roiic = p['eff_roiic']
    term_roiic = p['term_roiic']
    roic_3y = p['roic_3y']
    base_start_oe = p['base_start_oe']

    low_g = -0.25
    high_g = 0.45
    implied_g = 0.0

    for _ in range(36):
        mid_g = 0.5 * (low_g + high_g)
        g_s2 = max(-0.05, min(0.14, mid_g * 0.72)) if mid_g > 0.0 else mid_g * 0.50
        g_s3 = max(-0.05, min(0.09, mid_g * 0.48)) if mid_g > 0.0 else mid_g * 0.25
        g_term = (0.03 if (roic_3y >= 0.18 and not rev_shrinking) else (0.025 if not rev_shrinking else 0.01)) if mid_g >= 0.0 else 0.0

        rr_s1 = _calc_reinvestment_rate(mid_g, eff_roiic, is_trough)
        rr_s2 = _calc_reinvestment_rate(g_s2, eff_roiic, False)
        rr_s3 = _calc_reinvestment_rate(g_s3, eff_roiic, False)
        rr_term = min(0.30, max(0.0, g_term / term_roiic))

        ev_est = project_3stage_scenario(
            base_start_oe,
            mid_g, rr_s1,
            g_s2, rr_s2,
            g_s3, rr_s3,
            g_term, rr_term,
        )
        if abs(ev_est - target_ev) / max(1.0, target_ev) < 0.0005:
            implied_g = mid_g
            break
        if ev_est < target_ev:
            low_g = mid_g
        else:
            high_g = mid_g
        implied_g = mid_g

    gap = implied_g - hist_growth
    is_disconnected = implied_g < min(0.02, hist_growth - 0.03)
    return {
        'g_implied': implied_g,
        'hist_growth': hist_growth,
        'expectation_gap': gap,
        'is_disconnected': is_disconnected,
    }


# ============================================================================
# 8. 4-VECTOR BUY-SIDE CASH INTEGRITY PROTOCOL (HARMONIZED 3-TIER BAND)
# ============================================================================

def compute_4vector_cash_integrity(
    data: Dict[str, Any],
    oe_results: Dict[str, Any],
    solv_results: Dict[str, Any],
) -> Dict[str, Any]:
    """
    4-Vector Buy-Side Cash Integrity Protocol (3-Year Rolling Window):
      - Vector 1: 3-Year Cumulative Cash Conversion (OCF / NI)
                  >= 85.0% PASS | 80.0%-85.0% FLAG | < 80.0% BREACH
      - Vector 2: SBC Dilution & Non-GAAP Add-Back Audit
                  <= 10% OCF and <= 5% Rev PASS | <= 20% OCF FLAG | > 20% BREACH
      - Vector 3: Receivables Pull-Forward vs. Revenue Growth
                  <= 1.5x Rev Growth PASS | <= 2.0x FLAG | > 2.0x BREACH
      - Vector 4: Balance Sheet Integrity & Two-Pillar Solvency
    """
    is_d = data.get('is', {})
    bs_d = data.get('bs', {})
    cf_d = data.get('cf', {})

    rev = [float(x) for x in is_d.get('revenue', [])]
    ni = [float(x) for x in is_d.get('netIncome', [])]
    sbc = [max(0.0, float(x)) for x in cf_d.get('stockBasedCompensation', [])]
    ocf_eff = [float(x) for x in oe_results.get('ocf_effective_series', [])]
    if not ocf_eff:
        ocf_eff = [float(x) for x in _get_ocf_series(cf_d)]

    rec = [float(x) for x in bs_d.get('netReceivables', [])]
    if not any(rec):
        rec = [float(x) for x in bs_d.get('accountsReceivables', [])]

    win_n = min(3, len(ocf_eff), len(ni))
    cum_ocf_3y = sum(ocf_eff[:win_n]) if win_n > 0 else 0.0
    cum_ni_3y = sum(ni[:win_n]) if win_n > 0 else 0.0
    if cum_ni_3y > 0.0:
        conversion_3y = (cum_ocf_3y / cum_ni_3y) * 100.0
    elif cum_ocf_3y > 0.0:
        conversion_3y = 100.0
    else:
        conversion_3y = 0.0

    if cum_ocf_3y <= 0.0 or conversion_3y < 80.0:
        v1_status = "BREACH"
    elif conversion_3y < 85.0:
        v1_status = "FLAG"
    else:
        v1_status = "PASS"

    sbc_0 = sbc[0] if sbc else 0.0
    ocf_0 = ocf_eff[0] if ocf_eff else 0.0
    rev_0 = rev[0] if rev else 0.0
    sbc_ocf_pct = (sbc_0 / ocf_0) * 100.0 if ocf_0 > 0.0 else 0.0
    sbc_rev_pct = (sbc_0 / rev_0) * 100.0 if rev_0 > 0.0 else 0.0
    if sbc_ocf_pct <= 10.0 and sbc_rev_pct <= 5.0:
        v2_status = "PASS"
    elif sbc_ocf_pct <= 20.0:
        v2_status = "FLAG"
    else:
        v2_status = "BREACH"

    rev_cagr_3y = float(oe_results.get('rev_cagr_3y', calc_cagr_zero_fallback(rev, 3)))
    rec_0 = rec[0] if rec else 0.0
    rec_past_idx = min(3, len(rec) - 1) if len(rec) > 1 else 0
    rec_past = rec[rec_past_idx] if rec else 0.0
    rec_cagr = calc_cagr_zero_fallback(rec, 3) if (rec_0 > 0.0 and rec_past > 0.0 and len(rec) > 1) else 0.0
    rev_bench = max(0.05, rev_cagr_3y)
    if rec_cagr <= rev_bench * 1.5:
        v3_status = "PASS"
    elif rec_cagr <= rev_bench * 2.0:
        v3_status = "FLAG"
    else:
        v3_status = "BREACH"

    passes_solv = bool(solv_results.get('passes_solvency', False))
    is_net_cash = bool(solv_results.get('is_net_cash', False))
    nd_oe = float(solv_results.get('net_debt_to_oe', 99.9))
    net_debt = float(solv_results.get('net_debt', 0.0))
    solv_desc = str(solv_results.get('desc', ''))

    if is_net_cash:
        net_cash_trend = "NET CASH"
    else:
        net_cash_trend = f"NET DEBT ({max(0.0, net_debt):.1f}M | {solv_desc})"
    if passes_solv and (is_net_cash or nd_oe <= 2.50):
        v4_status = "PASS"
    elif passes_solv:
        v4_status = "FLAG"
    else:
        v4_status = "BREACH"

    vectors = [
        {
            "vector": "1. 3-Year Cumulative Cash Conversion",
            "metric": f"{conversion_3y:.1f}% (3Y Cum OCF / GAAP NI)",
            "finding": v1_status,
            "threshold": ">= 85% PASS / 80-85% FLAG / < 80% BREACH",
        },
        {
            "vector": "2. Non-GAAP Add-Back & SBC Dilution Audit",
            "metric": f"SBC {sbc_ocf_pct:.1f}% OCF / {sbc_rev_pct:.1f}% Rev",
            "finding": v2_status,
            "threshold": "<= 10% OCF / 5% Rev",
        },
        {
            "vector": "3. Aggressive Capitalization & Receivables Pull-Forward",
            "metric": f"Receivables CAGR: {rec_cagr * 100.0:.1f}% vs Rev: {rev_cagr_3y * 100.0:.1f}%",
            "finding": v3_status,
            "threshold": "<= 1.5x Rev Growth",
        },
        {
            "vector": "4. Balance Sheet Integrity & Two-Pillar Solvency",
            "metric": net_cash_trend,
            "finding": v4_status,
            "threshold": "(LTD/Eq or ND/Eq <= 0.50x) & ND/OE <= 3.5x",
        },
    ]

    return {
        'cash_conv_3y': conversion_3y / 100.0,
        'cash_conv_3y_pct': conversion_3y,
        'passes_cash_conv': (v1_status != "BREACH"),
        'sbc_ocf_pct': sbc_ocf_pct,
        'sbc_rev_pct': sbc_rev_pct,
        'rec_cagr_3y': rec_cagr,
        'v1_status': v1_status,
        'v2_status': v2_status,
        'v3_status': v3_status,
        'v4_status': v4_status,
        'forensic_4vectors': vectors,
    }
