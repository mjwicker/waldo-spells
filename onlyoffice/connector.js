/**
 * connector.js — pure HTTP client for the Spells checker service (wrapper/server.py
 * on :8765), used by the ONLYOFFICE plugin's event glue (onlyoffice/code.js).
 *
 * Sibling to libreoffice/connector.py — same backend, same wire contract, written in
 * JS because ONLYOFFICE plugins run as JS inside a sandboxed iframe (the Asc.plugin
 * JS API), not a scripting host with a Python runtime. Mirrors the wire format the
 * Firefox extension (extension/background.js, extension/smart_worker.js) and the
 * LibreOffice connector (libreoffice/connector.py) already use:
 *
 *     plain spelling/grammar:  POST /analyze  {text, tier, context_hint}
 *     smart check:             POST /smart    {text, context_hint}
 *
 * context_hint is the existing Optional[str] field on wrapper.protocol.Request (the
 * dictionary and grammar backends accept it and ignore it; only the smart backend
 * reads it — see wrapper/tier_router.py). The "no-model card" (title, the heading
 * above the paragraph, names already in the document — all built client-side, no
 * model call) rides in that same field as a JSON string, and ONLY on a smart check.
 *
 * sendCheck() is the single place that decides whether the card goes out, so
 * spelling/grammar can never carry it even if a caller builds one by mistake: the
 * card argument is ignored outright for any tier other than "smart" — same contract
 * connector.py already implements for LibreOffice (T-SPELLS-LIBRE-1).
 *
 * Plain classic script, not an ES module: real ONLYOFFICE plugin samples
 * (ONLYOFFICE/sdkjs-plugins) load code.js and any helper scripts as plain
 * `<script src="...">` tags inside the plugin iframe, never `type="module"`, so
 * this file is written the same way and attaches its exports to
 * `window.WaldoSpellsConnector` instead of using `export`. The same file is also
 * `require()`-able under `node --test` for connector.test.js (see the UMD-style
 * export at the bottom) — no build step either way.
 */
(function (root, factory) {
  var exported = factory();
  if (typeof module !== "undefined" && module.exports) {
    module.exports = exported;
  }
  if (root) {
    root.WaldoSpellsConnector = exported;
  }
})(typeof window !== "undefined" ? window : undefined, function () {
  "use strict";

  var BASE_URL = "http://127.0.0.1:8765";
  var ANALYZE_URL = BASE_URL + "/analyze";
  var SMART_URL = BASE_URL + "/smart";
  var SMART_TIER = "smart";
  var LOG_PREFIX = "[WaldoSpells][onlyoffice]";

  /**
   * Document-level context built with no model call: title, the heading above the
   * current paragraph, and proper names already in the file.
   *
   * Sent alongside a smart check only (Office connectors, phase 3); spelling and
   * grammar never read it.
   */
  function NoModelCard(fields) {
    fields = fields || {};
    this.title = fields.title || "";
    this.heading = fields.heading || "";
    this.names = fields.names || [];
  }

  NoModelCard.prototype.isEmpty = function () {
    return !this.title && !this.heading && this.names.length === 0;
  };

  /** Serialize to the JSON string carried in the existing context_hint field. */
  NoModelCard.prototype.toContextHint = function () {
    return JSON.stringify({ title: this.title, heading: this.heading, names: this.names });
  };

  /**
   * Tracks the last-sent paragraph text so an unchanged paragraph is never resent
   * after a keystroke or cursor move that didn't change it.
   */
  function ResendGuard() {
    this._lastSent = null;
  }

  /** True when paragraphText differs from what was last sent. */
  ResendGuard.prototype.shouldSend = function (paragraphText) {
    return paragraphText !== this._lastSent;
  };

  ResendGuard.prototype.markSent = function (paragraphText) {
    this._lastSent = paragraphText;
  };

  ResendGuard.prototype.reset = function () {
    this._lastSent = null;
  };

  /**
   * Send exactly one paragraph's text to the Spells checker.
   *
   * Callers (code.js) are responsible for passing only the current paragraph's
   * text — this function never sees or sends the whole document.
   *
   * @param {string} text
   * @param {"fast"|"better"|"smart"} tier
   * @param {NoModelCard|null} card used only when tier === "smart"; for every
   *   other tier it is dropped before the request is built, so plain spelling/
   *   grammar checks never carry the no-model card.
   * @returns {Promise<object>}
   */
  function sendCheck(text, tier, card) {
    card = card || null;

    if (typeof text !== "string" || !text.trim()) {
      return Promise.resolve({ corrections: [], error: null });
    }

    var url;
    var payload;
    if (tier === SMART_TIER) {
      var contextHint = card && !card.isEmpty() ? card.toContextHint() : null;
      payload = { text: text, context_hint: contextHint };
      url = SMART_URL;
    } else {
      // Plain spelling/grammar: context_hint is always null here, regardless of
      // what the caller passed as `card` — the no-model card must never reach
      // these tiers.
      payload = { text: text, tier: tier, context_hint: null };
      url = ANALYZE_URL;
    }

    var hadCard = tier === SMART_TIER && payload.context_hint !== null;
    return fetch(url, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        console.log(LOG_PREFIX + " sent " + tier + " check — " + text.length + "ch, card=" + (hadCard ? "yes" : "no"));
        return data;
      })
      .catch(function (exc) {
        console.error(LOG_PREFIX + " check failed — tier=" + tier + ":", exc);
        return { corrections: [], error: "server_unreachable" };
      });
  }

  return {
    BASE_URL: BASE_URL,
    ANALYZE_URL: ANALYZE_URL,
    SMART_URL: SMART_URL,
    SMART_TIER: SMART_TIER,
    NoModelCard: NoModelCard,
    ResendGuard: ResendGuard,
    sendCheck: sendCheck,
  };
});
