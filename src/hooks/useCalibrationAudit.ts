import { useCallback, useState } from "react";

export interface CalibrationAuditSummary {
  as_of: string;
  total_entries: number;
  priced_entries: number;
  decision_cohorts: Record<string, {
    count: number;
    priced_count: number;
    hit_rate_pct: number | null;
    median_return_pct: number | null;
    mean_return_pct: number | null;
    median_annualized_pct: number | null;
  }>;
  divergence_audit: {
    high_divergence_count: number;
    stream1_wins: number;
    stream2_wins: number;
    ties: number;
    stream2_win_rate_pct: number | null;
  };
  lens_attribution: Record<string, {
    count: number;
    priced_count: number;
    hit_rate_pct: number | null;
    median_return_pct: number | null;
    mean_return_pct: number | null;
    median_annualized_pct: number | null;
  }>;
  by_model: Record<string, any>;
  by_archetype: Record<string, any>;
  entries: any[];
}

/**
 * On-demand Calibration Audit hook (zero idle polling per terminal-regression-guard Rule 8).
 */
export function useCalibrationAudit(
  authFetch: (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>
) {
  const [audit, setAudit] = useState<CalibrationAuditSummary | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fetchAudit = useCallback(async (offline: boolean = false) => {
    setLoading(true);
    setError(null);
    try {
      const res = await authFetch(`/api/calibration-log/audit${offline ? "?offline=true" : ""}`);
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || "Failed to load calibration audit.");
      }
      setAudit(data as CalibrationAuditSummary);
      return data as CalibrationAuditSummary;
    } catch (err: any) {
      setError(err?.message || "Failed to load calibration audit.");
      return null;
    } finally {
      setLoading(false);
    }
  }, [authFetch]);

  return { audit, loading, error, fetchAudit };
}
