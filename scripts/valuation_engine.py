#!/usr/bin/env python3
"""
Valuation Engine V8 — Standalone Mechanical Math Adapter for Value Investing Terminal V8
Delegates 100% of financial math to the canonical shared kernel (`valuation_kernel.py`):
  1. Multi-statement 40Q CSV parser with dual CF/BS inventory disambiguation, raw share
     unit scaling, header metadata extraction, and segment table isolation.
  2. Dual-Currency Purity: Native-currency statement operations & multiples bridged cleanly
     to USD per traded share/ADS for all per-share targets (EPV Floor & Probabilistic DCF).
  3. Universal 3-Year Trailing Normalized OE_0 for Bolsa 6.0 10-Year Cash Multiple
     (5Y-10Y full-cycle for Fortress Cyclical Compounders) + 0% / 50% / 75% R&D spectrum.
  4. 3-Stage 10-Year Probabilistic DCF (25/50/25) & Reinvestment-Adjusted Reverse DCF
     at static 10.00% hurdle rate (zero WACC/CAPM/Beta).
  5. Two-Pillar Solvency Architecture + Unified 4 Industry Archetypes + Embedded Fintech
     Warehouse Debt Isolation + Share-Cannibal guard (retainedEarnings > 0).
  6. 4-Vector Buy-Side Cash Integrity Protocol with harmonized 3-Tier Cash Conversion band
     (>= 85% PASS / 80-85% FLAG / < 80% BREACH).
  7. Mode 3 40Q Same-Quarter YoY & Sequential Q/Q Operational Deltas.

Zero external dependencies: 100% pure Python 3 standard library.
"""

import sys
import os
import re
import csv
import json
import argparse
from typing import Dict, Any, List, Optional

# Ensure sibling scripts directory is importable regardless of CWD
_SCRIPTS_DIR = os.path.dirname(os.path.abspath(__file__))
if _SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, _SCRIPTS_DIR)

import valuation_kernel as vk


class ValuationEngineV8:
    STATIC_HURDLE = vk.STATIC_HURDLE  # 10.00% Static Hurdle Rate across all desks

    @classmethod
    def parse_csv(cls, csv_path: str) -> Dict[str, Any]:
        """Parses the 40-quarter Financials-TTM.csv file into structured series & metadata."""
        if not os.path.exists(csv_path):
            raise FileNotFoundError(f"CSV file not found: {csv_path}")

        with open(csv_path, 'r', encoding='utf-8', errors='replace') as f:
            reader = csv.reader(f)
            raw_rows = [r for r in reader if r and any(cell.strip() for cell in r)]

        if not raw_rows:
            raise ValueError(f"CSV file is empty: {csv_path}")

        # Extract optional CSV header metadata (Industry, Market Cap, Price) written by FMP/Screener staging
        header_meta: Dict[str, Any] = {}
        for row in raw_rows[:12]:
            if len(row) >= 2:
                k0 = row[0].strip().lower()
                v0 = row[1].strip()
                if k0 in ("industry:", "industry") and v0 and v0.lower() != "unknown":
                    header_meta['industry'] = v0
                elif k0 in ("sector:", "sector") and v0 and v0.lower() != "unknown":
                    header_meta['sector'] = v0
                elif k0 in ("market cap (m):", "market cap (usd m):", "market cap:") and v0:
                    parsed_mc = cls._parse_number(v0)
                    if parsed_mc > 0.0:
                        header_meta['market_cap_usd'] = parsed_mc
                elif k0 in ("price:", "price (usd):") and v0:
                    parsed_p = cls._parse_number(v0)
                    if parsed_p > 0.0:
                        header_meta['price_usd'] = parsed_p

        # Find header row containing period labels (e.g. Q2 2026, 2025, etc.)
        header_idx = -1
        for idx, row in enumerate(raw_rows[:15]):
            row_str = " ".join(row).lower()
            if any(k in row_str for k in ("ttm", "q1", "q2", "q3", "q4", "fy", "202", "201")):
                if row[0].strip().lower() in ("market cap date:", "filingdate", "accepteddate"):
                    continue
                header_idx = idx
                break

        if header_idx == -1:
            header_idx = 0

        header_row = raw_rows[header_idx]
        periods = [c.strip() for c in header_row[1:] if c.strip()]

        # Map row line items to normalized lower-case keys
        series_map: Dict[str, List[float]] = {}
        in_segment_section = False
        detected_currency = "USD"
        explicit_currency_found = False

        for row in raw_rows[header_idx + 1:]:
            if not row or not row[0].strip():
                continue
            key = row[0].strip()
            key_lower = key.lower()

            if key_lower in ("reportedcurrency", "reported_currency", "currency"):
                for cell in row[1:]:
                    cur_code = cell.strip().upper()
                    if cur_code and len(cur_code) == 3 and cur_code.isalpha():
                        explicit_currency_found = True
                        if cur_code != "USD":
                            detected_currency = cur_code
                            break
                continue

            if ":" in key:
                if "segment" in key_lower or "breakdown" in key_lower or "geographic" in key_lower or "product" in key_lower:
                    in_segment_section = True
                else:
                    in_segment_section = False
                continue
            if in_segment_section:
                continue

            norm_key = cls._normalize_row_key(key)
            if not norm_key:
                continue
            vals: List[float] = []
            for c in row[1:len(periods) + 1]:
                vals.append(cls._parse_number(c))

            # Distinguish Cash Flow inventory outflows from Balance Sheet inventory balances
            if norm_key in ("changeininventory", "inventorychange", "inventorycashflow"):
                series_map["cf_inventory"] = vals
                continue
            if norm_key == "inventory":
                if "cf_inventory" not in series_map and ("operatingcashflow" not in series_map or any(v < 0.0 for v in vals)):
                    series_map["cf_inventory"] = vals
                else:
                    series_map["bs_inventory"] = vals

            # Protect existing non-zero series from being overwritten by empty/zero rows or secondary tables
            if norm_key in series_map and any(v != 0.0 for v in series_map[norm_key]) and (len(vals) == 0 or not any(v != 0.0 for v in vals)):
                continue
            series_map[norm_key] = vals

        # Fallback currency marker scan ONLY when no explicit reportedCurrency row existed;
        # enforce strict word boundaries and skip symbol/ticker rows so 4-letter US symbols never match 3-letter currency substrings.
        if not explicit_currency_found and detected_currency == "USD":
            scan_rows = [
                r for r in raw_rows[:20]
                if r and r[0].strip().lower() not in ("symbol:", "symbol", "ticker:", "ticker")
            ]
            full_text = " ".join(" ".join(r) for r in scan_rows)
            m = re.search(r"\b(MXN|BRL|EUR|GBP|DKK|TWD|JPY|CAD|CHF|HKD|INR|SEK)\b", full_text)
            if m:
                detected_currency = m.group(1)

        return {
            'periods': periods,
            'currency': detected_currency,
            'series': series_map,
            'header_meta': header_meta,
            'raw_rows_count': len(raw_rows),
        }

    @staticmethod
    def _normalize_row_key(raw: str) -> str:
        if ":" in raw:
            return ""
        s = raw.strip().lower()
        s = s.replace("-", "").replace("_", "").replace(" ", "").replace("/", "").replace("&", "and")
        if "segment" in s or "breakdown" in s:
            return ""

        # Specific exclusions / distinct rows
        if s in ("costofrevenue", "costofsales", "costofgoodssold", "cogs"):
            return "costofrevenue"
        if "deferredrevenue" in s or "unearnedrevenue" in s:
            return "deferredrevenue"

        # Direct canonical mappings
        if s in ("revenue", "totalrevenue", "sales", "totalsales", "revenues", "netrevenue", "netsales", "totalrevenues", "totalnetrevenue", "totalnetrevenues"):
            return "revenue"
        if ("operatingincome" in s or s == "ebit" or "operatingprofit" in s) and not any(k in s for k in ("margin", "%", "ratio", "da")):
            return "operatingincome"
        if ("incomebeforetax" in s or s == "ebt" or "pretaxincome" in s) and not any(k in s for k in ("margin", "%")):
            return "incomebeforetax"
        if "incometaxexpense" in s or "taxexpense" in s or "incometaxes" in s:
            return "incometaxexpense"
        if ("netincome" in s or "netearnings" in s) and not any(k in s for k in ("margin", "%", "ratio", "pershare", "deductions", "otheradjustments", "discontinued", "fromcontinuing")):
            return "netincome"
        if "depreciationandamortization" in s or s == "dna":
            return "depreciationandamortization"
        if "operatingcashflow" in s or "cashfromoperations" in s or "netcashprovidedbyoperating" in s:
            return "operatingcashflow"
        if "capitalexpenditure" in s or "capex" in s or "investmentinpropertyplantequipment" in s or "investmentsinpropertyplantandequipment" in s:
            return "capitalexpenditure"
        if "stockbasedcompensation" in s or s == "sbc" or "sharebasedcomp" in s:
            return "stockbasedcompensation"
        if "changeinworkingcapital" in s or "workingcapitalchange" in s:
            return "changeinworkingcapital"
        if "changeininventory" in s or "inventorychange" in s or "inventorycashflow" in s:
            return "changeininventory"
        if s == "inventory" or s == "inventories":
            return "inventory"
        if "interestexpense" in s and "net" not in s:
            return "interestexpense"
        if "researchanddevelopment" in s or "rdexpense" in s:
            return "researchanddevelopment"
        if "cashandshortterminvestments" in s or "cashandcashequivalents" in s:
            return "cashandshortterminvestments"
        if "totaldebt" in s and not any(k in s for k in ("ratio", "%", "issuance")):
            return "totaldebt"
        if "shorttermdebt" in s or "currentportionoflongtermdebt" in s:
            return "shorttermdebt"
        if "longtermdebt" in s and "short" not in s and "issuance" not in s:
            return "longtermdebt"
        if ("totalstockholdersequity" in s or "shareholdersequity" in s or s == "totalequity") and "liabilities" not in s:
            return "totalstockholdersequity"
        if "retainedearnings" in s or "accumulateddeficit" in s:
            return "retainedearnings"
        if s == "totalassets":
            return "totalassets"
        if s == "totalcurrentassets":
            return "totalcurrentassets"
        if s == "totalcurrentliabilities":
            return "totalcurrentliabilities"
        if "goodwillandintangible" in s:
            return "goodwillandintangibleassets"
        if s == "goodwill":
            return "goodwill"
        if "otherreceivables" in s:
            return "otherreceivables"
        if "netreceivables" in s or "accountsreceivable" in s:
            return "netreceivables"
        if "commondividendspaid" in s or "netdividendspaid" in s or "dividendspaid" in s:
            return "commondividendspaid"
        if ("weightedaverageshsoutdil" in s or "dilutedshares" in s) and "basic" not in s:
            return "weightedaverageshsoutdil"
        if "grossprofit" in s and not any(k in s for k in ("margin", "%")):
            return "grossprofit"
        return s

    @staticmethod
    def _parse_number(val: str) -> float:
        if not val:
            return 0.0
        s = val.strip().replace("$", "").replace("€", "").replace("£", "").replace(",", "")
        s = s.replace("(", "-").replace(")", "")
        s = s.replace("%", "").strip()
        try:
            return float(s)
        except Exception:
            return 0.0

    @classmethod
    def _to_kernel_data(
        cls,
        data: Dict[str, Any],
        ticker: str,
        price: float,
        mcap: Optional[float],
        is_adr: bool,
        fx_rate: float,
        sector: str,
        industry: str,
        ads_ratio: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Adapts parsed CSV series into canonical annual-stepped kernel data."""
        series = data['series']
        periods = data['periods']
        currency = data.get('currency', 'USD')
        header_meta = data.get('header_meta', {})

        rev = series.get("revenue", [])
        n_periods = len(rev)
        if n_periods == 0:
            raise ValueError("No financial periods found in CSV.")

        # Detect if columns are already annual-stepped TTM periods vs sequential quarters
        is_annual_stepped = False
        if len(periods) >= 2:
            p0_parts = periods[0].strip().upper().split()
            p1_parts = periods[1].strip().upper().split()
            if len(p0_parts) >= 2 and len(p1_parts) >= 2 and p0_parts[0] == p1_parts[0]:
                is_annual_stepped = True
            elif "FY" in periods[0].upper() and "FY" in periods[1].upper():
                is_annual_stepped = True

        step = 1 if is_annual_stepped or n_periods < 8 else 4
        slice_indices = list(range(0, n_periods, step))

        def sl(key: str, abs_val: bool = False) -> List[float]:
            arr = series.get(key, [])
            if not arr:
                return []
            out = [float(arr[i]) for i in slice_indices if i < len(arr)]
            return [abs(x) for x in out] if abs_val else out

        # Scale raw shares to millions when CSV dollar figures are in millions
        shares_raw = sl("weightedaverageshsoutdil")
        rev_0 = float(rev[0]) if rev else 0.0
        if shares_raw and shares_raw[0] >= 100000.0 and 0.0 < rev_0 < 10000000.0:
            shares_raw = [s / 1000000.0 for s in shares_raw]

        eff_sector = sector or header_meta.get('sector', '')
        eff_industry = industry or header_meta.get('industry', '')
        eff_price = price if price > 0.0 else float(header_meta.get('price_usd', 1.0))
        eff_mcap = mcap if (mcap and mcap > 0.0) else header_meta.get('market_cap_usd')

        return {
            'meta': {
                'symbol': ticker.upper(),
                'currency': currency,
                'sector': eff_sector,
                'industry': eff_industry,
                'price': eff_price,
                'market_cap': float(eff_mcap) if eff_mcap else 0.0,
                'is_adr': bool(is_adr) or (currency != "USD"),
                'fx_rate': fx_rate if (fx_rate and fx_rate > 0.0) else 1.0,
                'ads_ratio': float(ads_ratio) if (ads_ratio and ads_ratio > 0.0) else 0.0,
            },
            'is': {
                'revenue': sl("revenue"),
                'grossProfit': sl("grossprofit"),
                'operatingIncome': sl("operatingincome"),
                'incomeBeforeTax': sl("incomebeforetax"),
                'incomeTaxExpense': sl("incometaxexpense"),
                'netIncome': sl("netincome"),
                'interestExpense': sl("interestexpense"),
                'depreciationAndAmortization': sl("depreciationandamortization"),
                'researchAndDevelopmentExpenses': sl("researchanddevelopment"),
                'weightedAverageShsOutDil': shares_raw,
            },
            'bs': {
                'cashAndShortTermInvestments': sl("cashandshortterminvestments"),
                'totalDebt': sl("totaldebt"),
                'longTermDebt': sl("longtermdebt"),
                'shortTermDebt': sl("shorttermdebt"),
                'totalStockholdersEquity': sl("totalstockholdersequity"),
                'retainedEarnings': sl("retainedearnings"),
                'totalAssets': sl("totalassets"),
                'totalCurrentAssets': sl("totalcurrentassets"),
                'totalCurrentLiabilities': sl("totalcurrentliabilities"),
                'netReceivables': sl("netreceivables"),
                'otherReceivables': sl("otherreceivables"),
                'goodwill': sl("goodwill"),
                'goodwillAndIntangibleAssets': sl("goodwillandintangibleassets"),
                'inventory': sl("bs_inventory") or sl("inventory"),
            },
            'cf': {
                'operatingCashFlow': sl("operatingcashflow"),
                'capitalExpenditure': sl("capitalexpenditure"),
                'depreciationAndAmortization': sl("depreciationandamortization"),
                'stockBasedCompensation': sl("stockbasedcompensation"),
                'changeInWorkingCapital': sl("changeinworkingcapital"),
                'inventory': sl("cf_inventory"),
                'commonDividendsPaid': sl("commondividendspaid"),
            },
            '_is_annual_stepped': is_annual_stepped,
        }

    @classmethod
    def compute(
        cls,
        data: Dict[str, Any],
        ticker: str,
        price: float,
        mcap: Optional[float] = None,
        is_adr: bool = False,
        fx_rate: float = 1.0,
        prior_iv: Optional[float] = None,
        sector: str = "",
        industry: str = "",
        ads_ratio: Optional[float] = None,
    ) -> Dict[str, Any]:
        """Executes full mathematical underwriting via the canonical shared valuation kernel."""
        kdata = cls._to_kernel_data(
            data=data,
            ticker=ticker,
            price=price,
            mcap=mcap,
            is_adr=is_adr,
            fx_rate=fx_rate,
            sector=sector,
            industry=industry,
            ads_ratio=ads_ratio,
        )

        bridge = vk.resolve_currency_bridge(kdata)
        oe_res = vk.compute_owner_earnings(kdata)
        reinv_res = vk.compute_roiic(kdata)
        epv_res = vk.compute_epv_floor(kdata, oe_res)
        bolsa_res = vk.compute_bolsa_6_0(kdata, oe_res, epv_res, reinv_res)
        dcf_res = vk.compute_probabilistic_dcf(kdata, oe_res, reinv_res, epv_res, bolsa_res)
        rev_dcf_res = vk.compute_reverse_dcf(kdata, oe_res, reinv_res, epv_res, bolsa_res)
        solv_res = bolsa_res.get('solvency') or vk.audit_two_pillar_solvency(kdata, bolsa_res['oe_0'])
        v4_res = vk.compute_4vector_cash_integrity(kdata, oe_res, solv_res)

        # Mode 3 40Q Same-Quarter YoY & Sequential Q/Q Operational Deltas
        series = data['series']
        rev_raw = series.get("revenue", [])
        ebit_raw = series.get("operatingincome", [])
        ocf_raw = series.get("operatingcashflow", [])
        is_annual_stepped = kdata['_is_annual_stepped']
        qoq_deltas: Dict[str, float] = {}
        yoy_idx = 1 if is_annual_stepped else 4
        if len(rev_raw) > yoy_idx:
            yoy_rev = ((rev_raw[0] / rev_raw[yoy_idx]) - 1.0) * 100.0 if rev_raw[yoy_idx] > 0 else 0.0
            yoy_ebit = ((ebit_raw[0] / ebit_raw[yoy_idx]) - 1.0) * 100.0 if (len(ebit_raw) > yoy_idx and ebit_raw[yoy_idx] > 0) else 0.0
            yoy_ocf = ((ocf_raw[0] / ocf_raw[yoy_idx]) - 1.0) * 100.0 if (len(ocf_raw) > yoy_idx and ocf_raw[yoy_idx] > 0) else 0.0
            seq_rev = ((rev_raw[0] / rev_raw[1]) - 1.0) * 100.0 if (not is_annual_stepped and len(rev_raw) > 1 and rev_raw[1] > 0) else 0.0
            qoq_deltas = {
                'same_quarter_yoy_rev_pct': round(yoy_rev, 2),
                'same_quarter_yoy_ebit_pct': round(yoy_ebit, 2),
                'same_quarter_yoy_ocf_pct': round(yoy_ocf, 2),
                'sequential_qq_rev_pct': round(seq_rev, 2),
            }

        currency = bridge['currency']
        cur_prefix = "$" if currency == "USD" else f"{currency} "
        oe_0 = bolsa_res['oe_0']
        g_bolsa_capped = bolsa_res['g_bolsa_capped']
        g_bolsa_raw = bolsa_res['g_bolsa_raw']
        g_bolsa_cap = bolsa_res.get('g_bolsa_cap', 0.15)
        pv_10 = bolsa_res['pv_10']
        bolsa_multiple = bolsa_res['bolsa_multiple']
        bolsa_tier = bolsa_res['bolsa_tier']
        epv_per_share = epv_res['epv_per_share']
        dcf_bear = dcf_res['iv_bear']
        dcf_base = dcf_res['iv_base']
        dcf_bull = dcf_res['iv_bull']
        dcf_expected = dcf_res['iv_expected']
        implied_g = rev_dcf_res['g_implied']
        has_rd = bolsa_res['has_rd']
        rd_spectrum = bolsa_res['rd_spectrum']
        okr_scorecard = bolsa_res['okr_scorecard']
        okr_passed_count = bolsa_res['okr_passed_count']
        forensic_4vectors = v4_res['forensic_4vectors']

        # Build GFM formatted Markdown table block for post-execution Double-Blind synthesis
        md_lines = [
            "### Quantitative Double-Blind Cross-Examination (Stream 1 Mechanical vs. Stream 2 Institutional)",
            "",
            "#### 1. Bolsa 6.0 10-Year Cash Multiple & Intrinsic Valuation Summary",
            "| Valuation Metric | Stream 1 (Python Mechanical Math) | Valuation Hurdle / Standard | Desk Interpretation |",
            "| :--- | :---: | :---: | :--- |",
            f"| **Starting Cash Baseline (OE_0)** | **{cur_prefix}{oe_0:.2f}M** | 3-Year Trailing Normalized Mean | Universal Cash Flow Anchor (100% SBC Deducted) |",
            f"| **Tri-Horizon Growth (g_Bolsa)** | **{g_bolsa_capped * 100.0:.2f}%** | 3Y ({bolsa_res['var_3y']*100:.1f}%) / 5Y ({bolsa_res['var_5y']*100:.1f}%) / 7Y ({bolsa_res['var_7y']*100:.1f}%) | Capped at {g_bolsa_cap * 100.0:.1f}% Maximum |",
            f"| **10-Year Present Value (PV_10)** | **{cur_prefix}{pv_10:.2f}M** | 10.00% Static Hurdle (Zero Residual) | Cumulative 10-Yr Cash Flow at 10% Discount Rate |",
            f"| **Bolsa 6.0 10-Yr Cash Multiple** | **{bolsa_multiple:.2f}x** | **<= 0.70x (Prime Buy / 30%+ MoS)** | **{bolsa_tier}** |",
            f"| **Zero-Growth EPV Floor (USD)** | **${epv_per_share:.2f}** | 10.00% Perpetual Hurdle (Zero Growth) | Sustainable No-Growth Cash Floor (USD/Share) |",
            f"| **Probabilistic Expected DCF (USD)** | **${dcf_expected:.2f}** | 25% Bear / 50% Base / 25% Bull (3-Stage) | Sovereign Intrinsic Value Benchmark (USD/Share) |",
            f"| **Market-Implied Expectations** | **{implied_g * 100.0:.2f}% Growth** | Reinvestment-Adjusted Reverse DCF | Market-Priced 10-Year Organic Cash CAGR |",
            "",
        ]

        if has_rd:
            md_lines.extend([
                "#### 2. Tech R&D Capitalization Mechanical Sensitivity Spectrum",
                "| R&D Capitalization Tier | Starting Base (OE_0) | 10-Yr Cash (PV_10) | Bolsa Multiple | Valuation Verdict |",
                "| :--- | :---: | :---: | :---: | :--- |",
            ])
            for tier_k, tier_v in rd_spectrum.items():
                md_lines.append(
                    f"| **{tier_k}** | {cur_prefix}{tier_v['oe_0']:.2f}M | {cur_prefix}{tier_v['pv_10']:.2f}M | **{tier_v['bolsa_multiple']:.2f}x** | {tier_v['tier']} |"
                )
            md_lines.append("")

        md_lines.extend([
            f"#### 3. Bolsa 6.0 Quantitative OKR Scorecard ({okr_passed_count}/13 Passed)",
            "| OKR Key | Metric Description | Audited Value | Target Hurdle | Result |",
            "| :--- | :--- | :---: | :---: | :---: |",
        ])
        for okr in okr_scorecard:
            badge = "PASS" if okr["passed"] else "FAIL"
            md_lines.append(f"| **{okr['id']}** | {okr['name']} | {okr['value']} | {okr['target']} | **{badge}** |")
        md_lines.append("")

        md_lines.extend([
            "#### 4. 4-Vector Buy-Side Cash Integrity Audit",
            "| Forensic Cash Vector | Audited 3-Year Metric | Desk Standard | Audit Finding |",
            "| :--- | :---: | :---: | :---: |",
        ])
        for v in forensic_4vectors:
            md_lines.append(f"| **{v['vector']}** | {v['metric']} | {v['threshold']} | **{v['finding']}** |")
        md_lines.append("")

        return {
            'ticker': ticker.upper(),
            'currency': currency,
            'archetype': oe_res['archetype'],
            'price': bridge['price_usd'],
            'mcap_usd': round(bridge['mcap_usd'], 2),
            'mcap_home': round(bridge['mcap_home'], 2),
            'fx_rate': round(bridge['fx_rate'], 4),
            'diluted_shares': round(bridge['traded_shares'], 4),
            'ordinary_shares': round(bridge['ordinary_shares'], 4),
            'ads_ratio_implied': round(bridge['ads_ratio_implied'], 4),
            'oe_0': round(oe_0, 2),
            'oe_norm': round(oe_res['oe_norm'], 2),
            'g_bolsa_raw_pct': round(g_bolsa_raw * 100.0, 2),
            'g_bolsa_capped_pct': round(g_bolsa_capped * 100.0, 2),
            'pv_10': round(pv_10, 2),
            'bolsa_multiple': round(bolsa_multiple, 2),
            'bolsa_reinv_adj_multiple': round(bolsa_res['bolsa_reinv_adj_multiple'], 2),
            'bolsa_tier': bolsa_tier,
            'has_rd': has_rd,
            'rd_spectrum': rd_spectrum,
            'epv_per_share': round(epv_per_share, 2),
            'epv_per_share_native': round(epv_res['epv_per_share_native'], 2),
            'net_cash': round(epv_res['net_cash'], 2),
            'dcf_bear': round(dcf_bear, 2),
            'dcf_base': round(dcf_base, 2),
            'dcf_bull': round(dcf_bull, 2),
            'dcf_expected': round(dcf_expected, 2),
            'dcf_expected_native': round(dcf_res['iv_expected_native'], 2),
            'implied_reverse_g_pct': round(implied_g * 100.0, 2),
            'interest_coverage': round(float(solv_res.get('interest_coverage', 0.0)), 2),
            'okr_scorecard': okr_scorecard,
            'okr_passed_count': okr_passed_count,
            'forensic_4vectors': forensic_4vectors,
            'qoq_deltas': qoq_deltas,
            'markdown_block': "\n".join(md_lines),
        }


def main():
    parser = argparse.ArgumentParser(description="Value Investing Terminal V8 Mechanical Valuation Engine")
    parser.add_argument("--csv", required=True, help="Path to 40-quarter Financials-TTM.csv file")
    parser.add_argument("--ticker", required=True, help="Target company ticker symbol")
    parser.add_argument("--price", required=True, type=float, help="Current market price per share (USD)")
    parser.add_argument("--mcap", type=float, default=None, help="Market capitalization in USD ($M)")
    parser.add_argument("--is-adr", action="store_true", help="Set if target is an ADR or foreign stock")
    parser.add_argument("--fx-rate", type=float, default=1.0, help="FX rate per 1 USD")
    parser.add_argument("--ads-ratio", type=float, default=None, help="Ordinary shares per 1 ADS")
    parser.add_argument("--sector", type=str, default="", help="Company sector")
    parser.add_argument("--industry", type=str, default="", help="Company industry")
    parser.add_argument("--prior-iv", type=float, default=None, help="Prior dossier intrinsic value for Mode 3 delta")
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="Output format")

    args = parser.parse_args()

    try:
        parsed_data = ValuationEngineV8.parse_csv(args.csv)
        result = ValuationEngineV8.compute(
            data=parsed_data,
            ticker=args.ticker.upper(),
            price=args.price,
            mcap=args.mcap,
            is_adr=args.is_adr,
            fx_rate=args.fx_rate,
            prior_iv=args.prior_iv,
            sector=args.sector,
            industry=args.industry,
            ads_ratio=args.ads_ratio,
        )

        if args.format == "markdown":
            print(result['markdown_block'])
        else:
            print(json.dumps(result, indent=2))

    except Exception as e:
        sys.stderr.write(f"Error in ValuationEngineV8: {str(e)}\n")
        sys.exit(1)


if __name__ == "__main__":
    main()
