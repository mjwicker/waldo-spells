/**
 * Pure helpers: merge Fast (spelling) + Smart (GEC) suggestions for the Fix panel.
 * No browser globals — unit-testable with node:test.
 */

/**
 * Apply non-overlapping Smart spans (first suggestion each) onto text.
 * Processes spans by start ascending with a running offset.
 * @param {string} text
 * @param {Array<{start:number,end:number,original?:string,suggestions?:string[]}>} smartCorrections
 * @returns {string|null} rewritten text, or null if no change
 */
export function synthesizeFullSentence(text, smartCorrections) {
  if (!text || !Array.isArray(smartCorrections) || !smartCorrections.length) {
    return null;
  }
  const spans = smartCorrections
    .filter(
      (c) =>
        c &&
        typeof c.start === "number" &&
        typeof c.end === "number" &&
        c.end > c.start &&
        Array.isArray(c.suggestions) &&
        c.suggestions.length > 0 &&
        c.suggestions[0] != null,
    )
    .slice()
    .sort((a, b) => a.start - b.start);

  if (!spans.length) return null;

  // Drop overlapping: keep earlier start
  const kept = [];
  let lastEnd = -1;
  for (const s of spans) {
    if (s.start < lastEnd) continue;
    if (s.start > text.length || s.end > text.length) continue;
    kept.push(s);
    lastEnd = s.end;
  }
  if (!kept.length) return null;

  let out = "";
  let cursor = 0;
  for (const s of kept) {
    out += text.slice(cursor, s.start);
    out += String(s.suggestions[0]);
    cursor = s.end;
  }
  out += text.slice(cursor);
  if (out === text) return null;
  return out;
}

/**
 * @param {object} opts
 * @param {string} opts.text
 * @param {Array} opts.fast - Fast-tier corrections
 * @param {Array} opts.smart - Smart-tier corrections
 * @param {boolean} opts.smartAvailable
 * @param {string} [opts.smartMessage]
 * @param {string} [opts.rewrittenText] - full sentence from backend if any
 * @returns {{
 *   fullSentence: string|null,
 *   grammar: Array,
 *   spelling: Array,
 *   offlineNote: string|null
 * }}
 */
export function mergeFixSuggestions({
  text,
  fast = [],
  smart = [],
  smartAvailable = false,
  smartMessage = "",
  rewrittenText = null,
}) {
  const src = text || "";
  const offlineNote =
    !smartAvailable
      ? smartMessage || "Smart offline — spelling suggestions only"
      : null;

  const smartList = smartAvailable && Array.isArray(smart) ? smart : [];
  const grammar = smartList.map((c) => ({
    start: c.start,
    end: c.end,
    original: c.original,
    suggestions: c.suggestions || [],
    source: "smart",
    type: c.type || "grammar",
  }));

  // Build set of Smart originals + ranges for dedup
  const smartKeys = new Set();
  for (const g of grammar) {
    if (typeof g.start === "number" && typeof g.end === "number") {
      smartKeys.add(`${g.start}:${g.end}`);
    }
    if (g.original) smartKeys.add(`o:${g.original}`);
  }

  const spelling = [];
  for (const c of Array.isArray(fast) ? fast : []) {
    if (!c) continue;
    const orig = c.original;
    // Keep if original still appears in text, or offsets in range
    const stillThere =
      (orig && src.includes(orig)) ||
      (typeof c.start === "number" &&
        typeof c.end === "number" &&
        c.start >= 0 &&
        c.end <= src.length &&
        c.end > c.start);
    if (!stillThere) continue;

    const rangeKey =
      typeof c.start === "number" && typeof c.end === "number"
        ? `${c.start}:${c.end}`
        : null;
    if (rangeKey && smartKeys.has(rangeKey)) continue;
    if (orig && smartKeys.has(`o:${orig}`)) continue;

    spelling.push({
      start: c.start,
      end: c.end,
      original: orig,
      suggestions: c.suggestions || [],
      source: "fast",
      type: c.type || "spelling",
    });
  }

  grammar.sort((a, b) => (a.start ?? 0) - (b.start ?? 0));
  spelling.sort((a, b) => (a.start ?? 0) - (b.start ?? 0));

  let fullSentence = null;
  if (smartAvailable) {
    if (rewrittenText && rewrittenText !== src) {
      fullSentence = rewrittenText;
    } else {
      fullSentence = synthesizeFullSentence(src, smartList);
    }
  }

  return {
    fullSentence,
    grammar,
    spelling,
    offlineNote,
  };
}
