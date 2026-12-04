#!/usr/bin/env python3
"""Unit tests for scripts/calibration_auditor.py (offline deterministic scoring)."""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts")))
import calibration_auditor as ca


class TestCalibrationAuditor(unittest.TestCase):

    def test_cohort_divergence_and_lens_scoring(self):
        entries = [
            {
                "date": "2026-06-01",
                "ticker": "ALPHA",
                "company": "Alpha Compounder",
                "period": "Q1-26",
                "mode": "full",
                "model": "gemini-4-carbon",
                "tape_price": "$100.00",
                "intrinsic_value": "$150.00",
                "epv_floor": "$95.00",
                "margin_of_safety": "+33.33%",
                "decision": "INVEST",
                "lynch_profile": "Fast Grower",
                "holds_position": "false",
                "stream1_iv": "$90.00",  # >25% divergence; Stream 2 ($150) closer to realized $140
                "stream1_epv": "$80.00",
                "stream1_bolsa_mult": "0.68x",
                "stream1_g_bolsa_pct": "18.00%",
                "divergence_pct": "40.0%",
                "screener_lenses": "L1+L2",
            },
            {
                "date": "2026-06-01",
                "ticker": "BETA",
                "company": "Beta Trap",
                "period": "Q1-26",
                "mode": "slingshot",
                "model": "gemini-4-neon",
                "tape_price": "$100.00",
                "intrinsic_value": "$80.00",
                "epv_floor": "$60.00",
                "margin_of_safety": "-25.00%",
                "decision": "PASS",
                "lynch_profile": "Slow Grower",
                "holds_position": "false",
                "stream1_iv": "$125.00",  # >25% divergence; Stream 2 ($80) closer to realized $75
                "stream1_epv": "$70.00",
                "stream1_bolsa_mult": "1.20x",
                "stream1_g_bolsa_pct": "4.00%",
                "divergence_pct": "56.3%",
                "screener_lenses": "L3",
            },
            {
                "date": "2026-06-01",
                "ticker": "GAMMA",
                "company": "Gamma Overhyped",
                "period": "Q1-26",
                "mode": "full",
                "model": "gemini-4-carbon",
                "tape_price": "$100.00",
                "intrinsic_value": "$160.00",
                "epv_floor": "$70.00",
                "margin_of_safety": "+37.50%",
                "decision": "INVEST",
                "lynch_profile": "Fast Grower",
                "holds_position": "false",
                "stream1_iv": "$95.00",  # >25% divergence; Stream 1 ($95) closer to realized $90
                "stream1_epv": "$65.00",
                "stream1_bolsa_mult": "1.15x",
                "stream1_g_bolsa_pct": "12.00%",
                "divergence_pct": "40.6%",
                "screener_lenses": "",
            },
        ]
        prices = {"ALPHA": 140.0, "BETA": 75.0, "GAMMA": 90.0}
        audit = ca.audit_calibration_entries(entries, prices, as_of_date="2026-12-01")

        self.assertEqual(audit["total_entries"], 3)
        self.assertEqual(audit["priced_entries"], 3)

        buy_stats = audit["decision_cohorts"]["BUY (INVEST/ACCUMULATE)"]
        self.assertEqual(buy_stats["count"], 2)
        self.assertEqual(buy_stats["hit_rate_pct"], 50.0)
        self.assertAlmostEqual(buy_stats["median_return_pct"], 15.0, places=1)

        avoid_stats = audit["decision_cohorts"]["AVOID (PASS/LIQUIDATE)"]
        self.assertEqual(avoid_stats["hit_rate_pct"], 100.0)

        div = audit["divergence_audit"]
        self.assertEqual(div["high_divergence_count"], 3)
        self.assertEqual(div["stream2_wins"], 2)
        self.assertEqual(div["stream1_wins"], 1)
        self.assertAlmostEqual(div["stream2_win_rate_pct"], 66.7, places=1)

        self.assertIn("L1", audit["lens_attribution"])
        self.assertIn("L2", audit["lens_attribution"])
        self.assertIn("L3", audit["lens_attribution"])
        self.assertIn("MANUAL", audit["lens_attribution"])

        md = ca.render_markdown_report(audit)
        self.assertIn("Decision Calibration Scorecard", md)
        self.assertNotIn("$$", md)
        self.assertNotIn("sloan", md.lower())


if __name__ == "__main__":
    unittest.main()
