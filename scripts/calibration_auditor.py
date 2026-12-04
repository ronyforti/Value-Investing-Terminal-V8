#!/usr/bin/env python3
"""
Decision Calibration Auditor (`calibration_auditor.py`)
Closes the empirical feedback loop on `data/decision_calibration_log.csv`.
Scores realized USD market outcomes against logged Stream 1 (Python mechanical)
and Stream 2 (Gemini institutional underwriting) forecasts:
  1. Decision Cohort Performance (INVEST/ACCUMULATE vs. HOLD vs. PASS/LIQUIDATE)
  2. Stream 1 vs. Stream 2 Divergence Winner Audit (when |Stream1 - Stream2| > 25%)
  3. Screener Discovery Lens Attribution (L1, L2, L3, Manual)
  4. Model & Lynch Archetype Breakdown

100% pure Python 3 standard library. Read-only (zero Telegram alerts).
"""

import argparse
import csv
import json
import os
import sys
import urllib.request
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional


def _parse_money(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip().replace("$", "").replace(",", "").replace("+", "")
    if not s or s.lower() == "n/a":
        return None
    try:
        v = float(s)
        return v if v > 0.0 else None
    except Exception:
        return None


def _parse_pct(val: Any) -> Optional[float]:
    if val is None:
        return None
    s = str(val).strip().replace("%", "").replace(",", "").replace("+", "")
    if not s or s.lower() == "n/a":
        return None
    try:
        return float(s)
    except Exception:
        return None


def _median(vals: List[float]) -> Optional[float]:
    if not vals:
        return None
    s = sorted(vals)
    n = len(s)
    mid = n // 2
    return s[mid] if (n % 2 == 1) else 0.5 * (s[mid - 1] + s[mid])


def fetch_fmp_live_prices(tickers: List[str], api_key: str) -> Dict[str, float]:
    """Fetches current USD tape prices from FMP batch quote endpoint using stdlib urllib."""
    clean = sorted({t.strip().upper() for t in tickers if t and t.strip()})
    if not clean or not api_key:
        return {}

    prices: Dict[str, float] = {}
    chunk_size = 50
    for i in range(0, len(clean), chunk_size):
        batch = ",".join(clean[i:i + chunk_size])
        url = f"https://financialmodelingprep.com/stable/batch-quote?symbols={batch}&apikey={api_key}"
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "value-investing-terminal-v8/calibration"})
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                if isinstance(data, list):
                    for item in data:
                        sym = str(item.get("symbol") or "").upper().strip()
                        p = item.get("price")
                        if sym and p is not None:
                            try:
                                pf = float(p)
                                if pf > 0.0:
                                    prices[sym] = pf
                            except Exception:
                                pass
        except Exception:
            continue
    return prices


def read_calibration_csv(csv_path: str) -> List[Dict[str, str]]:
    if not os.path.exists(csv_path):
        return []
    rows: List[Dict[str, str]] = []
    with open(csv_path, "r", encoding="utf-8", errors="replace", newline="") as f:
        reader = csv.DictReader(f)
        for r in reader:
            if not r:
                continue
            ticker = (r.get("ticker") or "").strip().upper()
            if not ticker:
                continue
            rows.append({k: (v or "").strip() for k, v in r.items() if k})
    return rows


def audit_calibration_entries(
    entries: List[Dict[str, str]],
    live_prices: Dict[str, float],
    as_of_date: Optional[str] = None,
) -> Dict[str, Any]:
    ref_dt = (
        datetime.strptime(as_of_date[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        if as_of_date
        else datetime.now(timezone.utc)
    )

    scored_rows: List[Dict[str, Any]] = []
    for e in entries:
        ticker = (e.get("ticker") or "").upper()
        decision = (e.get("decision") or "").upper()
        mode = (e.get("mode") or "full").lower()
        model = e.get("model") or "unknown"
        lynch = e.get("lynch_profile") or "Unspecified"
        lenses_raw = (e.get("screener_lenses") or "").strip()
        lenses = [x.strip() for x in lenses_raw.replace("|", "+").replace(",", "+").split("+") if x.strip()] if lenses_raw else ["MANUAL"]

        tape_p = _parse_money(e.get("tape_price"))
        s2_iv = _parse_money(e.get("intrinsic_value"))
        s1_iv = _parse_money(e.get("stream1_iv"))
        curr_p = live_prices.get(ticker)

        elapsed_days: Optional[int] = None
        if e.get("date"):
            try:
                eval_dt = datetime.strptime(e["date"][:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
                elapsed_days = max(0, (ref_dt - eval_dt).days)
            except Exception:
                elapsed_days = None

        realized_ret_pct: Optional[float] = None
        ann_ret_pct: Optional[float] = None
        if tape_p and curr_p:
            realized_ret_pct = ((curr_p / tape_p) - 1.0) * 100.0
            if elapsed_days and elapsed_days >= 90 and (curr_p / tape_p) > 0.0:
                ann_ret_pct = (((curr_p / tape_p) ** (365.25 / float(elapsed_days))) - 1.0) * 100.0

        div_pct = _parse_pct(e.get("divergence_pct"))
        if div_pct is None and s1_iv and s2_iv:
            div_pct = abs(s2_iv - s1_iv) / s2_iv * 100.0

        # Evaluate directional hit against realized price move
        decision_hit: Optional[bool] = None
        if realized_ret_pct is not None:
            if decision in ("INVEST", "ACCUMULATE", "HOLD"):
                decision_hit = realized_ret_pct >= 0.0
            elif decision in ("PASS", "LIQUIDATE"):
                decision_hit = realized_ret_pct <= 0.0

        # Stream 1 vs Stream 2 divergence winner when spread > 25% and realized price exists
        div_winner: Optional[str] = None
        if div_pct is not None and div_pct > 25.0 and s1_iv and s2_iv and tape_p and curr_p:
            err_s1 = abs(s1_iv - curr_p)
            err_s2 = abs(s2_iv - curr_p)
            if abs(err_s1 - err_s2) < 1e-6:
                div_winner = "TIE"
            else:
                div_winner = "STREAM_1" if err_s1 < err_s2 else "STREAM_2"

        scored_rows.append({
            "date": e.get("date", ""),
            "ticker": ticker,
            "period": e.get("period", ""),
            "mode": mode,
            "model": model,
            "decision": decision,
            "lynch_profile": lynch,
            "screener_lenses": lenses,
            "tape_price_usd": tape_p,
            "current_price_usd": curr_p,
            "stream2_iv_usd": s2_iv,
            "stream1_iv_usd": s1_iv,
            "divergence_pct": round(div_pct, 2) if div_pct is not None else None,
            "elapsed_days": elapsed_days,
            "realized_return_pct": round(realized_ret_pct, 2) if realized_ret_pct is not None else None,
            "annualized_return_pct": round(ann_ret_pct, 2) if ann_ret_pct is not None else None,
            "decision_hit": decision_hit,
            "divergence_winner": div_winner,
        })

    def _summarize_group(rows_subset: List[Dict[str, Any]]) -> Dict[str, Any]:
        rets = [r["realized_return_pct"] for r in rows_subset if r["realized_return_pct"] is not None]
        ann_rets = [r["annualized_return_pct"] for r in rows_subset if r["annualized_return_pct"] is not None]
        hits = [r["decision_hit"] for r in rows_subset if r["decision_hit"] is not None]
        med_ret = _median(rets)
        med_ann = _median(ann_rets)
        return {
            "count": len(rows_subset),
            "priced_count": len(rets),
            "hit_rate_pct": round((sum(1 for h in hits if h) / len(hits)) * 100.0, 1) if hits else None,
            "median_return_pct": round(med_ret, 2) if med_ret is not None else None,
            "mean_return_pct": round(sum(rets) / len(rets), 2) if rets else None,
            "median_annualized_pct": round(med_ann, 2) if med_ann is not None else None,
        }

    # 1. Decision cohorts
    cohort_buckets: Dict[str, List[Dict[str, Any]]] = {
        "BUY (INVEST/ACCUMULATE)": [],
        "HOLD": [],
        "AVOID (PASS/LIQUIDATE)": [],
        "ESCALATE/OTHER": [],
    }
    for r in scored_rows:
        d = r["decision"]
        if d in ("INVEST", "ACCUMULATE"):
            cohort_buckets["BUY (INVEST/ACCUMULATE)"].append(r)
        elif d == "HOLD":
            cohort_buckets["HOLD"].append(r)
        elif d in ("PASS", "LIQUIDATE"):
            cohort_buckets["AVOID (PASS/LIQUIDATE)"].append(r)
        else:
            cohort_buckets["ESCALATE/OTHER"].append(r)
    decision_cohorts = {k: _summarize_group(v) for k, v in cohort_buckets.items() if v}

    # 2. Stream 1 vs Stream 2 High-Divergence Audit (>25% spread)
    div_cases = [r for r in scored_rows if r["divergence_winner"] is not None]
    s1_wins = sum(1 for r in div_cases if r["divergence_winner"] == "STREAM_1")
    s2_wins = sum(1 for r in div_cases if r["divergence_winner"] == "STREAM_2")
    ties = sum(1 for r in div_cases if r["divergence_winner"] == "TIE")
    divergence_audit = {
        "high_divergence_count": len(div_cases),
        "stream1_wins": s1_wins,
        "stream2_wins": s2_wins,
        "ties": ties,
        "stream2_win_rate_pct": round((s2_wins / len(div_cases)) * 100.0, 1) if div_cases else None,
    }

    # 3. Discovery Lens Attribution
    lens_buckets: Dict[str, List[Dict[str, Any]]] = {}
    for r in scored_rows:
        for lens in r["screener_lenses"]:
            lens_buckets.setdefault(lens, []).append(r)
    lens_attribution = {k: _summarize_group(v) for k, v in sorted(lens_buckets.items())}

    # 4. Model & Archetype Breakdown
    model_buckets: Dict[str, List[Dict[str, Any]]] = {}
    arch_buckets: Dict[str, List[Dict[str, Any]]] = {}
    for r in scored_rows:
        model_buckets.setdefault(r["model"], []).append(r)
        arch_buckets.setdefault(r["lynch_profile"], []).append(r)
    by_model = {k: _summarize_group(v) for k, v in sorted(model_buckets.items())}
    by_archetype = {k: _summarize_group(v) for k, v in sorted(arch_buckets.items())}

    return {
        "as_of": ref_dt.strftime("%Y-%m-%d"),
        "total_entries": len(scored_rows),
        "priced_entries": sum(1 for r in scored_rows if r["current_price_usd"] is not None),
        "decision_cohorts": decision_cohorts,
        "divergence_audit": divergence_audit,
        "lens_attribution": lens_attribution,
        "by_model": by_model,
        "by_archetype": by_archetype,
        "entries": scored_rows,
    }


def render_markdown_report(audit: Dict[str, Any]) -> str:
    lines = [
        f"# Decision Calibration Scorecard (As of {audit['as_of']})",
        "",
        f"- **Logged Evaluations:** {audit['total_entries']} ({audit['priced_entries']} priced against live USD tape)",
        "",
        "## 1. Decision Cohort Performance",
        "| Cohort | Count | Priced | Hit Rate | Median USD Return | Mean USD Return |",
        "| :--- | :---: | :---: | :---: | :---: | :---: |",
    ]
    for name, stats in audit["decision_cohorts"].items():
        hr = f"{stats['hit_rate_pct']:.1f}%" if stats["hit_rate_pct"] is not None else "N/A"
        mr = f"{stats['median_return_pct']:+.2f}%" if stats["median_return_pct"] is not None else "N/A"
        ar = f"{stats['mean_return_pct']:+.2f}%" if stats["mean_return_pct"] is not None else "N/A"
        lines.append(f"| **{name}** | {stats['count']} | {stats['priced_count']} | {hr} | {mr} | {ar} |")

    da = audit["divergence_audit"]
    s2_rate = f"{da['stream2_win_rate_pct']:.1f}%" if da["stream2_win_rate_pct"] is not None else "N/A"
    lines.extend([
        "",
        "## 2. Stream 1 vs. Stream 2 High-Divergence Audit (>25% Spread)",
        "| Metric | Audited Value |",
        "| :--- | :--- |",
        f"| **High-Divergence Cases Scored** | {da['high_divergence_count']} |",
        f"| **Stream 1 (Python Mechanical) Wins** | {da['stream1_wins']} |",
        f"| **Stream 2 (Gemini Underwriting) Wins** | {da['stream2_wins']} |",
        f"| **Stream 2 Accuracy Rate** | {s2_rate} |",
        "",
        "## 3. Screener Discovery Lens Attribution",
        "| Lens | Count | Priced | Hit Rate | Median USD Return |",
        "| :--- | :---: | :---: | :---: | :---: |",
    ])
    for lens, stats in audit["lens_attribution"].items():
        hr = f"{stats['hit_rate_pct']:.1f}%" if stats["hit_rate_pct"] is not None else "N/A"
        mr = f"{stats['median_return_pct']:+.2f}%" if stats["median_return_pct"] is not None else "N/A"
        lines.append(f"| **{lens}** | {stats['count']} | {stats['priced_count']} | {hr} | {mr} |")

    return "\n".join(lines) + "\n"


def main() -> int:
    default_csv = os.path.join(os.getcwd(), "data", "decision_calibration_log.csv")
    parser = argparse.ArgumentParser(description="Value Investing Terminal V8 Decision Calibration Auditor")
    parser.add_argument("--csv", default=default_csv, help="Path to decision_calibration_log.csv")
    parser.add_argument("--offline", action="store_true", help="Skip live FMP price lookups")
    parser.add_argument("--prices-json", default=None, help="Optional JSON string or file path of {TICKER: price_usd} overrides")
    parser.add_argument("--as-of", default=None, help="Optional YYYY-MM-DD reference date for deterministic scoring")
    parser.add_argument("--format", choices=["json", "markdown"], default="json", help="Output format")
    args = parser.parse_args()

    entries = read_calibration_csv(args.csv)
    prices: Dict[str, float] = {}

    if args.prices_json:
        if os.path.exists(args.prices_json):
            with open(args.prices_json, "r", encoding="utf-8") as pf:
                raw_p = json.load(pf)
        else:
            raw_p = json.loads(args.prices_json)
        if isinstance(raw_p, dict):
            prices = {str(k).upper(): float(v) for k, v in raw_p.items() if v is not None}
    elif not args.offline and entries:
        fmp_key = os.environ.get("FMP_API_KEY", "").strip()
        if fmp_key:
            prices = fetch_fmp_live_prices([e.get("ticker", "") for e in entries], fmp_key)

    audit = audit_calibration_entries(entries, prices, as_of_date=args.as_of)
    if args.format == "markdown":
        print(render_markdown_report(audit))
    else:
        print(json.dumps(audit, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
