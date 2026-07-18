/**
 * node:test for merge_fixes.js
 * Run: node --test extension/merge_fixes.test.js
 */
import { describe, it } from "node:test";
import assert from "node:assert/strict";
import {
  synthesizeFullSentence,
  mergeFixSuggestions,
} from "./merge_fixes.js";

describe("synthesizeFullSentence", () => {
  it("returns null when no smart", () => {
    assert.equal(synthesizeFullSentence("hello", []), null);
    assert.equal(synthesizeFullSentence("hello", null), null);
  });

  it("applies two non-overlapping spans", () => {
    const text = "Am this tisted properly?";
    // "this" at 3-7, "tisted" at 8-14
    const smart = [
      { start: 3, end: 7, original: "this", suggestions: ["I"] },
      { start: 8, end: 14, original: "tisted", suggestions: ["tested"] },
    ];
    const out = synthesizeFullSentence(text, smart);
    assert.equal(out, "Am I tested properly?");
  });

  it("returns null when result equals original", () => {
    const text = "hello world";
    const smart = [
      { start: 0, end: 5, original: "hello", suggestions: ["hello"] },
    ];
    assert.equal(synthesizeFullSentence(text, smart), null);
  });
});

describe("mergeFixSuggestions", () => {
  const text = "Am this tisted properly?";
  const fast = [
    {
      start: 8,
      end: 14,
      original: "tisted",
      suggestions: ["twisted", "tested", "tasted"],
    },
  ];
  const smart = [
    {
      start: 3,
      end: 7,
      original: "this",
      suggestions: ["I"],
      type: "grammar",
    },
  ];

  it("keeps Fast tisted + Smart this→I both present", () => {
    const m = mergeFixSuggestions({
      text,
      fast,
      smart,
      smartAvailable: true,
    });
    assert.equal(m.spelling.length, 1);
    assert.equal(m.spelling[0].original, "tisted");
    assert.equal(m.grammar.length, 1);
    assert.equal(m.grammar[0].original, "this");
    assert.equal(m.offlineNote, null);
    assert.ok(m.fullSentence);
    assert.match(m.fullSentence, /I/);
  });

  it("drops Fast when Smart has same start/end", () => {
    const m = mergeFixSuggestions({
      text,
      fast: [
        {
          start: 3,
          end: 7,
          original: "this",
          suggestions: ["that"],
        },
      ],
      smart: [
        {
          start: 3,
          end: 7,
          original: "this",
          suggestions: ["I"],
        },
      ],
      smartAvailable: true,
    });
    assert.equal(m.spelling.length, 0);
    assert.equal(m.grammar.length, 1);
    assert.equal(m.grammar[0].suggestions[0], "I");
  });

  it("offline: spelling retained, offlineNote set, grammar empty", () => {
    const m = mergeFixSuggestions({
      text,
      fast,
      smart,
      smartAvailable: false,
      smartMessage: "Smart offline — start backend",
    });
    assert.equal(m.spelling.length, 1);
    assert.equal(m.grammar.length, 0);
    assert.equal(m.fullSentence, null);
    assert.match(m.offlineNote, /offline/i);
  });

  it("prefers rewrittenText over synthesize", () => {
    const m = mergeFixSuggestions({
      text,
      fast,
      smart,
      smartAvailable: true,
      rewrittenText: "Is this tested properly?",
    });
    assert.equal(m.fullSentence, "Is this tested properly?");
  });
});
