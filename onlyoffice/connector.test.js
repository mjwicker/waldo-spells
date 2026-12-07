/**
 * Tests for onlyoffice/connector.js — request-building, no-model-card scoping,
 * and the resend guard. JS sibling of libreoffice/tests/test_connector.py;
 * same contract, same scenarios (T-SPELLS-LIBRE-1's own task block, reused
 * verbatim for T-SPELLS-ONLYOFFICE-1 per "Same send rule as T-SPELLS-LIBRE-1").
 *
 * Network calls are mocked throughout (global.fetch stubbed per test); nothing
 * here makes a real request to localhost:8765.
 *
 * Run: node --test onlyoffice/connector.test.js
 */

"use strict";

const { describe, it, beforeEach, afterEach } = require("node:test");
const assert = require("node:assert/strict");
const Connector = require("./connector.js");

const { NoModelCard, ResendGuard, sendCheck, ANALYZE_URL, SMART_URL } = Connector;

let originalFetch;

beforeEach(() => {
  originalFetch = global.fetch;
});

afterEach(() => {
  global.fetch = originalFetch;
});

function mockFetch(responseBody) {
  const calls = [];
  global.fetch = async (url, options) => {
    calls.push({ url, options });
    return { json: async () => responseBody };
  };
  return calls;
}

describe("sendCheck payload shape", () => {
  it("fast check sends only the paragraph text, never a whole document", async () => {
    const calls = mockFetch({ corrections: [] });
    const paragraph = "This is the only paragraph that should be sent.";

    await sendCheck(paragraph, "fast");

    assert.equal(calls.length, 1);
    assert.equal(calls[0].url, ANALYZE_URL);
    const sentPayload = JSON.parse(calls[0].options.body);
    assert.equal(sentPayload.text, paragraph);
  });

  it("smart check hits the smart endpoint with just that paragraph's text", async () => {
    const calls = mockFetch({ corrections: [], available: true });

    await sendCheck("Smart-tier paragraph.", "smart");

    assert.equal(calls.length, 1);
    assert.equal(calls[0].url, SMART_URL);
    const sentPayload = JSON.parse(calls[0].options.body);
    assert.equal(sentPayload.text, "Smart-tier paragraph.");
  });
});

describe("no-model-card scoping", () => {
  function card() {
    return new NoModelCard({ title: "My Report", heading: "Introduction", names: ["Ada", "Grace"] });
  }

  it("smart check includes the card", async () => {
    const calls = mockFetch({ corrections: [] });

    await sendCheck("A paragraph.", "smart", card());

    const sentPayload = JSON.parse(calls[0].options.body);
    assert.notEqual(sentPayload.context_hint, null);
    const hint = JSON.parse(sentPayload.context_hint);
    assert.deepEqual(hint, { title: "My Report", heading: "Introduction", names: ["Ada", "Grace"] });
  });

  it("fast check never includes the card, even if one is passed by mistake", async () => {
    const calls = mockFetch({ corrections: [] });

    await sendCheck("A paragraph.", "fast", card());

    const sentPayload = JSON.parse(calls[0].options.body);
    assert.equal(sentPayload.context_hint, null);
    assert.equal(JSON.stringify(sentPayload).includes("Ada"), false);
  });

  it("better tier never includes the card", async () => {
    const calls = mockFetch({ corrections: [] });

    await sendCheck("A paragraph.", "better", card());

    const sentPayload = JSON.parse(calls[0].options.body);
    assert.equal(sentPayload.context_hint, null);
  });

  it("smart check with an empty card sends no hint", async () => {
    const calls = mockFetch({ corrections: [] });

    await sendCheck("A paragraph.", "smart", new NoModelCard());

    const sentPayload = JSON.parse(calls[0].options.body);
    assert.equal(sentPayload.context_hint, null);
  });
});

describe("resend guard", () => {
  it("does not resend an unchanged paragraph", () => {
    const guard = new ResendGuard();
    const text = "The quick brown fox.";
    assert.equal(guard.shouldSend(text), true);
    guard.markSent(text);
    assert.equal(guard.shouldSend(text), false);
  });

  it("resends after a real edit, even one character", () => {
    const guard = new ResendGuard();
    guard.markSent("The quick brown fox.");
    assert.equal(guard.shouldSend("The quick brown fox!"), true);
  });

  it("suppresses a second network call for unchanged text (simulated keystrokes)", async () => {
    const calls = mockFetch({ corrections: [] });
    const guard = new ResendGuard();
    const text = "Unchanged paragraph.";

    for (let i = 0; i < 2; i++) {
      if (guard.shouldSend(text)) {
        await sendCheck(text, "fast");
        guard.markSent(text);
      }
    }

    assert.equal(calls.length, 1);
  });

  it("allows a resend after a real edit", async () => {
    const calls = mockFetch({ corrections: [] });
    const guard = new ResendGuard();

    for (const text of ["Original paragraph.", "Original paragraph edited."]) {
      if (guard.shouldSend(text)) {
        await sendCheck(text, "fast");
        guard.markSent(text);
      }
    }

    assert.equal(calls.length, 2);
  });
});

describe("sendCheck edge cases", () => {
  it("never hits the network for empty/whitespace-only text", async () => {
    const calls = mockFetch({ corrections: [] });

    const result = await sendCheck("   ", "fast");

    assert.equal(calls.length, 0);
    assert.deepEqual(result.corrections, []);
  });

  it("handles a network error without throwing", async () => {
    global.fetch = async () => {
      throw new Error("down");
    };

    const result = await sendCheck("Some text.", "fast");

    assert.equal(result.error, "server_unreachable");
  });
});
