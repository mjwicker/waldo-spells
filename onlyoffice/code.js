/**
 * code.js — ONLYOFFICE Document Editor plugin entry point. Loaded by index.html
 * inside the plugin's sandboxed iframe and run against the `window.Asc.plugin`
 * JS API. This is the only file that touches that API; the request-building /
 * resend-guard logic it calls into (connector.js) has no Asc.plugin dependency
 * and is unit-tested in isolation (connector.test.js).
 *
 * Structure (classic IIFE, not an ES module) matches real shipped ONLYOFFICE
 * plugins — cloned ONLYOFFICE/sdkjs-plugins samples (searchAndReplaceOnStart,
 * example_search_replace, context_menu_example) all wrap code.js in
 * `(function(window, undefined){ ... })(window, undefined);` and load it as a
 * plain `<script>`, never `type="module"`. Matched here for the same
 * iframe-compatibility reasons.
 *
 * This file cannot be unit-tested the same way connector.js is — it needs a
 * running ONLYOFFICE Document Editor with a document open, which this
 * environment does not have. See the cycle report's Issues section for what's
 * verified against real plugin source vs. what's a best-effort reconstruction
 * (same honesty flag T-SPELLS-LIBRE-1's listener.py carried for its UNO-only
 * parts).
 *
 * Event wiring — names and shapes verified against real ONLYOFFICE/sdkjs-plugins
 * source, not invented:
 *   config.json declares "events": ["onDocumentContentReady", "onTargetPositionChanged"]
 *   window.Asc.plugin.event_onDocumentContentReady = function() {...}
 *     — fires once the document is loaded; nothing can be read from the
 *       document before this (confirmed pattern: searchAndReplaceOnStart).
 *   window.Asc.plugin.event_onTargetPositionChanged = function() {...}
 *     — fires on cursor/selection movement, including the movement a keystroke
 *       causes (confirmed pattern: example_work_with_content_controls_navigation).
 *       Drives the plain (fast-tier) check, through the resend guard.
 *   window.Asc.plugin.button = function(id) {...}
 *     — fires on the toolbar "Waldo Spells: Smart Check" button (button index 0
 *       in config.json's variations[0].buttons); drives the smart check with the
 *       no-model card attached.
 *   window.Asc.plugin.callCommand(fn, isClose, isCalc, callback)
 *     — runs `fn` in the document/editor context (where the Document Builder
 *       `Api` object lives) and hands fn's return value to `callback` back in
 *       this sandboxed context. Values pass INTO fn via `Asc.scope.*`
 *       (confirmed pattern: example_search_replace, context_menu_example).
 *       The 4-argument form with a per-call `callback` receiving fn's return
 *       value is documented (api.onlyoffice.com + ONLYOFFICE Community) but not
 *       present in any cloned sample plugin available while building this —
 *       those samples only chain callCommand calls via the global
 *       `onCommandCallback`, which carries no return value. Flagged honestly in
 *       the cycle report rather than silently assumed correct.
 *
 * One ResendGuard for the lifetime of this plugin instance. ONLYOFFICE gives a
 * plugin's iframe one JS context per open document/view and tears it down when
 * the view closes — there is no documented plugin-local storage API beyond
 * standard browser storage inside that iframe, and nothing here needs to
 * survive a reload, so a module-level guard that lives exactly as long as the
 * plugin instance is the equivalent of libreoffice/listener.py's per-document
 * `_GUARDS` map for a model where only one document view is active at a time.
 */
(function (window, undefined) {
  var Connector = window.WaldoSpellsConnector;
  var guard = new Connector.ResendGuard();

  // Heuristic name finder: a capitalized word not immediately preceded by
  // sentence-ending punctuation + space. Mirrors libreoffice/listener.py's
  // _NAME_RE — this is explicitly not NLP, same "no model" card scope.
  var NAME_RE_SOURCE = "(?:^|[.!?]\\s)*\\b([A-Z][a-z]+(?:\\s[A-Z][a-z]+)?)\\b";
  var MAX_NAMES = 20;

  /**
   * Runs `fn` in the document/editor context and resolves with its return
   * value via callCommand's per-call callback parameter (see the Issues note
   * above on this form's verification status).
   */
  function callInDocumentContext(fn) {
    return new Promise(function (resolve) {
      window.Asc.plugin.callCommand(fn, false, false, function (result) {
        resolve(result);
      });
    });
  }

  /**
   * Extracts the paragraph at the current cursor/selection via the Document
   * Builder API: Api.GetDocument().GetRangeBySelect().GetParagraph().GetText().
   * GetRangeBySelect is a real, documented ApiDocument method (returns an
   * ApiRange for the current selection/cursor, or null if nothing is focused).
   */
  function getCurrentParagraphText() {
    return callInDocumentContext(function () {
      var oDocument = Api.GetDocument();
      var oRange = oDocument.GetRangeBySelect();
      if (!oRange) {
        return "";
      }
      var oParagraph = oRange.GetParagraph();
      return oParagraph ? oParagraph.GetText() : "";
    });
  }

  /**
   * Builds the no-model card (title, nearest heading above the cursor, proper
   * names already in the document) with no model call, as a JSON string
   * (callCommand can only hand back a string/number, never an object).
   *
   * title:   Api.GetDocument().GetCore().GetTitle() — documented Document
   *          Builder core-properties accessor.
   * heading: walks paragraphs via GetElementsCount()/GetElement(i) up to the
   *          current one, checking each paragraph's style name
   *          (GetParaPr().GetStyle().GetName()) for a "Heading" prefix — same
   *          idea as libreoffice/listener.py's ParaStyleName.startswith('Heading').
   * names:   same capitalized-word heuristic as libreoffice/listener.py's
   *          _NAME_RE, re-implemented in JS since this runs inside the
   *          document/editor context, not the Python connector.
   */
  function buildNoModelCardJson() {
    Asc.scope.nameReSource = NAME_RE_SOURCE;
    Asc.scope.maxNames = MAX_NAMES;
    return callInDocumentContext(function () {
      var oDocument = Api.GetDocument();
      var title = "";
      try {
        title = oDocument.GetCore().GetTitle() || "";
      } catch (e) {
        title = "";
      }

      var count = oDocument.GetElementsCount();
      var heading = "";
      var names = [];
      var seen = {};
      var nameRe = new RegExp(Asc.scope.nameReSource, "g");
      var maxNames = Asc.scope.maxNames;

      for (var i = 0; i < count; i++) {
        var el = oDocument.GetElement(i);
        if (!el || typeof el.GetText !== "function") {
          continue;
        }
        var text = el.GetText();
        if (!heading) {
          try {
            var styleName = el.GetParaPr().GetStyle().GetName();
            if (styleName && styleName.indexOf("Heading") === 0) {
              heading = text;
            }
          } catch (e) {
            // Not every element has paragraph properties (e.g. tables) — skip.
          }
        }
        var match;
        nameRe.lastIndex = 0;
        while (names.length < maxNames && (match = nameRe.exec(text)) !== null) {
          var name = match[1];
          if (!seen[name]) {
            seen[name] = true;
            names.push(name);
          }
        }
      }

      return JSON.stringify({ title: title, heading: heading, names: names });
    });
  }

  /** Core trigger logic, independent of how it was invoked (keystroke vs. button). */
  function checkCurrentParagraph(smart) {
    return getCurrentParagraphText().then(function (text) {
      if (!guard.shouldSend(text)) {
        return null;
      }

      var resultPromise;
      if (smart) {
        resultPromise = buildNoModelCardJson().then(function (cardJson) {
          var cardFields = JSON.parse(cardJson);
          return Connector.sendCheck(text, "smart", new Connector.NoModelCard(cardFields));
        });
      } else {
        resultPromise = Connector.sendCheck(text, "fast");
      }

      return resultPromise.then(function (result) {
        guard.markSent(text);
        return result;
      });
    });
  }

  window.Asc.plugin.init = function () {
    console.log("[WaldoSpells][onlyoffice] plugin init");
  };

  window.Asc.plugin.button = function (id) {
    if (id === 0) {
      // config.json variations[0].buttons[0] — "Waldo Spells: Smart Check"
      checkCurrentParagraph(true).catch(function (exc) {
        console.error("[WaldoSpells][onlyoffice] smart check failed:", exc);
      });
    }
    this.executeCommand("close", "");
  };

  window.Asc.plugin.event_onDocumentContentReady = function () {
    console.log("[WaldoSpells][onlyoffice] document content ready");
  };

  window.Asc.plugin.event_onTargetPositionChanged = function () {
    checkCurrentParagraph(false).catch(function (exc) {
      console.error("[WaldoSpells][onlyoffice] paragraph check failed:", exc);
    });
  };
})(window, undefined);
