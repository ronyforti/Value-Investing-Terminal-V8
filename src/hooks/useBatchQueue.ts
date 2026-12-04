import type { Dispatch, SetStateAction } from "react";
import { BatchQueueState, PortfolioContext } from "../types";

export interface UseBatchQueueParams {
  authFetch: (input: RequestInfo | URL, init?: RequestInit) => Promise<Response>;
  selectedModel: string;
  customModelId: string;
  fmpApiKey: string;
  stockAnalysisCookie: string;
  setBatchState: Dispatch<SetStateAction<BatchQueueState | null>>;
}

/**
 * Cohesive React hook encapsulating all Autonomous Batch Queue API handlers.
 * Extracted verbatim from `src/App.tsx` with zero behavioral or contract change.
 */
export function useBatchQueue({
  authFetch,
  selectedModel,
  customModelId,
  fmpApiKey,
  stockAnalysisCookie,
  setBatchState,
}: UseBatchQueueParams) {
  const handleBatchStart = async () => {
    const effectiveModel = selectedModel === "custom" ? customModelId.trim() : selectedModel;
    if (!effectiveModel) {
      alert("Please select a model from the Model dropdown before starting batch execution.");
      return;
    }
    try {
      const res = await authFetch("/api/batch/start", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ model: effectiveModel })
      });
      const data = await res.json();
      if (!res.ok) {
        alert(data.error || "Failed to start batch.");
      } else {
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch (e: any) {
      alert("Failed to start batch: " + (e.message || e));
    }
  };

  const handleBatchStop = async () => {
    try {
      const res = await authFetch("/api/batch/stop", { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch {}
  };

  const handleBatchRemoveItem = async (id: string, purgeStaging: boolean = false) => {
    try {
      const res = await authFetch("/api/batch/remove", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id, purgeStaging })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch {}
  };

  const handleBatchClear = async (purgeStaging: boolean = false) => {
    try {
      const res = await authFetch("/api/batch/clear", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ purgeStaging })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch {}
  };

  const handleBatchPurgeStaging = async (ticker?: string) => {
    try {
      const res = await authFetch("/api/batch/purge-staging", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
        return data;
      }
    } catch {}
  };

  const handleBatchSetStagingLocation = async (location: 'gdrive' | 'local') => {
    try {
      const res = await authFetch("/api/batch/set-staging-location", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ location })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch {}
  };

  const handleBatchToggleOverride = async (idOrTicker: string, overridden?: boolean) => {
    try {
      const res = await authFetch("/api/batch/override", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: idOrTicker, overridden })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch (e: any) {
      alert("Failed to toggle override: " + (e.message || e));
    }
  };

  const handleBatchDeleteFile = async (fileName: string, ticker?: string) => {
    try {
      const res = await authFetch("/api/batch/delete-file", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fileName, ticker })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch (e: any) {
      alert("Failed deleting file: " + (e.message || e));
    }
  };

  const handleBatchAddItem = async (ticker: string, period?: string, price?: string, autoPullDocs?: boolean, portfolio?: PortfolioContext) => {
    try {
      const res = await authFetch("/api/batch/add", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker, period, price, autoPullDocs, portfolio, fmpApiKey, stockAnalysisCookie })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch (e: any) {
      alert("Failed to add item: " + (e.message || e));
    }
  };

  const handleBatchUpdatePortfolio = async (idOrTicker: string, portfolio: PortfolioContext) => {
    try {
      const res = await authFetch("/api/batch/update-portfolio", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: idOrTicker, portfolio })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch (e: any) {
      console.warn("Failed to update position:", e);
    }
  };

  const handleBatchBulkAdd = async (params: { tickers?: string[]; rawText?: string; filePath?: string; autoPullDocs?: boolean }) => {
    try {
      const res = await authFetch("/api/batch/bulk-add", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ...params, fmpApiKey, stockAnalysisCookie })
      });
      const data = await res.json();
      if (!res.ok) {
        throw new Error(data.error || "Bulk import failed.");
      }
      if (data.batchState) setBatchState(data.batchState);
      return { success: true, addedCount: data.addedCount, skipped: data.skipped, items: data.batchState?.items || [] };
    } catch (e: any) {
      alert("Bulk Add Error: " + (e.message || e));
      return { success: false, error: e.message || String(e) };
    }
  };

  const handleBatchPullDocs = async (ticker: string, period?: string) => {
    try {
      const res = await authFetch("/api/batch/pull-docs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker, period, fmpApiKey, stockAnalysisCookie })
      });
      const data = await res.json();
      if (data.batchState) setBatchState(data.batchState);
      return data;
    } catch (e: any) {
      return { success: false, error: e.message || String(e) };
    }
  };

  const handleBatchPullAllDocs = async () => {
    try {
      const res = await authFetch("/api/batch/pull-all-docs", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fmpApiKey, stockAnalysisCookie })
      });
      const data = await res.json();
      if (data.batchState) setBatchState(data.batchState);
      return data;
    } catch (e: any) {
      return { success: false, error: e.message || String(e) };
    }
  };

  const handleBatchSetRetention = async (retain: boolean) => {
    try {
      const res = await authFetch("/api/batch/set-retention", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ retain })
      });
      if (res.ok) {
        const data = await res.json();
        if (data.batchState) setBatchState(data.batchState);
      }
    } catch {}
  };

  const handleBatchReAudit = async (ticker?: string) => {
    try {
      const res = await authFetch("/api/batch/re-audit", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ ticker })
      });
      const data = await res.json();
      if (data.batchState) setBatchState(data.batchState);
      return data;
    } catch (e: any) {
      return { success: false, error: e.message || String(e) };
    }
  };

  const handleBatchSyncPeriods = async () => {
    try {
      const res = await authFetch("/api/batch/sync-periods", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ fmpApiKey })
      });
      const data = await res.json();
      if (data.batchState) setBatchState(data.batchState);
      return data;
    } catch (e: any) {
      return { success: false, error: e.message || String(e) };
    }
  };

  return {
    handleBatchStart,
    handleBatchStop,
    handleBatchRemoveItem,
    handleBatchClear,
    handleBatchPurgeStaging,
    handleBatchSetStagingLocation,
    handleBatchToggleOverride,
    handleBatchDeleteFile,
    handleBatchAddItem,
    handleBatchUpdatePortfolio,
    handleBatchBulkAdd,
    handleBatchPullDocs,
    handleBatchPullAllDocs,
    handleBatchSetRetention,
    handleBatchReAudit,
    handleBatchSyncPeriods,
  };
}
