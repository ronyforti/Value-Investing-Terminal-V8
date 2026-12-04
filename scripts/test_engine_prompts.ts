import fs from "fs";
import path from "path";
import { MASTER_PROMPTS, CROSSCHECK_PROMPT, STEP_CHAPTER_TITLES } from "../src/prompts.js";

console.log("=== Testing Value Investing Terminal Engine Prompts ===");

// 1. Verify MASTER_PROMPTS count
console.log(`Total Master Prompts: ${MASTER_PROMPTS.length}`);
if (MASTER_PROMPTS.length !== 11) {
  console.error(`FAIL: Expected 11 master prompts, got ${MASTER_PROMPTS.length}`);
  process.exit(1);
} else {
  console.log("PASS: 11 Master Prompts verified (Steps 1-11).");
}

// 2. Verify Crosscheck Prompt
if (!CROSSCHECK_PROMPT || CROSSCHECK_PROMPT.id !== 12) {
  console.error(`FAIL: Crosscheck prompt missing or invalid id (expected 12, got ${CROSSCHECK_PROMPT?.id}).`);
  process.exit(1);
} else {
  console.log("PASS: Crosscheck Prompt verified (Step 12).");
}

// 3. Verify Step Chapter Titles Mapping
const expectedChapters = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12];
for (const ch of expectedChapters) {
  if (!STEP_CHAPTER_TITLES[ch]) {
    console.error(`FAIL: Missing STEP_CHAPTER_TITLES for chapter ${ch}`);
    process.exit(1);
  }
}
console.log("PASS: All 12 Step Chapter Titles properly mapped.");

// 4. Verify Upgrade 1: Forensics & Debt Equivalents in Step 1
const step1 = MASTER_PROMPTS.find(p => p.id === 1);
if (!step1) throw new Error("Step 1 not found");
const hasSchilit = (step1.text.includes("Forensic Accounting & Shenanigans Audit") || step1.text.includes("Howard Schilit Protocol") || step1.text.includes("Forensic Accounting & Earnings Quality Audit")) && 
                   (step1.text.includes("Buy-Side Cash Integrity Protocol") && step1.text.includes("3-Year Cumulative Cash Conversion Reality") && !step1.text.includes("DSO = (Ending Accounts Receivable")) &&
                   (step1.text.includes("CRITICAL INDUSTRY-SPECIFIC BYPASS ROUTING FOR SCHILIT FORENSICS") || step1.text.includes("CRITICAL INDUSTRY-SPECIFIC BYPASS ROUTING FOR FORENSIC ACCOUNTING AUDIT") || step1.text.includes("CRITICAL INDUSTRY-SPECIFIC BYPASS ROUTING"));
const hasDebtEquivalents = step1.text.includes("Operating Lease Obligations") &&
                           step1.text.includes("Net Unfunded Pension");
const hasBuffett1Dollar = (step1.text.includes("Capital Allocation $1 Retained Earnings Test") || step1.text.includes("Buffett's $1 Retained Earnings Test")) &&
                          step1.text.includes("Market Value Creation Ratio");
const hasThorndikeBuyback = (step1.text.includes("Share Repurchase Capital Allocation Audit") || step1.text.includes("Thorndike Share Repurchase Value Audit")) &&
                            step1.text.includes("Share Count Contraction vs. SBC Neutralization");
const hasDualSegmentTables = step1.text.includes("Table 1A: Trailing Twelve Month (TTM) Operating Business Segments") &&
                             step1.text.includes("Table 1B: Trailing Twelve Month (TTM) Geographic Territory Breakdown");

console.log(`Step 1 - Schilit Forensics: ${hasSchilit ? "PASS" : "FAIL"}`);
console.log(`Step 1 - Footnote Debt Equivalents: ${hasDebtEquivalents ? "PASS" : "FAIL"}`);
console.log(`Step 1 - Buffett $1 Retained Earnings: ${hasBuffett1Dollar ? "PASS" : "FAIL"}`);
console.log(`Step 1 - Thorndike Buyback Discipline: ${hasThorndikeBuyback ? "PASS" : "FAIL"}`);
console.log(`Step 1 - Dual Non-Overlapping Segment Tables (Option B): ${hasDualSegmentTables ? "PASS" : "FAIL"}`);

if (!hasSchilit || !hasDebtEquivalents || !hasBuffett1Dollar || !hasThorndikeBuyback || !hasDualSegmentTables) {
  console.error("FAIL: Step 1 missing expected institutional upgrades");
  process.exit(1);
}

// 5. Verify Upgrade 2: Gurley Moat Scorecard & Sector Exemption in Step 2 (and Section 5A macro table eliminated)
const step2 = MASTER_PROMPTS.find(p => p.id === 2);
if (!step2) throw new Error("Step 2 not found");
const hasGurley = (step2.text.includes("Platform Network Effects & Moat Scorecard") || step2.text.includes("Gurley 10X Platform Moat Scorecard")) &&
                  (step2.text.includes("SECTOR EXEMPTION") || step2.text.includes("SECTOR & DISTRIBUTION CHANNEL EXEMPTION"));
const eliminatedMarks5A = !step2.text.includes("Howard Marks \"Market Temperature\" Framework") &&
                          !step2.text.includes("5A. Market & Sentiment Analysis");
console.log(`Step 2 - Gurley Platform Moat & Sector Exemption: ${hasGurley ? "PASS" : "FAIL"}`);
console.log(`Step 2 - Howard Marks 5A Macro Table Eliminated: ${eliminatedMarks5A ? "PASS" : "FAIL"}`);
if (!hasGurley || !eliminatedMarks5A) {
  console.error("FAIL: Step 2 verification failed");
  process.exit(1);
}

// 6. Verify Step 3: Authoritative Owner Earnings Engine & 100% SBC Deduction + Section 1.5 Rolling Avg & Growth
const step3 = MASTER_PROMPTS.find(p => p.id === 3);
if (!step3) throw new Error("Step 3 not found");
const hasOwnerEarningsSBC = step3.text.includes("CRITICAL SBC ADJUSTMENT") &&
                            step3.text.includes("Maintenance vs. Growth CapEx Estimation") &&
                            step3.text.includes("Historical Cash Flow & Owner Earnings Trend Table") &&
                            step3.text.includes("3-Year Rolling Average Normalized Owner Earnings");
console.log(`Step 3 - Authoritative Owner Earnings & Rolling Avg/CAGR Anchor: ${hasOwnerEarningsSBC ? "PASS" : "FAIL"}`);
if (!hasOwnerEarningsSBC) {
  console.error("FAIL: Step 3 missing authoritative owner earnings mechanics or Section 1.5 rolling avg");
  process.exit(1);
}

// 7. Verify Upgrade 3: Reverse DCF & Cash-Flow Sovereign Model in Step 7 & Step 8
const step7 = MASTER_PROMPTS.find(p => p.id === 7);
if (!step7) throw new Error("Step 7 not found");
const hasReverseDcf = (step7.text.includes("Market-Implied Expectations Model") || step7.text.includes("Reverse DCF")) &&
                      step7.text.includes("Implied Organic Sales Growth") &&
                      step7.text.includes("INDUSTRY-SPECIFIC ROUTING FOR REVERSE VALUATION");
console.log(`Step 7 - Reverse DCF Expectations Protocol: ${hasReverseDcf ? "PASS" : "FAIL"}`);
if (!hasReverseDcf) {
  console.error("FAIL: Step 7 missing Reverse DCF expectations protocol");
  process.exit(1);
}

const step8 = MASTER_PROMPTS.find(p => p.id === 8);
if (!step8) throw new Error("Step 8 not found");
const hasReverseDcfSynthesis = step8.text.includes("Market-Implied Expectations") || step8.text.includes("Expected DCF");
console.log(`Step 8 - Valuation Synthesis Integration: ${hasReverseDcfSynthesis ? "PASS" : "FAIL"}`);
if (!hasReverseDcfSynthesis) {
  console.error("FAIL: Step 8 missing valuation synthesis integration");
  process.exit(1);
}

// 8. Verify Weaponized Red Team in Step 10
const step10 = MASTER_PROMPTS.find(p => p.id === 10);
if (!step10) throw new Error("Step 10 not found");
const hasRedTeamWeapon = (step10.text.includes("Forensic Accounting Red Flags") || step10.text.includes("Schilit's Shenanigans")) &&
                         (step10.text.includes("Dilutive Share Repurchases") || step10.text.includes("Thorndike Buyback Destruction")) &&
                         (step10.text.includes("Charlie Munger Operational Pre-Mortem & Killing the Moat") || step10.text.includes("Operational Pre-Mortem & Killing the Moat") || step10.text.includes("Operational Pre-Mortem & Moat Vulnerability Analysis")) &&
                         step10.text.includes("HARD STOP DIRECTIVE");
console.log(`Step 10 - Red Team Forensic Weaponization & Pre-Mortem: ${hasRedTeamWeapon ? "PASS" : "FAIL"}`);
if (!hasRedTeamWeapon) {
  console.error("FAIL: Step 10 missing Red Team forensic weaponization or Munger Pre-Mortem");
  process.exit(1);
}

// 8.5. Verify Step 9: Cyclical Compounder Disambiguation Test
const step9 = MASTER_PROMPTS.find(p => p.id === 9);
if (!step9) throw new Error("Step 9 not found");
const hasCyclicalDisambiguation = step9.text.includes("4-POINT CYCLICAL COMPOUNDER DISAMBIGUATION TEST") &&
                                  step9.text.includes("Trough-to-Trough Escalation") &&
                                  step9.text.includes("Physical Unit Volume Decoupling");
console.log(`Step 9 - Cyclical Compounder Disambiguation: ${hasCyclicalDisambiguation ? "PASS" : "FAIL"}`);
if (!hasCyclicalDisambiguation) {
  console.error("FAIL: Step 9 missing 4-Point Cyclical Compounder Disambiguation Test");
  process.exit(1);
}

// 9. Verify Definitive Resolution, Archetype Eligibility Gate & 4-Gate Isolation Matrix in Step 11
const step11 = MASTER_PROMPTS.find(p => p.id === 11);
if (!step11) throw new Error("Step 11 not found");
const hasResolutionDashboard = step11.text.includes("The Definitive Verdict") &&
                               step11.text.includes("The 5-Metric Quarterly Monitoring Dashboard") &&
                               step11.text.includes("Archetype Eligibility Gate") &&
                               step11.text.includes("Mandatory 4-Gate Isolation Diagnostic") &&
                               step11.text.includes("Gate 1 (Peer-Relative Captivity & Share") &&
                               step11.text.includes("Gate 2 (Gross Margin Pricing Power vs. Fixed-Cost Deleverage") &&
                               step11.text.includes("Gate 3 (Capital Allocation & Forensic Integrity") &&
                               step11.text.includes("Gate 4 (Zero-Base Thesis & Fade Recalibration") &&
                               step11.text.includes("STRICT PROHIBITION OF SUNK-COST BIAS") &&
                               step11.text.includes("FORTRESS BALANCE SHEET & TROUGH PROTECTION");
console.log(`Step 11 - Definitive Verdict, Archetype Gate & 4-Gate Isolation Matrix: ${hasResolutionDashboard ? "PASS" : "FAIL"}`);
if (!hasResolutionDashboard) {
  console.error("FAIL: Step 11 missing definitive verdict, Archetype Eligibility Gate, or 4-Gate Isolation Matrix");
  process.exit(1);
}

// 10. Verify Crosscheck in Step 12 & Master Prompts Text File Sync
const rawPromptsTxt = fs.readFileSync(path.join(process.cwd(), "Investment Analysis and Valuation Framework Master Prompts.txt"), "utf8");
const hasStep12Check = (CROSSCHECK_PROMPT.text.includes("Forensic Accounting & Earnings Quality") || CROSSCHECK_PROMPT.text.includes("Buy-Side Cash Integrity Protocol")) &&
                       (CROSSCHECK_PROMPT.text.includes("Market-Implied Reverse DCF expectations") || CROSSCHECK_PROMPT.text.includes("Mauboussin Reverse DCF implied expectations"));
const hasStep12Tripwires = CROSSCHECK_PROMPT.text.includes("Gate 0: Structural Pipeline Completeness & Chapter Roll Call Audit") &&
                          CROSSCHECK_PROMPT.text.includes("Gate 1: Entity & Ticker Integrity Audit") &&
                          CROSSCHECK_PROMPT.text.includes("Gate 2: Portfolio Mandate & Definitive Verdict Alignment Audit") &&
                          CROSSCHECK_PROMPT.text.includes("Archetype Eligibility Gate") &&
                          CROSSCHECK_PROMPT.text.includes("4-Gate Isolation Diagnostic") &&
                          CROSSCHECK_PROMPT.text.includes("Gate 3: Cash-Flow Valuation Consistency Crosscheck") &&
                          CROSSCHECK_PROMPT.text.includes("Gate 4: Mandatory Arithmetic Proof & Formula Recalculation Scratchpad") &&
                          rawPromptsTxt.includes("4-POINT CYCLICAL COMPOUNDER DISAMBIGUATION TEST") &&
                          rawPromptsTxt.includes("Mandatory 4-Gate Isolation Diagnostic");

console.log(`Step 12 - Crosscheck Recalculation: ${hasStep12Check ? "PASS" : "FAIL"}`);
console.log(`Step 12 - Mandatory Pre-Flight Tripwires (Gates 0-4) & Txt Sync: ${hasStep12Tripwires ? "PASS" : "FAIL"}`);
if (!hasStep12Check || !hasStep12Tripwires) {
  console.error("FAIL: Step 12 missing independent verification updates, mandatory pre-flight tripwires, or Master Prompts.txt sync");
  process.exit(1);
}

// 11. Verify Bimodal Voice Architecture (Strategic & Moat vs Forensic & Defense 80% ASD-STE100)
const step4 = MASTER_PROMPTS.find(p => p.id === 4);
const step5 = MASTER_PROMPTS.find(p => p.id === 5);

const step1Voice = step1.text.includes("VOICE & REASONING ARCHITECTURE") && step1.text.includes("Strategic & Moat Voice") && step1.text.includes("80% ASD-STE100");
const step2Voice = step2.text.includes("STRATEGIC & MOAT VOICE");
const step3Voice = step3.text.includes("FORENSIC & DEFENSE VOICE (80% ASD-STE100)") && step3.text.includes("Active voice only") && step3.text.includes("Zero corporate euphemisms");
const step4Voice = step4 ? step4.text.includes("STRATEGIC & MOAT VOICE") : false;
const step5Voice = step5 ? step5.text.includes("FORENSIC & DEFENSE VOICE (80% ASD-STE100)") : false;
const step7Voice = step7 ? step7.text.includes("STRATEGIC & MOAT VOICE") : false;
const step8Voice = step8 ? step8.text.includes("STRATEGIC & MOAT VOICE") : false;
const step10Voice = step10 ? step10.text.includes("FORENSIC & DEFENSE VOICE (80% ASD-STE100)") && step10.text.includes("Zero corporate euphemisms") : false;
const step11Voice = step11 ? step11.text.includes("STRATEGIC & MOAT VOICE") : false;
const step12Voice = CROSSCHECK_PROMPT.text.includes("FORENSIC & DEFENSE VOICE (80% ASD-STE100)") && CROSSCHECK_PROMPT.text.includes("Active voice only");

console.log(`Voice Architecture - Step 1 Bimodal Architecture: ${step1Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 2 Strategic & Moat: ${step2Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 3 Forensic & Defense (80% ASD-STE100): ${step3Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 4 Strategic & Moat: ${step4Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 5 Forensic & Defense (80% ASD-STE100): ${step5Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 7 Strategic & Moat: ${step7Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 8 Strategic & Moat: ${step8Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 10 Forensic & Defense (80% ASD-STE100): ${step10Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 11 Strategic & Moat: ${step11Voice ? "PASS" : "FAIL"}`);
console.log(`Voice Architecture - Step 12 Forensic & Defense (80% ASD-STE100): ${step12Voice ? "PASS" : "FAIL"}`);

if (!step1Voice || !step2Voice || !step3Voice || !step4Voice || !step5Voice || !step7Voice || !step8Voice || !step10Voice || !step11Voice || !step12Voice) {
  console.error("FAIL: Bimodal Voice Architecture verification failed");
  process.exit(1);
}

// 12. Verify Dossier Format Guard (The 5 Inviolable Formatting Laws & Desk Nomenclature)
import { cleanMarkdownForRendering } from "../src/utils/dossierFormatGuard.js";

const testCorruptedMd = `
## Part 2: Operational Engine
| ENTERPRISE DUAL-CORE ENGINE |
| Architectural Dimension | Commerce Core | Fintech Core |
| Scale & Volume | GMV | TPV |

#### 1.1 Core Business & Economic Engine
The core economic engine consists of two interlocking, self-funding flywheels:
* **Stage 1**: Premature Loop
* **Widened Regional Scale Moat & Customer Lock-In**

##### 1. The Value Delivery Mechanism
* Empirical Commerce Pillar

* **SNOW (Direct Peer)**: Gross Margin: 74.2% | Operating Margin: -10.5% | ROIC: 15.0% | EV / True FCF: 45.0x | EV / Owner Earnings: 50.0x | Net Cash / Mkt Cap: +10.2%
* **DDOG (Adjacent Peer)**: Gross Margin: 81.0% | Operating Margin: 12.3% | ROIC: 22.0% | EV / True FCF: 38.0x | EV / Owner Earnings: 42.0x | Net Cash / Mkt Cap: +8.5%

## Part 4: Moat
\`\`\`
* Rogue bullet item 1
* Rogue bullet item 2
\`\`\`

\`\`\`mermaid
flowchart TD
  S1["Stage 1"] --> S2["Stage 2"]
\`\`\`

\`\`\`\`\`\`
| Col 1 | Col 2 |
| :--- | :---: |
| Val A | Val B |
\`\`\`

$$
\\frac{\\mathbf{ROIC}}{\\text{WACC}} > 1.0
$$

## Part 6: Earnings Power Value
Under the Graham-Buffett-Greenwald Framework, Greenwald EPV indicates strong moat durability.
The Sloan Accrual Ratio is +2.1% and the Beneish M-Score is -2.85.

## Part 7: Valuation Engine
│ Conservative Case : $95.50 │
│ Base Case : $130.30 │
│ Optimistic Case : $175.00 │

## Part 9: Lynch Classification
Slow Grower ── Stalwart ── [Fast Grower] ── Cyclical ── Turnaround
  └──> Top-Line: 25% • Operating Margin: 28% • ROIC: 25%

## Part 11: Target Price Bands & Verdict
$10.00 ─────── [$16.70 - $21.71] ───────> [$25.05] ───────> [$33.40] ───────> [$188.75]
(0% MoS Fair Value)

FINAL PORTFOLIO ACTION DIRECTIVE: PASS
TICKER: PLTR
MARKET PRICE: $188.75
SYNTHESIZED INTRINSIC VALUE: $33.40
STANDARD MARGIN OF SAFETY: -465.1% (Overvalued)
DECISION: PASS
`;

const cleanedResult = cleanMarkdownForRendering(testCorruptedMd);
const hasMermaid = cleanedResult.includes("```mermaid\nflowchart TD") && cleanedResult.includes('S1["Stage 1"] --> S2["Stage 2"]\n```');
const unwrappedBullets = !cleanedResult.includes("```\n* Rogue bullet") && cleanedResult.includes("* Rogue bullet item 1");
const noLatex = !cleanedResult.includes("\\frac") && !cleanedResult.includes("$$") && cleanedResult.includes("(**ROIC** / WACC)");
const noPrematureFlywheel = !cleanedResult.includes("two interlocking, self-funding flywheels") && cleanedResult.includes("interlocking operational pillars");
const normalizedTable = cleanedResult.includes("### Enterprise Dual-Core Architecture") && cleanedResult.includes("| :--- | :--- | :--- |");
const normalizedRadar = cleanedResult.includes("| Competitor / Peer | Gross Margin | Operating Margin | ROIC |") && cleanedResult.includes("| **SNOW (Direct Peer)** |");
const normalizedDcfBox = cleanedResult.includes("| Valuation Scenario | Per Diluted Share Value & Market Variance |") && cleanedResult.includes("| **Base Case** | $130.30 |") && !cleanedResult.includes("│");
const normalizedLynch = cleanedResult.includes("| Peter Lynch Archetype | Classification Status |") && cleanedResult.includes("| **Fast Grower** | **ACTIVE ARCHETYPE** |");
const normalizedPriceBand = cleanedResult.includes("| Target Buy Price Band | Price Range ($) |") && cleanedResult.includes("| **Screaming Buy** |");
const normalizedVerdict = cleanedResult.includes("| Decision Parameter | Audited Portfolio Verdict |") && cleanedResult.includes("| **Final Portfolio Action Directive** | **PASS** |");
const noAcademicCreatorNames = !cleanedResult.includes("Graham-Buffett-Greenwald") &&
  !cleanedResult.includes("Greenwald EPV") &&
  !cleanedResult.includes("Sloan Accrual Ratio") &&
  !cleanedResult.includes("Beneish M-Score") &&
  cleanedResult.includes("Proprietary Valuation Triad") &&
  cleanedResult.includes("Earnings Power Value (EPV)") &&
  cleanedResult.includes("Balance Sheet Accrual Ratio") &&
  cleanedResult.includes("Earnings Manipulation Risk Index");
const fenceCount = (cleanedResult.match(/```/g) || []).length;

const formatGuardSource = fs.readFileSync(path.join(process.cwd(), "src/utils/dossierFormatGuard.ts"), "utf8");
const documentGuardSource = fs.readFileSync(path.join(process.cwd(), "src/documentGuard.ts"), "utf8");
const currencyGuardSource = fs.readFileSync(path.join(process.cwd(), "src/currencyGuard.ts"), "utf8");
const combinedGuardsSource = formatGuardSource + "\n" + documentGuardSource + "\n" + currencyGuardSource;

const sampleTickers = ["PLTR", "CALM", "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "META", "TSLA", "ADBE", "FMX", "KOF", "PBR", "VALE", "MELI"];
const hasHardcodedTickerLiteral = sampleTickers.some(t => 
  combinedGuardsSource.includes(`"${t}"`) || 
  combinedGuardsSource.includes(`'${t}'`) || 
  combinedGuardsSource.includes(`\`${t}\``)
);
const hasSyntheticFallbacks = formatGuardSource.includes("188.75") || 
                              formatGuardSource.includes("33.40") ||
                              /\|\s*Company\s*\|\s*Role\s*\|\s*\d+%/i.test(formatGuardSource);
const noHardcodedTickersInGuard = !hasHardcodedTickerLiteral && !hasSyntheticFallbacks;

// Verify Zero Persistent File Leaks & Clean Environment Isolation
const serverSource = fs.readFileSync(path.join(process.cwd(), "server.ts"), "utf8");
const typesSource = fs.readFileSync(path.join(process.cwd(), "src/types.ts"), "utf8");

const noPersistentFileLeaks = 
  !serverSource.includes(".persistent") &&
  !serverSource.includes("toggle-persistent") &&
  !serverSource.includes("purge-unpinned") &&
  !typesSource.includes("persistent?:");

const cleanIsolationActive = 
  serverSource.includes("function enforceCleanTickerEnvironment") &&
  serverSource.includes("enforceCleanTickerEnvironment(newTicker,") &&
  serverSource.includes("delete state.crosscheckVerdict;");

// Dual Visualizer Parity Verification (Flywheel vs. Linear Value Chain)
const testOrganicFlywheel = `
# Valuation Analysis: DEMO
#### 1.7 The 5-Stage Compounding Flywheel Architecture
1. **Marketplace Scale:** Traffic expands.
2. **Merchant Monetization:** Sellers join platform.
3. **Logistics Reinforcement:** Fulfillment centers densify.
4. **Credit Underwriting:** Fintech spreads expand.
5. **Reinvestment Engine:** Cash flows re-fund customer acquisition and traffic.
`;

const testLinearChain = `
# Valuation Analysis: DEMO
#### 1.7 Compounding Architecture: LINEAR VALUE CHAIN / CYCLICAL COMMODITY (NO ORGANIC FLYWHEEL)
1. **Disciplined Project Screening:** Selective bidding on fixed-unit contracts.
2. **Fleet Mobilization:** Staging yellow iron in regional hubs.
3. **Precision Execution:** Grading site pads with GPS telematics.
4. **Milestone Cash Collection:** Releasing retainage and collecting catch-up margins.
5. **Discretionary Capital Allocation:** Reinvestment is manual via M&A and fleet replacement.
`;

const cleanedOrganicFlywheel = cleanMarkdownForRendering(testOrganicFlywheel);
const organicFlywheelValid = cleanedOrganicFlywheel.includes("S5 ==>|<b>Closed-Loop Compounding Reinvestment</b>| S1") &&
                             cleanedOrganicFlywheel.includes("##### Flywheel Mechanics Walkthrough");

const cleanedLinearChain = cleanMarkdownForRendering(testLinearChain);
const linearChainValid = cleanedLinearChain.includes("S1 --> S2") &&
                         cleanedLinearChain.includes("S4 --> S5") &&
                         !cleanedLinearChain.includes("==>|<b>Closed-Loop Compounding Reinvestment</b>| S1") &&
                         !cleanedLinearChain.includes("==> S1") &&
                         cleanedLinearChain.includes("Linear Value Chain Architecture (Audited: No Organic Flywheel)") &&
                         cleanedLinearChain.includes("##### Linear Value Chain Walkthrough");

// Static Prompt Formatting Linter: Verify all 12 Prompts enforce negative formatting directives
const allPromptsList = [...MASTER_PROMPTS, CROSSCHECK_PROMPT];
let allPromptsHaveFormattingDirectives = true;
for (const p of allPromptsList) {
  const hasFormattingDirective = 
    p.text.includes("CRITICAL FORMATTING DIRECTIVE") ||
    /strictly forbidden from outputting/i.test(p.text);
  if (!hasFormattingDirective) {
    console.error(`FAIL: Prompt Part ${p.id} missing mandatory CRITICAL FORMATTING DIRECTIVE!`);
    allPromptsHaveFormattingDirectives = false;
  }
}

console.log(`Dossier Format Guard - Static Prompt Directives (All 12 Prompts): ${allPromptsHaveFormattingDirectives ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Mermaid Preservation: ${hasMermaid ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Rogue Block Unwrapping: ${unwrappedBullets ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Zero Raw LaTeX: ${noLatex ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Zero Premature Flywheels: ${noPrematureFlywheel ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - GFM Table Normalization: ${normalizedTable ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Competitor Radar GFM Table: ${normalizedRadar ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - DCF Scenario GFM Table (Zero Box Chars): ${normalizedDcfBox ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Lynch Continuum GFM Table: ${normalizedLynch ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Target Price Band GFM Table: ${normalizedPriceBand ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Definitive Verdict GFM Table: ${normalizedVerdict ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Desk Nomenclature Scrubbing: ${noAcademicCreatorNames ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Zero Hardcoded Tickers/Prices: ${noHardcodedTickersInGuard ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Zero Persistent File Leakage: ${noPersistentFileLeaks ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Clean Ticker Isolation Active: ${cleanIsolationActive ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Dual Visualizer Parity (Organic Flywheel): ${organicFlywheelValid ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Dual Visualizer Parity (Linear Value Chain Zero-Loop): ${linearChainValid ? "PASS" : "FAIL"}`);
console.log(`Dossier Format Guard - Exact Fences (Expected 2, Got ${fenceCount}): ${fenceCount === 2 ? "PASS" : "FAIL"}`);

if (
  !allPromptsHaveFormattingDirectives ||
  !hasMermaid ||
  !unwrappedBullets ||
  !noLatex ||
  !noPrematureFlywheel ||
  !normalizedTable ||
  !normalizedRadar ||
  !normalizedDcfBox ||
  !normalizedLynch ||
  !normalizedPriceBand ||
  !normalizedVerdict ||
  !noAcademicCreatorNames ||
  !noHardcodedTickersInGuard ||
  !noPersistentFileLeaks ||
  !cleanIsolationActive ||
  !organicFlywheelValid ||
  !linearChainValid ||
  fenceCount !== 2
) {
  console.error("FAIL: Dossier Format Guard verification failed!");
  process.exit(1);
}

// 13. Verify Visualizer Chart Disambiguation & Single Cardinality Guard
console.log("\n--- Gate 13: Visualizer Chart Disambiguation & Single Cardinality Guard ---");
import { getTableChartType } from "../src/components/MarkdownView.js";
import { convertMarkdownToHtml } from "../src/utils/googleDocs.js";

const rorcHeaders = [
  "RORC Calculation Methodology (Q2 2017 – Q2 2026 Full 10-Period Horizon)",
  "Starting Owner Earnings (Q2 2017) ($M)",
  "Ending Owner Earnings (Q2 2026) ($M)",
  "Numerator: Earnings Power Variance ($M)",
  "Denominator: Cumulative Capital Retained ($M)",
  "Calculated RORC (%)",
  "Hurdle Rate (10.00%) Verdict"
];
const rorcRows = [
  ["1. Economic Normalized Basis", "$144.10", "$1,863.00", "+$1,718.91", "$6,067.89", "28.33%", "PASS (> 10.00%)"],
  ["2. Loan-Adjusted Cash Owner Earnings Basis (OCF - Loans - Maint. CapEx)", "$280.56", "$4,022.26", "+$3,741.70", "$9,474.89", "39.49%", "PASS (> 10.00%)"]
];

const cagrHeaders = [
  "Longitudinal Metric Series",
  "Q2 2017 Base ($M)",
  "Q2 2021 Base ($M)",
  "Q2 2023 Base ($M)",
  "Q2 2026 TTM ($M)",
  "3-Year CAGR (50% Wt)",
  "5-Year CAGR (30% Wt)",
  "10-Period CAGR (20% Wt, N=9 / N=10)",
  "Synthesized CSV-Weighted Growth Rate"
];
const cagrRows = [
  ["Consolidated Revenue (revenue)", "$1,040.68", "$5,524.01", "$12,463.00", "$35,182.00", "41.33%", "44.82%", "47.85%", "43.68%"],
  ["Forensic Normalized Owner Earnings (Trough Q2 26 Endpoint)", "$165.56", "$423.87", "$1,847.00", "$3,005.68", "17.62%", "47.96%", "37.98%", "30.80%"],
  ["WC-Stripped CSV Owner Earnings (OCF ex-WC - Maint. CapEx - SBC)", "$165.56", "$423.87", "$2,431.00", "$4,500.88", "22.79%", "60.40%", "44.33%", "38.38%"]
];

const trendHeaders = [
  "Metric ($ Millions, except %)",
  "Q2 2017",
  "Q2 2018",
  "Q2 2019",
  "Q2 2020",
  "Q2 2021",
  "Q2 2022",
  "Q2 2023",
  "Q2 2024",
  "Q2 2025",
  "Q2 2026 (TTM)"
];
const trendRows = [
  ["Operating Cash Flow (GAAP)", "$371.72", "$149.85", "$289.68", "$849.85", "$618.87", "$1,639.70", "$4,537.00", "$5,971.00", "$7,913.16", "$13,163.68"],
  ["Total CapEx (capitalExpenditure)", "($74.34)", "($87.07)", "($122.39)", "($160.40)", "($422.70)", "($564.17)", "($421.00)", "($636.00)", "($1,064.24)", "($1,415.69)"],
  ["Maintenance CapEx (1.0x D&A)", "($34.93)", "($44.40)", "($56.20)", "($84.55)", "($145.79)", "($303.18)", "($473.00)", "($578.00)", "($680.00)", "($985.00)"],
  ["Normalized Owner Earnings (Forensic Basis)", "$165.56", "($19.01)", "($35.22)", "$45.85", "$423.87", "$1,328.00", "$1,847.00", "$3,058.53", "$4,865.03", "$3,005.68"]
];

const rorcChartType = getTableChartType(rorcHeaders, rorcRows);
const cagrChartType = getTableChartType(cagrHeaders, cagrRows);
const trendChartType = getTableChartType(trendHeaders, trendRows);

const rorcCorrectlyRejected = rorcChartType === null;
const cagrCorrectlyRejected = cagrChartType === null;
const trendCorrectlyAccepted = trendChartType === "trend";

console.log(`RORC Table Classification (Must be null, got ${rorcChartType}): ${rorcCorrectlyRejected ? "PASS" : "FAIL"}`);
console.log(`CAGR Table Classification (Must be null, got ${cagrChartType}): ${cagrCorrectlyRejected ? "PASS" : "FAIL"}`);
console.log(`Historical Cash Flow Table Classification (Must be trend, got ${trendChartType}): ${trendCorrectlyAccepted ? "PASS" : "FAIL"}`);

if (!rorcCorrectlyRejected || !cagrCorrectlyRejected || !trendCorrectlyAccepted) {
  console.error("FAIL: getTableChartType misclassified tables!");
  process.exit(1);
}

// Test End-to-End HTML conversion with all 3 tables present in a single dossier markdown
const multiTableMd = `
# Valuation Analysis: TEST

## Part 1: Capital Allocation
| ${rorcHeaders.join(" | ")} |
| ${rorcHeaders.map(() => ":---").join(" | ")} |
${rorcRows.map(r => `| ${r.join(" | ")} |`).join("\n")}

## Part 3: Cash Flow Integrity
### 1.4 Historical Cash Flow & Owner Earnings Trend
| ${trendHeaders.join(" | ")} |
| ${trendHeaders.map(() => ":---").join(" | ")} |
${trendRows.map(r => `| ${r.join(" | ")} |`).join("\n")}

### 1.5 Longitudinal Growth Rate Calibration
| ${cagrHeaders.join(" | ")} |
| ${cagrHeaders.map(() => ":---").join(" | ")} |
${cagrRows.map(r => `| ${r.join(" | ")} |`).join("\n")}
`;

const renderedHtml = convertMarkdownToHtml(multiTableMd, "TEST_Valuation_Dossier.html", "TEST");
const trajectoryMatches = renderedHtml.match(/<span class="chart-title">\s*Cash Flow (?:&amp;|&) Owner Earnings Trajectory\s*<\/span>/gi) || [];
const exactSingleTrajectory = trajectoryMatches.length === 1;

console.log(`Single Trajectory Chart Latch (Expected exactly 1, got ${trajectoryMatches.length}): ${exactSingleTrajectory ? "PASS" : "FAIL"}`);

if (!exactSingleTrajectory) {
  console.error(`FAIL: convertMarkdownToHtml rendered ${trajectoryMatches.length} trajectory charts (Must be exactly 1)!`);
  process.exit(1);
}

// Sub-test: Revenue Segment Mix Column Disambiguation (% of Total vs YoY Growth Rate)
const segmentTableMd = `
## Part 1: Strategic & Moat Analysis
### 1.2 Business Model & Revenue Segments
| Operating Business Segment | TTM Revenue ($M) | % of Total Revenue | YoY Growth Rate (%) | Key Drivers |
| :--- | :---: | :---: | :---: | :--- |
| Core Services | $8,640 | 86.4% | +42.3% | Expanding ecosystem monetization |
| Retail Products | $1,360 | 13.6% | +75.4% | Direct sales surge |
| — Aux Sub-Segment | $300 | 3.0% | +10.0% | Internal subcomponent |
| Total Consolidated Revenue | $10,000 | 100.0% | +45.0% | Full base |
`;

const segmentHtml = convertMarkdownToHtml(segmentTableMd, "TEST_Valuation_Dossier.html", "TEST");
const servicesHas86 = segmentHtml.includes("Core Services") && segmentHtml.includes("86.4%") && !segmentHtml.includes('title="Core Services: 42.3%"');
const productsHas13 = segmentHtml.includes("Retail Products") && segmentHtml.includes("13.6%") && !segmentHtml.includes('title="Retail Products: 75.4%"');
const omittedAuxSub = !segmentHtml.includes('title="— Aux Sub-Segment');

const segmentDisambiguationPassed = servicesHas86 && productsHas13 && omittedAuxSub;

console.log(`Revenue Segment Disambiguation (Prioritize % Total over YoY Growth & Omit Sub-components): ${segmentDisambiguationPassed ? "PASS" : "FAIL"}`);

if (!segmentDisambiguationPassed) {
  console.error("FAIL: Revenue Segment chart latched onto YoY growth or included sub-components instead of % of Total Revenue!");
  process.exit(1);
}

// 14. Verify Hardcore Anti-Anchoring Firewall & Multi-Mode Prompt Integrity
console.log("\n--- Gate 14: Hardcore Anti-Anchoring Firewall & Multi-Mode Prompt Integrity ---");
import { SLINGSHOT_PROMPT, SENTINEL_PROMPT } from "../src/prompts.js";

// Check that SLINGSHOT_PROMPT and SENTINEL_PROMPT have required directives
const slingshotValid = 
  SLINGSHOT_PROMPT.text.includes("CRITICAL FORMATTING DIRECTIVE") &&
  SLINGSHOT_PROMPT.text.includes("CRITICAL VOICE DIRECTIVE") &&
  SLINGSHOT_PROMPT.text.includes("4-Vector Buy-Side Forensic Cash Integrity Audit") &&
  SLINGSHOT_PROMPT.text.includes("SUGGESTED ACTION: INVEST / PASS / ESCALATE") ||
  SLINGSHOT_PROMPT.text.includes("INVEST / PASS / ESCALATE");

const sentinelValid = 
  SENTINEL_PROMPT.text.includes("CRITICAL FORMATTING DIRECTIVE") &&
  SENTINEL_PROMPT.text.includes("CRITICAL VOICE DIRECTIVE") &&
  SENTINEL_PROMPT.text.includes("Prior Dossier Part 11 Monitoring Dashboard Audit") &&
  SENTINEL_PROMPT.text.includes("Universal Transitory vs. Structural Standard (Snowstorm Protocol)") &&
  SENTINEL_PROMPT.text.includes("HOLD / ACCUMULATE / LIQUIDATE") &&
  !SENTINEL_PROMPT.text.includes("TRIM is permitted");

console.log(`Slingshot Prompt Integrity (6 Pillars, Voice, Formats, ESCALATE directive): ${slingshotValid ? "PASS" : "FAIL"}`);
console.log(`Sentinel Prompt Integrity (Monitoring, Snowstorm, 4 Isolation Gates, Zero TRIM): ${sentinelValid ? "PASS" : "FAIL"}`);

// Check that server.ts does NOT inject pythonValuation or screenerOrigin into buildPromptRequest or prepareFileContextParts
const serverCode = fs.readFileSync(path.join(process.cwd(), "server.ts"), "utf8");
const promptBuilderCode = serverCode.slice(serverCode.indexOf("function buildPromptRequest"), serverCode.indexOf("function prepareFileContextParts") + 600);
const zeroPythonInPrompts =
  !promptBuilderCode.includes("pythonValuation") &&
  !promptBuilderCode.includes("bolsa_multiple") &&
  !promptBuilderCode.includes("screenerOrigin");
const manifestFirewallEnforced = promptBuilderCode.includes("isScreenerManifestFilename");

console.log(`Hardcore Anti-Anchoring Firewall (Zero Python/Manifest in Prompt Pre-Flight Context): ${zeroPythonInPrompts ? "PASS" : "FAIL"}`);
console.log(`Screener Manifest Gate 14 Exclusion (prepareFileContextParts filters _screener_manifest.json): ${manifestFirewallEnforced ? "PASS" : "FAIL"}`);

if (!slingshotValid || !sentinelValid || !zeroPythonInPrompts || !manifestFirewallEnforced) {
  console.error("FAIL: Gate 14 Anti-Anchoring Firewall or Multi-Mode prompt integrity failed!");
  process.exit(1);
}

// 15. Verify Gemini 4 Model Currency, Explicit Model Governance & Universal High Thinking Floor (Gate 15)
console.log("\n--- Gate 15: Gemini 4 Model Currency, Explicit Selection & Universal High Thinking Floor ---");
import {
  normalizeActiveGemini4Model,
  supportsXHighThinking,
  resolveEffectiveThinkingLevel,
  isFrontierModel,
  CURATED_GEMINI4_MODELS
} from "../src/utils/modelGovernance.js";

const rosterValid =
  CURATED_GEMINI4_MODELS.length === 3 &&
  CURATED_GEMINI4_MODELS[0].name === "models/gemini-4-carbon" &&
  CURATED_GEMINI4_MODELS.some(m => m.name === "models/gemini-4-neon") &&
  CURATED_GEMINI4_MODELS.some(m => m.name === "models/gemini-4-hydrogen") &&
  !CURATED_GEMINI4_MODELS.some(m => m.name.includes("argon"));

const argonRedirectValid =
  normalizeActiveGemini4Model("models/gemini-4-argon") === "models/gemini-4-carbon" &&
  normalizeActiveGemini4Model("gemini-4-argon") === "gemini-4-carbon" &&
  normalizeActiveGemini4Model("models/gemini-4-carbon") === "models/gemini-4-carbon";

const clampingValid =
  supportsXHighThinking("models/gemini-4-neon") === true &&
  supportsXHighThinking("models/gemini-4-hydrogen") === true &&
  supportsXHighThinking("models/gemini-4-carbon") === false &&
  supportsXHighThinking("models/gemini-4-argon") === false &&
  resolveEffectiveThinkingLevel("models/gemini-4-carbon", "xhigh") === "high" &&
  resolveEffectiveThinkingLevel("models/gemini-4-carbon", "high") === "high" &&
  resolveEffectiveThinkingLevel("models/gemini-4-argon", "xhigh") === "high" &&
  resolveEffectiveThinkingLevel("models/gemini-4-neon", "xhigh") === "xhigh" &&
  resolveEffectiveThinkingLevel("models/gemini-4-hydrogen", "xhigh") === "xhigh" &&
  isFrontierModel("models/gemini-4-carbon") === true &&
  isFrontierModel("models/gemini-4-neon") === true &&
  isFrontierModel("models/gemini-4-hydrogen") === true;

// Verify Carbon runs EVERY prompt in Mode 1, Mode 2 (Parts 1-12), and Mode 3 at "high"
const carbonUniversalHighValid =
  MASTER_PROMPTS.every(p => resolveEffectiveThinkingLevel("models/gemini-4-carbon", p.defaultThinkingLevel) === "high") &&
  resolveEffectiveThinkingLevel("models/gemini-4-carbon", CROSSCHECK_PROMPT.defaultThinkingLevel) === "high" &&
  resolveEffectiveThinkingLevel("models/gemini-4-carbon", SLINGSHOT_PROMPT.defaultThinkingLevel) === "high" &&
  resolveEffectiveThinkingLevel("models/gemini-4-carbon", SENTINEL_PROMPT.defaultThinkingLevel) === "high";

const xhighParts = new Set([1, 3, 6, 7, 11]);
const highParts = new Set([2, 4, 5, 8, 9, 10]);
const selectiveThinkingValid =
  MASTER_PROMPTS.every(p =>
    xhighParts.has(p.id)
      ? p.defaultThinkingLevel === "xhigh"
      : highParts.has(p.id)
        ? p.defaultThinkingLevel === "high"
        : false
  ) &&
  CROSSCHECK_PROMPT.defaultThinkingLevel === "xhigh" &&
  SLINGSHOT_PROMPT.defaultThinkingLevel === "xhigh" &&
  SENTINEL_PROMPT.defaultThinkingLevel === "xhigh";

// Verify transcript optimizer & all substantive server.ts calls use thinkingLevel: "high" (low strictly confined to maxOutputTokens: 1 pings)
const transcriptIdx = serverCode.indexOf("async function optimizeTranscriptForTokens");
const transcriptEndIdx = transcriptIdx >= 0 ? serverCode.indexOf("let cachedStockAnalysisCookie", transcriptIdx) : -1;
const transcriptSlice =
  transcriptIdx >= 0
    ? serverCode.slice(transcriptIdx, transcriptEndIdx > transcriptIdx ? transcriptEndIdx : transcriptIdx + 3600)
    : "";
const transcriptHighThinkingValid =
  transcriptSlice.includes('thinkingLevel: "high"') &&
  !transcriptSlice.includes('thinkingLevel: "low"');

// Scan active runtime source files for stale 2.5/3.x models, medium retries, or silent valuation model fallbacks
const collectActiveFiles = (dir: string): string[] => {
  const results: string[] = [];
  if (!fs.existsSync(dir)) return results;
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name);
    if (entry.isDirectory()) {
      results.push(...collectActiveFiles(full));
    } else if (/\.(ts|tsx|js|cjs|py)$/.test(entry.name)) {
      const rel = path.relative(process.cwd(), full).replace(/\\/g, "/");
      if (rel.startsWith("scripts/reprocess_") || rel === "scripts/test_engine_prompts.ts") {
        continue;
      }
      results.push(full);
    }
  }
  return results;
};

const activeFiles = [
  path.join(process.cwd(), "server.ts"),
  ...collectActiveFiles(path.join(process.cwd(), "server")),
  ...collectActiveFiles(path.join(process.cwd(), "src")),
  ...collectActiveFiles(path.join(process.cwd(), "scripts"))
];

const legacyModelRegex = /gemini-(?:3\.8|3\.5|3\.1|2\.5)/i;
const mediumRetryRegex = /thinkingLevel:\s*["']medium["']/i;
const silentExecutionFallbackRegex = /state\.config\?\.model\s*\|\|\s*["']models\/gemini-4-(?:carbon|argon|neon)["']/;
const modelSwitchFallbackRegex = /Switching model from .*gemini-3|fallbackModel:\s*["']models\/gemini-3/i;

const legacyHits: string[] = [];
const mediumHits: string[] = [];
const silentFallbackHits: string[] = [];
const switchFallbackHits: string[] = [];

for (const filePath of activeFiles) {
  const rel = path.relative(process.cwd(), filePath).replace(/\\/g, "/");
  const content = fs.readFileSync(filePath, "utf8");
  if (legacyModelRegex.test(content)) legacyHits.push(rel);
  if (mediumRetryRegex.test(content)) mediumHits.push(rel);
  if (silentExecutionFallbackRegex.test(content)) silentFallbackHits.push(rel);
  if (modelSwitchFallbackRegex.test(content)) switchFallbackHits.push(rel);
}

const initExplicitCheckPassed =
  serverCode.includes("Explicit model selection is required");

const gate15Passed =
  rosterValid &&
  argonRedirectValid &&
  clampingValid &&
  carbonUniversalHighValid &&
  selectiveThinkingValid &&
  transcriptHighThinkingValid &&
  legacyHits.length === 0 &&
  mediumHits.length === 0 &&
  silentFallbackHits.length === 0 &&
  switchFallbackHits.length === 0 &&
  initExplicitCheckPassed;

console.log(`Active Gemini 4 Roster (Carbon/Neon/Hydrogen; Argon retired): ${rosterValid ? "PASS" : "FAIL"}`);
console.log(`Deprecated Argon -> Carbon Redirect Guard: ${argonRedirectValid ? "PASS" : "FAIL"}`);
console.log(`X-High Capability Clamping (Carbon -> high, Neon/Hydrogen -> xhigh): ${clampingValid ? "PASS" : "FAIL"}`);
console.log(`Carbon Universal High Thinking Across All Modes (Modes 1, 2 Parts 1-12, Mode 3): ${carbonUniversalHighValid ? "PASS" : "FAIL"}`);
console.log(`Selective X-High Prompt Tiering (Parts 1,3,6,7,11,12,Slingshot,Sentinel = xhigh; others = high): ${selectiveThinkingValid ? "PASS" : "FAIL"}`);
console.log(`Substantive Pre-Flight & Transcript Cleaner High Thinking Enforced: ${transcriptHighThinkingValid ? "PASS" : "FAIL"}`);
console.log(`Zero Outdated Gemini 2.5/3.x Model Strings in Active Code: ${legacyHits.length === 0 ? "PASS" : `FAIL (${legacyHits.join(", ")})`}`);
console.log(`Zero Medium Thinking Floor Violations: ${mediumHits.length === 0 ? "PASS" : `FAIL (${mediumHits.join(", ")})`}`);
console.log(`Zero Silent Execution Fallbacks & Zero 404/403 Switch Blocks: ${(silentFallbackHits.length === 0 && switchFallbackHits.length === 0) ? "PASS" : `FAIL (${[...silentFallbackHits, ...switchFallbackHits].join(", ")})`}`);
console.log(`Explicit Model Selection Enforced on /api/session/init (server.ts): ${initExplicitCheckPassed ? "PASS" : "FAIL"}`);

if (!gate15Passed) {
  console.error("FAIL: Gate 15 Gemini 4 Model Currency & Explicit Model Governance failed!");
  process.exit(1);
}

// 16. Verify Mode 1 -> Mode 2 Escalation Isolation, Single Server Source, Zero Ollama & Zero Zombie Rules (Gate 16)
console.log("\n--- Gate 16: Escalation Isolation, Single Server, Zero Ollama & Zero Zombie Rules ---");
const escalateIdx = serverCode.indexOf('app.post("/api/session/escalate"');
const escalateSlice = escalateIdx >= 0 ? serverCode.slice(escalateIdx, escalateIdx + 1800) : "";
const escalateIsolationPassed =
  escalateSlice.includes("state.history = []") &&
  escalateSlice.includes('state.files = state.files.filter(f => f.id !== "compiled-obsidian-report")') &&
  !escalateSlice.includes("state.files.push(");

const singleServerPassed = !fs.existsSync(path.join(process.cwd(), "server.cloud.ts"));
const zeroOllamaPassed = !/generateContentWithOllama|fetchLocalOllamaModels|prepareOllamaFileContext/.test(serverCode);
const sysInstrCode = fs.readFileSync(path.join(process.cwd(), "system_instructions.txt"), "utf8");
const zeroZombieRulesPassed = !/Sloan Accrual Ratio|Beneish M-Score|Piotroski F-Score|Altman Z-Score|Net Asset Reproduction Floor \(ARV\)|Proprietary Valuation Triad/.test(sysInstrCode);

console.log(`Mode 1 -> Mode 2 Escalation Isolation (Zero state.files Memo Leak & Warm KV Cache): ${escalateIsolationPassed ? "PASS" : "FAIL"}`);
console.log(`Single Server Source of Truth (server.cloud.ts permanently retired): ${singleServerPassed ? "PASS" : "FAIL"}`);
console.log(`Zero Dead Local Ollama Code in server.ts: ${zeroOllamaPassed ? "PASS" : "FAIL"}`);
console.log(`Zero Zombie Banned-Metric Rules in system_instructions.txt: ${zeroZombieRulesPassed ? "PASS" : "FAIL"}`);

if (!escalateIsolationPassed || !singleServerPassed || !zeroOllamaPassed || !zeroZombieRulesPassed) {
  console.error("FAIL: Gate 16 Escalation Isolation / Single Server / Zero Ollama / Zero Zombie Rules failed!");
  process.exit(1);
}

// 17. Verify Structured Metrics Footer, Calibration Log Deduplication, 3-Tier Cash Conversion & Mode 2 Voice Calibration (Gate 17)
console.log("\n--- Gate 17: Structured Metrics Footer, Calibration Log, 3-Tier Cash Conversion & Mode 2 Voice ---");
import os from "os";
import { extractStructuredMetricsBlock, appendCalibrationLogEntry, readCalibrationLog } from "../src/utils/calibrationLog.js";

const sampleWithFooter = `# Verdict\n| Metric | Value |\n| :--- | :--- |\n<!-- TERMINAL_METRICS_JSON: {"intrinsic_value": 142.5, "epv_floor": 98.25, "margin_of_safety": "+21.40%", "decision": "INVEST", "lynch_profile": "Fast Grower"} -->\n`;
const parsedFooter = extractStructuredMetricsBlock(sampleWithFooter);
const strippedMd = cleanMarkdownForRendering(sampleWithFooter);
const structuredMetricsValid =
  parsedFooter !== null &&
  parsedFooter.intrinsic_value === "$142.50" &&
  parsedFooter.epv_floor === "$98.25" &&
  parsedFooter.margin_of_safety === "+21.40%" &&
  parsedFooter.decision === "INVEST" &&
  parsedFooter.lynch_profile === "Fast Grower" &&
  !strippedMd.includes("TERMINAL_METRICS_JSON");

const tmpLogPath = path.join(os.tmpdir(), `v8_cal_test_${Date.now()}.csv`);
appendCalibrationLogEntry({
  date: "2026-11-28", ticker: "DEMO", company: "Demo Corp", period: "Q3-26",
  mode: "slingshot", model: "gemini-4-carbon", tape_price: "$100.00",
  intrinsic_value: "$140.00", epv_floor: "$95.00", margin_of_safety: "+28.57%",
  decision: "INVEST", lynch_profile: "Fast Grower", holds_position: "false"
}, tmpLogPath);
appendCalibrationLogEntry({
  date: "2026-11-28", ticker: "DEMO", company: "Demo Corp", period: "Q3-26",
  mode: "slingshot", model: "gemini-4-carbon", tape_price: "$100.00",
  intrinsic_value: "$142.50", epv_floor: "$98.25", margin_of_safety: "+29.82%",
  decision: "INVEST", lynch_profile: "Fast Grower", holds_position: "false",
  stream1_iv: "$138.00", stream1_epv: "$96.00", stream1_bolsa_mult: "0.62x",
  stream1_g_bolsa_pct: "14.2%", divergence_pct: "+3.26%", screener_lenses: "Compounder|DeepValue"
}, tmpLogPath);
const calRead = readCalibrationLog(tmpLogPath);
fs.unlinkSync(tmpLogPath);
const calibrationLogValid =
  calRead.entries.length === 1 &&
  calRead.entries[0].intrinsic_value === "$142.50" &&
  calRead.entries[0].stream1_iv === "$138.00" &&
  calRead.entries[0].screener_lenses === "Compounder|DeepValue";

const cashConvHarmonized =
  step1.text.includes(">= 85%") &&
  step1.text.includes("80%–85%") &&
  step1.text.includes("< 80%") &&
  SLINGSHOT_PROMPT.text.includes(">= 85% PASS / 80-85% FLAG / < 80% BREACH");

const mode2VoiceCalibrated =
  !step3.text.includes("One verb per sentence") &&
  !CROSSCHECK_PROMPT.text.includes("One verb per sentence") &&
  SLINGSHOT_PROMPT.text.includes("One primary verb per sentence") &&
  SENTINEL_PROMPT.text.includes("One primary verb per sentence");

console.log(`Structured TERMINAL_METRICS_JSON Parse & Render Strip: ${structuredMetricsValid ? "PASS" : "FAIL"}`);
console.log(`Append-Only Decision Calibration Log CSV (19-Col Enriched) & Deduplication: ${calibrationLogValid ? "PASS" : "FAIL"}`);
console.log(`3-Tier Cash Conversion Harmonized (>=85% PASS / 80-85% FLAG / <80% BREACH): ${cashConvHarmonized ? "PASS" : "FAIL"}`);
console.log(`Mode 2 ASD-STE100 Calibrated (Mode 1/3 Strict 15-20w Preserved): ${mode2VoiceCalibrated ? "PASS" : "FAIL"}`);

if (!structuredMetricsValid || !calibrationLogValid || !cashConvHarmonized || !mode2VoiceCalibrated) {
  console.error("FAIL: Gate 17 verification failed!");
  process.exit(1);
}

// 18. Verify Structured-First Bridge Extraction, Legacy 13-Col CSV Compat, Dead Script Retirement & Kernel SHA-256 Parity (Gate 18)
console.log("\n--- Gate 18: Structured-First Valuation Bridge, Legacy CSV Compat, Dead Script Retirement & Kernel Parity ---");
import { execFileSync } from "child_process";
import { extractStream2Metrics } from "../src/services/valuationBridge.js";

// 18a. Structured footer takes priority over misleading table/prose numbers
const misleadingStep = `
| Decision Parameter | Audited Portfolio Verdict |
| :--- | :--- |
| Synthesized Intrinsic Value | $999.00 |
| Zero-Growth EPV Floor | $888.00 |
<!-- TERMINAL_METRICS_JSON: {"intrinsic_value": 155.25, "epv_floor": 102.5, "margin_of_safety": "+24.10%", "decision": "INVEST"} -->
`;
const bridgeExtracted = extractStream2Metrics(misleadingStep);
const structuredBridgeValid =
  bridgeExtracted.source === "structured_json" &&
  bridgeExtracted.iv === 155.25 &&
  bridgeExtracted.epv === 102.5 &&
  bridgeExtracted.verdict === "INVEST";

// 18b. Legacy 13-column calibration CSV parses cleanly with empty trailing optional fields
const legacyTmpPath = path.join(os.tmpdir(), `v8_cal_legacy_${Date.now()}.csv`);
fs.writeFileSync(
  legacyTmpPath,
  [
    "date,ticker,company,period,mode,model,tape_price,intrinsic_value,epv_floor,margin_of_safety,decision,lynch_profile,holds_position",
    "2026-10-01,OLDCO,Old Co,Q2-26,full,gemini-4-carbon,$50.00,$75.00,$48.00,+33.33%,INVEST,Stalwart,false"
  ].join("\n") + "\n",
  "utf8"
);
const legacyRead = readCalibrationLog(legacyTmpPath);
fs.unlinkSync(legacyTmpPath);
const legacyCsvCompatValid =
  legacyRead.entries.length === 1 &&
  legacyRead.entries[0].ticker === "OLDCO" &&
  legacyRead.entries[0].intrinsic_value === "$75.00" &&
  (legacyRead.entries[0].stream1_iv || "") === "";

// 18c. Retired dead legacy scripts stay deleted
const deadScripts = [
  "scripts/enhanced_dcf_screener.py",
  "scripts/franchise_discovery_screener.py",
  "scripts/gemma_moat_triage.py"
];
const deadScriptsRemoved = deadScripts.every(rel => !fs.existsSync(path.join(process.cwd(), rel)));

// 18d. Shared Valuation Kernel SHA-256 Parity & Hygiene Gate
let kernelSyncPassed = false;
try {
  execFileSync("python3", [path.join(process.cwd(), "scripts", "check_kernel_sync.py")], { stdio: "pipe" });
  kernelSyncPassed = true;
} catch (err) {
  kernelSyncPassed = false;
}

// 18e. Batch Parity & End-to-End Gate-14 Manifest Firewall (Upload + Batch Staging + Part 13 Synthesis)
const uploadIdx = serverCode.indexOf('app.post("/api/upload"');
const uploadSlice = uploadIdx >= 0 ? serverCode.slice(uploadIdx, uploadIdx + 1200) : "";
const uploadManifestGuarded = uploadSlice.includes("isScreenerManifestFilename");

const batchIdx = serverCode.indexOf("async function executeBatchCompany");
const batchSlice = batchIdx >= 0 ? serverCode.slice(batchIdx, batchIdx + 5500) : "";
const batchParityValid =
  batchSlice.includes("loadScreenerManifestOutOfBand") &&
  batchSlice.includes("enrichConfigFromFmpProfile") &&
  batchSlice.includes("triggerOutOrBandPythonValuation") &&
  batchSlice.includes("synthesizeDoubleBlindSection");

const batchMgrCode = fs.readFileSync(path.join(process.cwd(), "src", "batchManager.ts"), "utf8");
const batchStagingExcludesJson = batchMgrCode.includes('fn.endsWith(".json")');

console.log(`ValuationBridge Structured-First Priority (TERMINAL_METRICS_JSON > Regex): ${structuredBridgeValid ? "PASS" : "FAIL"}`);
console.log(`Calibration Log Legacy 13-Column CSV Backward Compatibility: ${legacyCsvCompatValid ? "PASS" : "FAIL"}`);
console.log(`Retired Unused Legacy Scripts Permanently Removed: ${deadScriptsRemoved ? "PASS" : "FAIL"}`);
console.log(`Shared Valuation Kernel SHA-256 Parity & Hygiene (check_kernel_sync.py): ${kernelSyncPassed ? "PASS" : "FAIL"}`);
console.log(`End-to-End Batch Parity & Upload/Staging Gate-14 Manifest Firewall: ${(uploadManifestGuarded && batchParityValid && batchStagingExcludesJson) ? "PASS" : "FAIL"}`);

if (!structuredBridgeValid || !legacyCsvCompatValid || !deadScriptsRemoved || !kernelSyncPassed || !uploadManifestGuarded || !batchParityValid || !batchStagingExcludesJson) {
  console.error("FAIL: Gate 18 verification failed!");
  process.exit(1);
}

console.log("\n=== ALL 18 VERIFICATION GATES PASSED PERFECTLY ===");


