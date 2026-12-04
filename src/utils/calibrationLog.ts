import fs from "fs";
import path from "path";

export interface StructuredTerminalMetrics {
  intrinsic_value?: string;
  epv_floor?: string;
  margin_of_safety?: string;
  decision?: string;
  lynch_profile?: string;
}

export interface CalibrationLogEntry {
  date: string;
  ticker: string;
  company: string;
  period: string;
  mode: string;
  model: string;
  tape_price: string;
  intrinsic_value: string;
  epv_floor: string;
  margin_of_safety: string;
  decision: string;
  lynch_profile: string;
  holds_position: string;
  stream1_iv?: string;
  stream1_epv?: string;
  stream1_bolsa_mult?: string;
  stream1_g_bolsa_pct?: string;
  divergence_pct?: string;
  screener_lenses?: string;
}

export const CALIBRATION_LOG_HEADERS: ReadonlyArray<keyof CalibrationLogEntry> = [
  "date",
  "ticker",
  "company",
  "period",
  "mode",
  "model",
  "tape_price",
  "intrinsic_value",
  "epv_floor",
  "margin_of_safety",
  "decision",
  "lynch_profile",
  "holds_position",
  "stream1_iv",
  "stream1_epv",
  "stream1_bolsa_mult",
  "stream1_g_bolsa_pct",
  "divergence_pct",
  "screener_lenses",
];

const BASE_CALIBRATION_COLUMN_COUNT = 13;

const METRICS_COMMENT_REGEX = /<!--\s*TERMINAL_METRICS_JSON:\s*(\{[\s\S]*?\})\s*-->/i;
const VALID_DECISIONS = new Set(["INVEST", "PASS", "ESCALATE", "HOLD", "ACCUMULATE", "LIQUIDATE"]);

function normalizeDollarString(val: unknown): string | undefined {
  if (typeof val === "number" && Number.isFinite(val) && val > 0) {
    return `$${val.toFixed(2)}`;
  }
  if (typeof val === "string") {
    const cleaned = val.trim();
    if (!cleaned || /^n\/a$/i.test(cleaned)) return undefined;
    // Scale guard: reject aggregate M/B balance-sheet figures
    if (/[0-9]\s*[MB]\b/i.test(cleaned)) return undefined;
    const numMatch = cleaned.match(/\$?\s*([0-9][0-9,]*(?:\.[0-9]+)?)/);
    if (numMatch) {
      const parsed = parseFloat(numMatch[1].replace(/,/g, ""));
      if (Number.isFinite(parsed) && parsed > 0) {
        return `$${parsed.toFixed(2)}`;
      }
    }
  }
  return undefined;
}

function normalizeMosString(val: unknown): string | undefined {
  if (typeof val === "number" && Number.isFinite(val)) {
    const sign = val >= 0 ? "+" : "";
    return `${sign}${val.toFixed(2)}%`;
  }
  if (typeof val === "string") {
    const cleaned = val.trim();
    if (!cleaned || /^n\/a$/i.test(cleaned)) return undefined;
    const match = cleaned.match(/([+-]?\s*[0-9]+(?:\.[0-9]+)?)\s*%/);
    if (match) {
      const num = parseFloat(match[1].replace(/\s+/g, ""));
      if (Number.isFinite(num)) {
        const sign = num >= 0 ? "+" : "";
        return `${sign}${num.toFixed(2)}%`;
      }
    }
  }
  return undefined;
}

function normalizeDecision(val: unknown): string | undefined {
  if (typeof val !== "string") return undefined;
  let upper = val.trim().toUpperCase();
  if (upper.startsWith("ESCALATE")) upper = "ESCALATE";
  if (upper === "TRIM" || upper === "MAINTAIN") upper = "HOLD";
  return VALID_DECISIONS.has(upper) ? upper : undefined;
}

/**
 * Safely parses the hidden <!-- TERMINAL_METRICS_JSON: {...} --> comment emitted by
 * Mode 1, Mode 3, or Mode 2 Part 11. Returns null if absent or malformed.
 */
export function extractStructuredMetricsBlock(markdown: string): StructuredTerminalMetrics | null {
  if (!markdown) return null;
  const match = markdown.match(METRICS_COMMENT_REGEX);
  if (!match || !match[1]) return null;

  try {
    const raw = JSON.parse(match[1]);
    if (!raw || typeof raw !== "object") return null;

    const result: StructuredTerminalMetrics = {};
    const iv = normalizeDollarString(raw.intrinsic_value);
    const epv = normalizeDollarString(raw.epv_floor);
    const mos = normalizeMosString(raw.margin_of_safety);
    const decision = normalizeDecision(raw.decision);
    const lynch = typeof raw.lynch_profile === "string" && raw.lynch_profile.trim() && !/^n\/a$/i.test(raw.lynch_profile.trim())
      ? raw.lynch_profile.trim().slice(0, 60)
      : undefined;

    if (iv) result.intrinsic_value = iv;
    if (epv) result.epv_floor = epv;
    if (mos) result.margin_of_safety = mos;
    if (decision) result.decision = decision;
    if (lynch) result.lynch_profile = lynch;

    return Object.keys(result).length > 0 ? result : null;
  } catch {
    return null;
  }
}

function escapeCsvCell(value: string): string {
  const s = (value ?? "").toString().replace(/\r?\n/g, " ").trim();
  if (s.includes(",") || s.includes('"')) {
    return `"${s.replace(/"/g, '""')}"`;
  }
  return s;
}

function parseCsvLine(line: string): string[] {
  const result: string[] = [];
  let current = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (inQuotes) {
      if (ch === '"' && line[i + 1] === '"') {
        current += '"';
        i++;
      } else if (ch === '"') {
        inQuotes = false;
      } else {
        current += ch;
      }
    } else if (ch === '"') {
      inQuotes = true;
    } else if (ch === ",") {
      result.push(current);
      current = "";
    } else {
      current += ch;
    }
  }
  result.push(current);
  return result;
}

export function getDefaultCalibrationLogPath(): string {
  return path.join(process.cwd(), "data", "decision_calibration_log.csv");
}

/**
 * Appends (or updates in-place by ticker + period + mode) a completed valuation record
 * to data/decision_calibration_log.csv for long-term accuracy auditing.
 */
export function appendCalibrationLogEntry(
  entry: CalibrationLogEntry,
  logPath: string = getDefaultCalibrationLogPath()
): void {
  const dir = path.dirname(logPath);
  if (!fs.existsSync(dir)) {
    fs.mkdirSync(dir, { recursive: true });
  }

  const headerLine = CALIBRATION_LOG_HEADERS.join(",");
  let existingRows: CalibrationLogEntry[] = [];

  if (fs.existsSync(logPath)) {
    const raw = fs.readFileSync(logPath, "utf8");
    const lines = raw.split(/\r?\n/).filter(l => l.trim().length > 0);
    const fileHeaders = lines.length > 0 ? parseCsvLine(lines[0]).map(h => h.trim()) : [];
    for (let i = 1; i < lines.length; i++) {
      const cells = parseCsvLine(lines[i]);
      if (cells.length >= BASE_CALIBRATION_COLUMN_COUNT) {
        const obj: any = {};
        CALIBRATION_LOG_HEADERS.forEach((h, idx) => {
          const fileIdx = fileHeaders.indexOf(h);
          obj[h] = (fileIdx >= 0 ? cells[fileIdx] : cells[idx]) ?? "";
        });
        existingRows.push(obj as CalibrationLogEntry);
      }
    }
  }

  const keyOf = (e: CalibrationLogEntry) =>
    `${(e.ticker || "").trim().toUpperCase()}|${(e.period || "").trim().toUpperCase()}|${(e.mode || "").trim().toLowerCase()}`;

  const targetKey = keyOf(entry);
  const existingIdx = existingRows.findIndex(r => keyOf(r) === targetKey);
  if (existingIdx >= 0) {
    existingRows[existingIdx] = entry;
  } else {
    existingRows.push(entry);
  }

  const outLines = [
    headerLine,
    ...existingRows.map(row =>
      CALIBRATION_LOG_HEADERS.map(h => escapeCsvCell(row[h] ?? "")).join(",")
    ),
  ];

  fs.writeFileSync(logPath, outLines.join("\n") + "\n", "utf8");
}

export function readCalibrationLog(logPath: string = getDefaultCalibrationLogPath()): {
  csv: string;
  entries: CalibrationLogEntry[];
} {
  if (!fs.existsSync(logPath)) {
    return { csv: CALIBRATION_LOG_HEADERS.join(",") + "\n", entries: [] };
  }
  const csv = fs.readFileSync(logPath, "utf8");
  const lines = csv.split(/\r?\n/).filter(l => l.trim().length > 0);
  const fileHeaders = lines.length > 0 ? parseCsvLine(lines[0]).map(h => h.trim()) : [];
  const entries: CalibrationLogEntry[] = [];
  for (let i = 1; i < lines.length; i++) {
    const cells = parseCsvLine(lines[i]);
    if (cells.length >= BASE_CALIBRATION_COLUMN_COUNT) {
      const obj: any = {};
      CALIBRATION_LOG_HEADERS.forEach((h, idx) => {
        const fileIdx = fileHeaders.indexOf(h);
        obj[h] = (fileIdx >= 0 ? cells[fileIdx] : cells[idx]) ?? "";
      });
      entries.push(obj as CalibrationLogEntry);
    }
  }
  return { csv, entries };
}
