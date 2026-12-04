import fs from "fs";
import path from "path";
import { ScreenerOriginMetadata } from "../../src/types.js";

/**
 * Out-of-Band Screener Handoff Manifest Loader (`server/ingest/screenerManifest.ts`)
 * HARDCORE ANTI-ANCHORING FIREWALL (GATE 14):
 *   - Reads `<SYMBOL>_screener_manifest.json` strictly for operational & attribution metadata
 *     (sector, industry, USD market cap, ADR/FX status, discovery lenses, soft flags, earnings horizon).
 *   - NEVER uploaded to Gemini Files API, NEVER pushed into `state.files`, NEVER injected into
 *     `prepareFileContextParts`, and NEVER appended to `config.notes`.
 */

export interface LoadedScreenerManifest {
  symbol: string;
  companyName?: string;
  period?: string;
  sector?: string;
  industry?: string;
  nativeCurrency?: string;
  isAdr?: boolean;
  spotFxPerUsd?: number;
  tapePriceUsd?: number;
  marketCapUsdM?: number;
  nextEarningsDate?: string | null;
  daysToNextEarnings?: number | null;
  screenerOrigin: ScreenerOriginMetadata;
}

export function isScreenerManifestFilename(fileName: string): boolean {
  return /_screener_manifest\.json$/i.test((fileName || "").trim());
}

export function loadScreenerManifestOutOfBand(
  ticker: string,
  candidateDirs: string[]
): LoadedScreenerManifest | null {
  const cleanTicker = (ticker || "").trim().toUpperCase();
  if (!cleanTicker) return null;

  const expectedName = `${cleanTicker}_screener_manifest.json`;
  for (const dir of candidateDirs) {
    if (!dir || !fs.existsSync(dir)) continue;
    const fullPath = path.join(dir, expectedName);
    if (!fs.existsSync(fullPath)) continue;

    try {
      const raw = JSON.parse(fs.readFileSync(fullPath, "utf-8"));
      if (!raw || typeof raw !== "object") continue;

      const discoveryLenses = Array.isArray(raw.discovery_lenses)
        ? raw.discovery_lenses.map((x: any) => String(x).trim()).filter(Boolean)
        : [];
      const softFlags = Array.isArray(raw.soft_flags)
        ? raw.soft_flags.map((x: any) => String(x).trim()).filter(Boolean)
        : [];

      const mcap = typeof raw.market_cap_usd_m === "number" && raw.market_cap_usd_m > 0
        ? raw.market_cap_usd_m
        : undefined;
      const fx = typeof raw.spot_fx_per_usd === "number" && raw.spot_fx_per_usd > 0
        ? raw.spot_fx_per_usd
        : undefined;
      const price = typeof raw.tape_price_usd === "number" && raw.tape_price_usd > 0
        ? raw.tape_price_usd
        : undefined;

      return {
        symbol: cleanTicker,
        companyName: typeof raw.company_name === "string" ? raw.company_name.trim() : undefined,
        period: typeof raw.period === "string" ? raw.period.trim() : undefined,
        sector: typeof raw.sector === "string" && raw.sector !== "Unknown" ? raw.sector.trim() : undefined,
        industry: typeof raw.industry === "string" && raw.industry !== "Unknown" ? raw.industry.trim() : undefined,
        nativeCurrency: typeof raw.native_currency === "string" ? raw.native_currency.trim().toUpperCase() : undefined,
        isAdr: typeof raw.is_adr === "boolean" ? raw.is_adr : undefined,
        spotFxPerUsd: fx,
        tapePriceUsd: price,
        marketCapUsdM: mcap,
        nextEarningsDate: typeof raw.next_earnings_date === "string" ? raw.next_earnings_date : null,
        daysToNextEarnings: typeof raw.days_to_next_earnings === "number" ? raw.days_to_next_earnings : null,
        screenerOrigin: {
          discoveryLenses,
          softFlags,
          archetype: typeof raw.archetype === "string" && raw.archetype.trim() ? raw.archetype.trim() : "Standard",
          stagedAt: typeof raw.staged_at === "string" ? raw.staged_at : new Date().toISOString(),
        },
      };
    } catch {
      continue;
    }
  }
  return null;
}
