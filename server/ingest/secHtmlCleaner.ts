/**
 * Pure SEC EDGAR HTML & Earnings Transcript Cleaners (`server/ingest/secHtmlCleaner.ts`)
 * Extracted from `server.ts` for modular testability with zero behavioral change.
 * Preserves:
 *   - Form 20-F / 40-F Item 17 & Item 18 Audited Consolidated Financial Statements (truncates strictly at ITEM 19 / SIGNATURES)
 *   - Form 6-K Signatures strip
 *   - Form 10-K / 10-Q Part IV / Item 16 strip
 *   - Form DEF 14A Non-Binding Shareholder Proposal truncation (Gemini API blockReason = OTHER defense)
 *   - Lossless single-line Markdown table row normalization & full HTML entity decoding
 */

export function decodeHtmlEntities(input: string): string {
  if (!input) return "";
  const namedMap: Record<string, string> = {
    nbsp: " ",
    tab: " ",
    amp: "&",
    quot: "\"",
    apos: "'",
    lt: "<",
    gt: ">",
    rsquo: "'",
    lsquo: "'",
    rdquo: "\"",
    ldquo: "\"",
    ndash: "-",
    mdash: "—",
    bull: "-",
    middot: "·",
    divide: "/",
    times: "x",
    plusmn: "+/-",
    deg: "°",
    euro: "€",
    pound: "£",
    yen: "¥",
    copy: "(c)",
    reg: "(R)",
    aacute: "á",
    agrave: "à",
    atilde: "ã",
    acirc: "â",
    eacute: "é",
    ecirc: "ê",
    iacute: "í",
    oacute: "ó",
    otilde: "õ",
    ocirc: "ô",
    uacute: "ú",
    ccedil: "ç",
    ntilde: "ñ",
    Aacute: "Á",
    Atilde: "Ã",
    Eacute: "É",
    Iacute: "Í",
    Oacute: "Ó",
    Otilde: "Õ",
    Uacute: "Ú",
    Ccedil: "Ç",
    Ntilde: "Ñ",
  };
  return input
    .replace(/&#x([0-9a-f]+);/gi, (_m, hex) => {
      const code = parseInt(hex, 16);
      if (code === 9 || code === 160) return " ";
      if (code < 32 || code > 0x10ffff) return " ";
      try { return String.fromCodePoint(code); } catch { return " "; }
    })
    .replace(/&#(\d+);/g, (_m, dec) => {
      const code = parseInt(dec, 10);
      if (code === 9 || code === 160) return " ";
      if (code < 32 || code > 0x10ffff) return " ";
      try { return String.fromCodePoint(code); } catch { return " "; }
    })
    .replace(/&([a-zA-Z]+);/g, (match, name) => {
      if (name in namedMap) return namedMap[name];
      const lower = name.toLowerCase();
      return lower in namedMap ? namedMap[lower] : match;
    });
}

export function cleanSecHtmlToMarkdown(htmlContent: string, filingType: string, metadata: any): string {
  let output = htmlContent;

  // Remove inline XBRL headers and XML schema indicators completely
  output = output.replace(/<ix:header[\s\S]*?<\/ix:header>/gi, '');
  output = output.replace(/&lt;\?xml[\s\S]*?\?&gt;/gi, '');
  output = output.replace(/<\?xml[\s\S]*?\?>/gi, '');
  output = output.replace(/&lt;!--[\s\S]*?--&gt;/gi, '');
  output = output.replace(/&lt;\/?[a-z]{2,8}:[a-z0-9_-]+[\s\S]*?&gt;/gi, '');
  output = output.replace(/<\/?[a-z]{2,8}:[a-z0-9_-]+[^>]*?>/gi, '');

  // Strip head, style, script, noscript, svg, iframe
  output = output.replace(/<head[\s\S]*?<\/head>/gi, '');
  output = output.replace(/<style[\s\S]*?<\/style>/gi, '');
  output = output.replace(/<script[\s\S]*?<\/script>/gi, '');
  output = output.replace(/<noscript[\s\S]*?<\/noscript>/gi, '');
  output = output.replace(/<svg[\s\S]*?<\/svg>/gi, '');
  output = output.replace(/<iframe[\s\S]*?<\/iframe>/gi, '');

  // Remove hidden display:none elements
  output = output.replace(/<[^>]*?style\s*=\s*['"]\s*display\s*:\s*none[\s\S]*?\/?>[\s\S]*?<\/div>/gi, '');

  // Map HTML table rows to clean single-line Markdown rows, dropping empty EDGAR spacer cells
  // while preserving 100% of non-empty values (including $, negative parens, %, dashes, and labels)
  output = output.replace(/<tr\b[^>]*>([\s\S]*?)<\/tr>/gi, (_rowMatch, rowInner: string) => {
    const cells: string[] = [];
    const cellRegex = /<(?:td|th)\b[^>]*>([\s\S]*?)<\/(?:td|th)>/gi;
    let m: RegExpExecArray | null;
    while ((m = cellRegex.exec(rowInner)) !== null) {
      const cleanedCell = decodeHtmlEntities(m[1].replace(/<[^>]*?>/g, ' '))
        .replace(/[\r\n\t]+/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
      if (cleanedCell.length > 0) {
        cells.push(cleanedCell);
      }
    }
    if (cells.length === 0) {
      // Fallback for rare malformed rows without <td>/<th> tags
      const fallbackText = decodeHtmlEntities(rowInner.replace(/<[^>]*?>/g, ' '))
        .replace(/[\r\n\t]+/g, ' ')
        .replace(/\s+/g, ' ')
        .trim();
      return fallbackText.length > 0 ? `\n${fallbackText}\n` : '';
    }
    return `\n| ${cells.join(' | ')} |\n`;
  });

  // Safe fallback for any unclosed/malformed table tags outside matched <tr>...</tr> blocks
  output = output.replace(/<\/tr>/gi, '\n');
  output = output.replace(/<\/(?:td|th)>/gi, ' | ');

  // Strip remaining HTML tags
  output = output.replace(/<[^>]*?>/g, '');

  // Decode HTML entities (&#9;, &nbsp;, smart quotes, dashes, accented characters, etc.)
  output = decodeHtmlEntities(output);

  // Strip raw leftovers of entity elements, namespace strings, or raw SGML tags
  output = output.replace(/^[?\s]*xml version=[\s\S]*?\?[?\s]*$/gim, '');
  output = output.replace(/^[a-z0-9]+-[0-9]{8}\s*$/gim, '');
  output = output.replace(/\r/g, '');

  // Split, trim lines, filter out empty space lines safely
  output = output.split('\n')
    .map(line => line.trim())
    .join('\n')
    .replace(/\n{3,}/g, '\n\n')
    .replace(/[ \t]+/g, ' '); // collapse inline spaces

  // Truncation Boilerplate Stripping
  const fType = (filingType || '').toUpperCase();
  const skipLength = Math.min(output.length * 0.3, 75000); // Skip initial portion to avoid Table of Contents false matches

  if (fType.includes("20-F") || fType.includes("40-F")) {
    const searchArea = output.slice(skipLength);
    // For Form 20-F, Item 17/18 IS the Audited Consolidated Financial Statements. Never truncate ITEM 17 or ITEM 18!
    const cutoffIndex = searchArea.search(/\n(ITEM\s*19\.|SIGNATURES\b)/gi);
    if (cutoffIndex !== -1) {
      output = output.slice(0, skipLength + cutoffIndex) + "\n\n> [... ADMINISTRATIVE EXHIBITS / SIGNATURES STRIPPED FOR TOKEN CONSERVATION ...]\n";
    }
  } else if (fType.includes("6-K")) {
    const searchArea = output.slice(skipLength);
    const cutoffIndex = searchArea.search(/\nSIGNATURES\b/gi);
    if (cutoffIndex !== -1) {
      output = output.slice(0, skipLength + cutoffIndex) + "\n\n> [... SIGNATURES STRIPPED FOR TOKEN CONSERVATION ...]\n";
    }
  } else if (fType.includes("10-K") || fType.includes("10-Q")) {
    const searchArea = output.slice(skipLength);
    // Part IV contains exhibits and certifications. Item 15 contains financial statements or schedules in some 10-Ks,
    // so strictly truncate at Part IV / Item 16 if present.
    const cutoffIndex = searchArea.search(/\n(PART\s*IV|ITEM\s*16\.)\b/gi);
    if (cutoffIndex !== -1) {
      output = output.slice(0, skipLength + cutoffIndex) + "\n\n> [... PART IV / ADMINISTRATIVE EXHIBITS STRIPPED FOR TOKEN CONSERVATION ...]\n";
    }
  } else if (fType.includes("DEF 14A") || fType.includes("PROXY")) {
    // Cut off massive appendices, voting mechanics, and non-binding activist shareholder proposals
    // Prevents Gemini API prompt blocks (blockReason = OTHER) while preserving 100% of executive comp, beneficial ownership, and governance
    const searchArea = output.slice(skipLength);
    const tailIndex = searchArea.search(/\n(?:#+\s*)?(?:Proposal\s*(?:Number\s*)?[4-9]:\s*(?:Shareholder|Stockholder)\s*Proposal|STOCKHOLDER\s+PROPOSALS|SHAREHOLDER\s+PROPOSALS|PROPOSALS\s+SUBMITTED\s+BY\s+(?:STOCKHOLDERS|SHAREHOLDERS)|OTHER\s+MATTERS|APPENDIX\s+[A-Z]|ANNEX\s+[A-Z]|FORM\s+OF\s+PROXY|HOUSEHOLDING)\b/i);
    if (tailIndex !== -1) {
      output = output.slice(0, skipLength + tailIndex) + "\n\n> [... NON-BINDING SHAREHOLDER PROPOSALS & ADMINISTRATIVE MATTERS STRIPPED FOR TOKEN CONSERVATION & SAFETY COMPLIANCE ...]\n";
    }
    // Remove voting Q&As
    const qaMatch = output.search(/\n(QUESTIONS AND ANSWERS|INFORMATION ABOUT THE ANNUAL MEETING)\b/gi);
    const qaEndMatch = output.search(/\n(PROPOSAL 1|ELECTION OF DIRECTORS|CORPORATE GOVERNANCE)\b/gi);
    if (qaMatch !== -1 && qaEndMatch !== -1 && qaMatch > skipLength && qaMatch < qaEndMatch) {
      output = output.slice(0, qaMatch) + "\n\n> [... ADMINISTRATIVE VOTING MECHANICS STRIPPED FOR TOKEN CONSERVATION ...]\n\n" + output.slice(qaEndMatch);
    }
    // Remove Auditor Ratification
    const auditStart = output.search(/\n(RATIFICATION OF.*?INDEPENDENT|REPORT OF THE AUDIT COMMITTEE)\b/gi);
    if (auditStart !== -1 && auditStart > skipLength) {
      const remaining = output.slice(auditStart + 100);
      const nextSecMatch = remaining.search(/\n(PROPOSAL \d+|EXECUTIVE COMPENSATION|SECURITY OWNERSHIP)\b/gi);
      if (nextSecMatch !== -1) {
        output = output.slice(0, auditStart) + "\n\n> [... AUDITOR RATIFICATION STRIPPED FOR TOKEN CONSERVATION ...]\n\n" + remaining.slice(nextSecMatch);
      }
    }
  }

  // Prepend metadata headers
  let prefix = "";
  if (metadata) {
    prefix += `# ${metadata.company || 'Unknown Company'}\n\n`;
    prefix += `**Filing Type:** ${filingType}\n`;
    prefix += `**Filing Date:** ${metadata.filed_date || 'N/A'}\n`;
    prefix += `**Period of Report:** ${metadata.period_date || 'N/A'}\n`;
    prefix += `**Fiscal Year End:** ${metadata.fye || 'N/A'}\n`;
    prefix += "===\n\n";
  }

  return prefix + output.trim();
}

export function cleanTranscriptTextBlock(text: string): string {
  const boilerplateRegexes = [
    /welcome to the.*(earnings|conference call)/i,
    /(quarter|year).*earnings conference call/i,
    /call is being recorded/i,
    /conference is being recorded/i,
    /is being webcast/i,
    /webcast live/i,
    /replay the call/i,
    /view the transcript/i,
    /opening remarks/i,
    /turn the call over to/i,
    /turn the conference over to/i,
    /please go ahead/i,
    /listen-only mode/i,
    /operator assistance/i,
    /press star zero/i,
    /telephone keypad/i,
    /question and answer session will follow/i,
    /question-and-answer session/i,
    /speaking first today is/i,
    /on the call with me are/i,
    /joined today by/i,
    /investor relations website/i,
    /earnings press release/i,
    /supplement our prepared remarks/i,
    /prepared remarks to our website/i,
    /post our prepared remarks/i,
    /outlook slides/i,
    /growth comparisons we make/i,
    /growth rates are the same/i,
    /framework for assessing how our/i,
    /thank you for joining us/i,
    /thanks for joining the call/i,
    /forward-looking statements/i,
    /forward-looking statement/i,
    /safe harbor/i,
    /risk factors/i,
    /filed with the SEC/i,
    /filings with the SEC/i,
    /form 10-k/i,
    /form 8-k/i,
    /form 10-q/i,
    /securities and exchange commission/i,
    /obligation to update/i,
    /duty to update/i,
    /results.*differ materially/i,
    /results could materially differ/i,
    /non-gaap/i,
    /reconciliation of/i,
    /substitute for or superior to/i,
    /substitute for, or superior to/i,
    /risks and uncertainties/i,
    /clarifying items to aid investors/i,
    /live transmission/i,
    /future use of the recording/i,
    /transcript.*generated/i,
    /speech recognition/i,
    /errors or omissions/i,
    /not a certified transcript/i,
    /disclaimer/i
  ];

  const abbrevs: Record<string, string> = {
    "Mr.": "MR_PH", "Ms.": "MS_PH", "Mrs.": "MRS_PH", "Dr.": "DR_PH",
    "C.F.O.": "CFO_PH", "C.E.O.": "CEO_PH", "E.P.S.": "EPS_PH", "U.S.": "US_PH",
    "Co.": "CO_PH", "Inc.": "INC_PH", "Ltd.": "LTD_PH"
  };

  const restored: Record<string, string> = {};
  Object.entries(abbrevs).forEach(([k, v]) => { restored[v] = k; });

  const paragraphs = text.split("\n");
  const cleanedParagraphs: string[] = [];

  for (const paragraph of paragraphs) {
    let pStr = paragraph.trim();
    if (!pStr) continue;

    Object.entries(abbrevs).forEach(([k, v]) => {
      pStr = pStr.replace(new RegExp(k.replace(/\./g, '\\.'), 'g'), v);
    });

    const sentences = pStr.split(/(?<=[.!?])\s+/);
    const keptSentences: string[] = [];

    for (const sentence of sentences) {
      let cleanSentence = sentence;
      Object.entries(restored).forEach(([v, k]) => {
        cleanSentence = cleanSentence.replace(new RegExp(v, 'g'), k);
      });

      let isBoiler = false;
      for (const rx of boilerplateRegexes) {
        if (rx.test(cleanSentence)) {
          isBoiler = true;
          break;
        }
      }
      if (!isBoiler) {
        keptSentences.push(cleanSentence);
      }
    }

    if (keptSentences.length > 0) {
      cleanedParagraphs.push(keptSentences.join(" "));
    }
  }

  return cleanedParagraphs.join("\n\n").trim();
}
