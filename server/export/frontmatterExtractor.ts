import { PythonValuationResult, SessionConfig } from "../../src/types.js";
import {
  extractStructuredMetricsBlock,
  appendCalibrationLogEntry,
  CalibrationLogEntry,
} from "../../src/utils/calibrationLog.js";
import { computeDivergenceMetrics } from "../../src/services/valuationBridge.js";

/**
 * Pure YAML Frontmatter & Calibration Log Extractor (`server/export/frontmatterExtractor.ts`)
 * Extracted from `server.ts` with explicit dependency injection (zero global `state` closure).
 * Prioritizes machine-readable `<!-- TERMINAL_METRICS_JSON: {...} -->` first, with
 * Table-First + Scale-Guard regex fallbacks, and enriches `decision_calibration_log.csv`
 * with Stream 1 mechanical math and Screener discovery lens attribution.
 */

export interface FrontmatterExtractionContext {
  config?: SessionConfig | null;
  competitorRadar?: { targetName?: string; targetTicker?: string } | null;
  pythonValuation?: PythonValuationResult | null;
  isInterimEarningsRelease: boolean;
  persistCalibrationLog?: boolean;
}

export function alignMarkdownTables(md: string): string {
  return md;
}

export function extractFrontmatterWithContext(
  text: string,
  ticker: string,
  period: string,
  configPrice: string | number | undefined,
  model: string,
  ctx: FrontmatterExtractionContext
): { frontmatter: string; calibrationEntry: CalibrationLogEntry | null } {
  const cfg = ctx.config;

  // 1. Price
  let price = configPrice ? String(configPrice) : null;
  if (!price || price === 'N/A') {
    const pm = text.match(/(?:Current Market Valuation Price|Current Stock Price|Current Market Price).*?(?:[\$\€\¥\£]|CA\$|R\$|MX\$|CHF|USD)?\s*([0-9,]+\.?[0-9]*)/i);
    if (pm) price = pm[1];
  }

  const p11Match = text.match(/^##?\s+\[?Part\s+11:/im);
  const p12Match = text.match(/^##?\s+\[?Part\s+12:/im);
  const cockpitMatch = text.match(/^###?\s+\[?(?:(?:Section\s+|Pillar\s+)?1\.?\s+)?Authoritative\s+Decision\s+Verdict/im);
  const m1Match = text.match(/^###?\s+\[?(?:(?:Pillar\s+)?6\.?\s+)?Decision-Support\s+Triage\s+Directive/im);
  const m3Match = text.match(/^###?\s+\[?(?:(?:Part\s+)?(?:5\.?\s+)?)(?:The\s+4\s+)?Isolation\s+Gates/im);
  let verdictText = '';
  if (p11Match && p11Match.index !== undefined) {
    const p11Idx = p11Match.index;
    if (p12Match && p12Match.index !== undefined && p12Match.index > p11Idx) {
      verdictText = text.slice(p11Idx, p12Match.index);
    } else {
      verdictText = text.slice(p11Idx);
    }
  } else if (p12Match && p12Match.index !== undefined) {
    verdictText = text.slice(p12Match.index);
  } else if (cockpitMatch && cockpitMatch.index !== undefined) {
    verdictText = text.slice(cockpitMatch.index);
  } else if (m1Match && m1Match.index !== undefined) {
    verdictText = text.slice(m1Match.index);
  } else if (m3Match && m3Match.index !== undefined) {
    verdictText = text.slice(m3Match.index);
  }

  const dbMatch = verdictText.match(/^##\s+(?:Part\s+13:\s+)?Quantitative Double-Blind/im);
  if (dbMatch && dbMatch.index !== undefined) {
    verdictText = verdictText.slice(0, dbMatch.index);
  }

  // 2. Prioritize machine-readable <!-- TERMINAL_METRICS_JSON: {...} --> footer when present
  const structuredMetrics = extractStructuredMetricsBlock(text);

  const curSymbolPattern = "(?:[\\$\\€\\¥\\£]|CA\\$|R\\$|MX\\$|CHF|USD)?\\s*";
  const curSymbolPatternStrict = "(?:[\\$\\€\\¥\\£]|CA\\$|R\\$|MX\\$|CHF|USD)\\s*";
  let iv: string | null = structuredMetrics?.intrinsic_value ? structuredMetrics.intrinsic_value.replace(/^\$/, '') : null;
  const verdictIvMatch = (!iv && verdictText) ? (
    verdictText.match(new RegExp(`\\|\\s*[\\\`*]{0,3}(?:Refreshed\\s+|Mandate\\s+|Final\\s+|Synthesized\\s+|Sovereign\\s+|Probability-Weighted\\s+|Expected\\s+)*Intrinsic\\s+Value[^\\n|]*[\\\`*]{0,3}\\s*\\|\\s*[:\\s]*[\\\`*]{0,3}${curSymbolPattern}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i')) ||
    verdictText.match(new RegExp(`(?:^|[\\r\\n]|\\*)\\s*[\\\`*]{0,3}(?:Refreshed\\s+|Mandate\\s+|Final\\s+|Synthesized\\s+|Sovereign\\s+|Probability-Weighted\\s+|Expected\\s+)*Intrinsic\\s+Value[\\\`*]{0,3}\\s*(?:[:=]|\\s+is|\\s+of)\\s*[\\\`*]{0,3}${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i')) ||
    verdictText.match(new RegExp(`(?:[\\\`*]{0,3})(?:Refreshed\\s+|Mandate\\s+|Final\\s+|Synthesized\\s+|Sovereign\\s+|Probability-Weighted\\s+|Expected\\s+)*Intrinsic\\s+Value[^\\n$|]{0,25}${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i'))
  ) : null;
  if (!iv && verdictIvMatch) {
    iv = verdictIvMatch[1];
  } else if (!iv) {
    const synthMatch =
      text.match(new RegExp(`\\|\\s*[\\\`*]{0,3}(?:Refreshed\\s+|Final |Synthesized |Sovereign )*(?:Sovereign )?Intrinsic Value[^\\n|]*[\\\`*]{0,3}\\s*\\|\\s*[:\\s]*[\\\`*]{0,3}${curSymbolPattern}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i')) ||
      text.match(new RegExp(`\\*\\s*[\\\`*]{0,3}(?:Refreshed\\s+|Final |Synthesized |Sovereign )*(?:Sovereign )?Intrinsic Value[^\\n]*?[:=][^\\n$]*?${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i')) ||
      text.match(new RegExp(`(?:synthesized sovereign intrinsic value|synthesized intrinsic value|final intrinsic value)[^\\n$]*?${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i'));
    if (synthMatch) {
      iv = synthMatch[1];
    } else {
      const tableMatch = text.match(new RegExp(`\\|\\s*[\\\`*]{0,3}(?:Refreshed\\s+|Final |Synthesized )?Intrinsic Value[^\\n|]*[\\\`*]{0,3}\\s*\\|\\s*[:\\s]*[\\\`*]{0,3}${curSymbolPattern}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i'));
      if (tableMatch) {
        iv = tableMatch[1];
      } else {
        const bulletMatch = text.match(new RegExp(`\\*\\s*[\\\`*]{0,3}(?:Refreshed\\s+|Final |Synthesized )?Intrinsic Value[^\\n]*?[:=]\\s*[\\\`*]{0,3}${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i'));
        if (bulletMatch) {
          iv = bulletMatch[1];
        } else {
          const proseMatch = text.match(new RegExp(`(?:synthesized intrinsic value|final intrinsic value)[^\\n$]*?${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i'));
          if (proseMatch) {
            iv = proseMatch[1];
          } else {
            const fallback =
              text.match(new RegExp(`(?:Synthesized Final Intrinsic Value Per Share|Synthesized Final Intrinsic Value|Synthesized Intrinsic Value)[^$\\d\\n]{0,40}${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i')) ||
              text.match(new RegExp(`(?:Final Synthesized Intrinsic Value:?\\s*${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*))(?!%)`, 'i')) ||
              text.match(new RegExp(`(?:Intrinsic Value Per Share)[^$\\d\\n]{0,30}${curSymbolPatternStrict}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i'));
            if (fallback) iv = fallback[1];
          }
        }
      }
    }
  }

  // 3. Margin of Safety
  let mos: string | null = structuredMetrics?.margin_of_safety || null;
  if (!mos) {
    const verdictMosMatch = verdictText ? (
      verdictText.match(/\|\s*[`*]{0,3}(?:Refreshed\s+|Current\s+|Standard\s+|Calculated\s+)?Margin\s+of\s+Safety[^\n|]*[`*]{0,3}\s*\|\s*[:\s]*[`*]{0,3}([+-]?[0-9,.]+\%)/i) ||
      verdictText.match(/(?:\|\s*)?[`*]{0,3}(?:Refreshed\s+|Current\s+|Standard\s+|Calculated\s+)?Margin\s+of\s+Safety(?:\s*\(Standard\))?[^\n|%]{0,45}?(?:[:|=]\s*|\s*\|\s*)([+-]?[0-9,.]+\%)/i) ||
      verdictText.match(/(?:Refreshed Margin of Safety|Current Margin of Safety|Standard Margin of Safety|Margin of Safety)[^%\n]{1,45}?([+-]?[0-9,.]+\%)/i)
    ) : null;
    const mosTableMatch = verdictMosMatch ||
      text.match(/\|\s*[`*]{0,3}(?:Refreshed\s+|Standard\s+|Calculated\s+)?Margin\s+of\s+Safety[`*]{0,3}\s*\|\s*[:\s]*[`*]{0,3}([+-]?[0-9,.]+\%)/i);
    if (mosTableMatch) {
      mos = mosTableMatch[1];
    } else {
      const mosMatch =
        text.match(/(?:Refreshed Standard Margin of Safety|Current Standard Margin of Safety at Market|Margin of Safety at Market|Standard Margin of Safety)[^%\r\n]*?([+-]?[0-9,.]+\%)/i) ||
        text.match(/Standard Margin of Safety\s*=?[^%\r\n]*?([+-]?[0-9,.]+\%)/i);
      if (mosMatch) {
        mos = mosMatch[1];
        const matchIdx = mosMatch.index || 0;
        const surrounding = text.slice(Math.max(0, matchIdx - 25), matchIdx + 65);
        if ((surrounding.toLowerCase().includes('negative') || surrounding.toLowerCase().includes('deficit')) && !mos.startsWith('-')) {
          mos = `-${mos.replace(/^[+-]/, '')}`;
        }
      }
    }
  }

  // Exact mathematical fallback/validation if price & intrinsic value are present
  if (price && iv) {
    const numP = parseFloat(price.replace(/,/g, ''));
    const numIv = parseFloat(iv.replace(/,/g, ''));
    if (!isNaN(numP) && !isNaN(numIv) && numP > 0 && numIv > 0) {
      const exactMos = ((numIv - numP) / numIv * 100);
      const parsedMosNum = mos ? parseFloat(mos.replace(/[%+]/g, '').trim()) : NaN;
      if (!mos || isNaN(parsedMosNum) || Math.abs(parsedMosNum - exactMos) > 0.5) {
        mos = exactMos.toFixed(2) + "%";
      }
    }
  }

  // 4. Decision / Verdict
  let decision: string | null = structuredMetrics?.decision || null;
  if (decision === 'ACCUMULATE' && !cfg?.portfolio?.holdsPosition) {
    decision = 'INVEST';
  }
  if (!decision) {
    const bodyText = text.replace(/^---[\s\S]*?---\r?\n/, '');
    const decSearchText = verdictText || bodyText;
    const cleanDecSearchText = decSearchText.replace(/\|\s*\*{0,2}Final Portfolio Action Directive\*{0,2}\s*\|\s*\*{0,2}INVEST\s*\/\s*PASS[^\n]*\n/gi, '');
    const decMatch =
      cleanDecSearchText.match(/(?:Final Portfolio Action Directive|Portfolio Action Directive|Action Directive|Audited Portfolio Verdict|Authoritative Portfolio Verdict|Portfolio Verdict|Action on Existing (?:Holding|Shares)|Mandate Decision|Definitive Action|Definitive Verdict|EXISTING POSITION VERDICT|PORTFOLIO ALLOCATION ACTION|Allocation Action|FINAL CAPITAL ALLOCATION DECISION|Definitive Decision|Final Definitive Decision|FINAL DECISION|Investment Decision|Ultimate Verdict|Decision Classification|Final Recommendation Check|FINAL DEFINITIVE VERDICT|RECOMMENDATION|Suggested Action|Decision)[^a-zA-Z\n]{1,50}\b(INVEST|PASS|HOLD|ACCUMULATE|MAINTAIN|TRIM|LIQUIDATE|EXIT|ESCALATE(?:\s+TO\s+FULL\s+MODE)?)\b/i) ||
      bodyText.replace(/\|\s*\*{0,2}Final Portfolio Action Directive\*{0,2}\s*\|\s*\*{0,2}INVEST\s*\/\s*PASS[^\n]*\n/gi, '').match(/(?:Final Portfolio Action Directive|Portfolio Action Directive|Action Directive|Audited Portfolio Verdict|Authoritative Portfolio Verdict|Portfolio Verdict|Action on Existing (?:Holding|Shares)|Mandate Decision|Definitive Action|Definitive Verdict|EXISTING POSITION VERDICT|PORTFOLIO ALLOCATION ACTION|Allocation Action|FINAL CAPITAL ALLOCATION DECISION|Definitive Decision|Final Definitive Decision|FINAL DECISION|Investment Decision|Ultimate Verdict|Decision Classification|Final Recommendation Check|FINAL DEFINITIVE VERDICT|RECOMMENDATION|Definitive Verdict|VERDICT|Suggested Action|Decision)[^a-zA-Z\n]{1,50}\b(INVEST|PASS|HOLD|ACCUMULATE|MAINTAIN|TRIM|LIQUIDATE|EXIT|ESCALATE(?:\s+TO\s+FULL\s+MODE)?)\b/i);
    if (decMatch) {
      decision = decMatch[1].toUpperCase();
      if (decision.includes('ESCALATE')) decision = 'ESCALATE';
      if (decision === 'MAINTAIN') decision = 'HOLD';
      if (decision === 'TRIM') decision = 'HOLD';
      if (decision === 'ACCUMULATE') decision = cfg?.portfolio?.holdsPosition ? 'ACCUMULATE' : 'INVEST';
      if (decision === 'EXIT') decision = 'LIQUIDATE';
    }
  }

  // 5. Lynch Archetype
  let lynch: string | null = structuredMetrics?.lynch_profile || null;
  if (!lynch) {
    const lynchTableMatch = text.match(/\|\s*\*{0,2}(Cyclical Compounder|Pure Commodity Cyclical|Wide-Moat Stalwart|Slow Grower|Stalwart|Fast Grower|Cyclical|Asset Play|Turnaround)\*{0,2}\s*\|\s*\*{0,2}ACTIVE ARCHETYPE\*{0,2}/i);
    const lynchMatch = lynchTableMatch || text.match(/(?:Classification|Archetype Assignment|Lynch Archetype Classification|Lynch Archetype|Lynch Category)[^a-zA-Z\n]{1,30}\b(Cyclical Compounder|Pure Commodity Cyclical|Wide-Moat Stalwart|Slow Grower|Stalwart|Fast Grower|Cyclical|Asset Play|Turnaround)\b(?![,\/])/i);
    if (lynchMatch) lynch = lynchMatch[1].trim();
  }

  // EPV Floor
  let epvFloor: string | null = structuredMetrics?.epv_floor || null;
  if (!epvFloor) {
    const epvMatch = text.match(new RegExp(`\\|\\s*[\\\`*]{0,3}(?:Zero-Growth\\s+)?EPV\\s+Floor[^\\n|]*[\\\`*]{0,3}\\s*\\|\\s*[:\\s]*[\\\`*]{0,3}${curSymbolPattern}([0-9,]+\\.?[0-9]*)(?![0-9.,]*[MB]\\b)(?!%)`, 'i'));
    if (epvMatch) epvFloor = `$${epvMatch[1]}`;
  }

  // 6. Company Name
  let company: string | null = null;
  if (ctx.competitorRadar?.targetName && (!ticker || (ctx.competitorRadar.targetTicker || '').toUpperCase() === ticker.toUpperCase())) {
    company = ctx.competitorRadar.targetName;
  }
  if (!company && ticker) {
    const tickerEscaped = ticker.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
    const directCompMatch = text.match(new RegExp(`([A-Z][A-Za-z0-9 \\t,\\.&]{2,60}?)(?:\\s*\\(${tickerEscaped}\\)|\\s*\\([A-Z]+:\\s*${tickerEscaped}\\))`, 'i'));
    if (directCompMatch) {
      company = directCompMatch[1].replace(/[\r\n]+/g, ' ').replace(/\s+/g, ' ').replace(/[:\|\-]+$/, '').trim();
    }
  }
  if (!company) {
    const compMatch =
      text.match(/(?:source documents provided for|coverage of|target company:\s*|analyzing\s*)([A-Z0-9 \t,\.\&]+?)(?:\s*\(NYSE:|\s*\(NASDAQ:|\s*\([A-Z]{1,5}\s*:\s*[A-Z]{1,5}\)|\s*\([A-Z]{1,5}\))/i) ||
      text.match(/([A-Z][A-Za-z0-9 \t,\.\&]{2,60}?)(?:\s*\([A-Z]{1,5}\s*:\s*[A-Z]{1,5}\)|\s*\(NASDAQ:\s*[A-Z]{1,5}\)|\s*\(NYSE:\s*[A-Z]{1,5}\))/);
    if (compMatch) {
      company = compMatch[1].replace(/[\r\n]+/g, ' ').replace(/\s+/g, ' ').replace(/[:\|\-]+$/, '').trim();
      if (company.length > 70) company = company.slice(0, 70).trim();
    }
  }
  if (!company) {
    const filingTitleMatch =
      text.match(/(?:Primary\s+)?(?:Annual Regulatory Filing|Interim Regulatory Filing):\*{0,2}\s*([A-Za-z0-9 \t,\.\&]{2,60}?)(?: Form 10-K| Form 10-Q| Form 20-F)/i) ||
      text.match(/\*\*Company:\*\*\s*([^\r\n]+)/i);
    if (filingTitleMatch) {
      company = filingTitleMatch[1].replace(/[*#]/g, '').trim();
    }
  }

  // Enriched Calibration Log entry (with Stream 1 mechanical math + Screener Lens attribution)
  let calibrationEntry: CalibrationLogEntry | null = null;
  if (ticker && ticker !== "UNSPECIFIED" && iv && decision) {
    const pv = ctx.pythonValuation;
    const ivNum = parseFloat(iv.replace(/,/g, ""));
    const divInfo = computeDivergenceMetrics(pv, Number.isFinite(ivNum) ? ivNum : null);
    const lensesStr = cfg?.screenerOrigin?.discoveryLenses?.length
      ? cfg.screenerOrigin.discoveryLenses.join("+")
      : "";

    calibrationEntry = {
      date: new Date().toISOString().split('T')[0],
      ticker,
      company: company || "",
      period,
      mode: cfg?.sessionMode || "full",
      model,
      tape_price: price ? `$${price}` : "",
      intrinsic_value: `$${iv}`,
      epv_floor: epvFloor || "",
      margin_of_safety: mos || "",
      decision,
      lynch_profile: lynch || "",
      holds_position: cfg?.portfolio?.holdsPosition ? "true" : "false",
      stream1_iv: pv && pv.dcf_expected > 0 ? `$${pv.dcf_expected.toFixed(2)}` : "",
      stream1_epv: pv && pv.epv_per_share > 0 ? `$${pv.epv_per_share.toFixed(2)}` : "",
      stream1_bolsa_mult: pv && pv.bolsa_multiple > 0 && pv.bolsa_multiple < 900 ? `${pv.bolsa_multiple.toFixed(2)}x` : "",
      stream1_g_bolsa_pct: pv ? `${pv.g_bolsa_capped_pct.toFixed(2)}%` : "",
      divergence_pct: divInfo.spreadPct !== null ? `${divInfo.spreadPct.toFixed(1)}%` : "",
      screener_lenses: lensesStr,
    };

    if (ctx.persistCalibrationLog !== false) {
      try {
        appendCalibrationLogEntry(calibrationEntry);
      } catch (calErr) {
        console.warn("[Calibration Log] Non-fatal error appending entry:", calErr);
      }
    }
  }

  const hasImminentEarnings = typeof cfg?.daysToNextEarnings === 'number' && cfg.daysToNextEarnings >= 0 && cfg.daysToNextEarnings <= 14;

  const frontmatter = [
    '---',
    `ticker: ${ticker}`,
    company ? `company: "${company}"` : null,
    `period: ${period}`,
    price ? `market_price: ${price}` : null,
    iv ? `intrinsic_value: ${iv}` : null,
    mos ? `margin_of_safety: "${mos}"` : null,
    decision ? `decision: ${decision}` : null,
    lynch ? `lynch_profile: "${lynch}"` : null,
    cfg?.portfolio?.holdsPosition && cfg?.portfolio?.entryPrice ? `user_cost_basis: ${cfg.portfolio.entryPrice}` : null,
    cfg?.portfolio?.holdsPosition && cfg?.portfolio?.currentWeight ? `user_portfolio_weight: "${cfg.portfolio.currentWeight.replace(/%+$/, '')}%"` : null,
    cfg?.lastEarningsDate ? `last_earnings_date: "${cfg.lastEarningsDate}"` : null,
    cfg?.nextEarningsDate ? `next_earnings_date: "${cfg.nextEarningsDate}"` : null,
    typeof cfg?.daysToNextEarnings === 'number' ? `days_to_next_earnings: ${cfg.daysToNextEarnings}` : null,
    hasImminentEarnings ? `earnings_horizon_status: "Pre-Earnings Horizon (Reports ${cfg?.nextEarningsDate} in ${cfg?.daysToNextEarnings}d)"` : null,
    cfg?.isAdr ? 'is_adr: true' : null,
    cfg?.country ? `country: "${cfg.country}"` : null,
    `date: ${new Date().toISOString().split('T')[0]}`,
    `ai_model: ${model}`,
    'tags:',
    '  - value-investing',
    '  - valuation-dossier',
    '---',
    ''
  ].filter(Boolean).join('\n');

  if (ctx.isInterimEarningsRelease) {
    const lines = frontmatter.split("\n");
    const closingIdx = lines.lastIndexOf("---");
    if (closingIdx !== -1) {
      lines.splice(closingIdx, 0, 'filing_status: "Interim Earnings Release (Pending SEC Form 10-Q)"', 'refresh_required: true');
      return { frontmatter: lines.join("\n"), calibrationEntry };
    }
  }

  return { frontmatter, calibrationEntry };
}
