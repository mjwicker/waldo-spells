// background.js — Waldo Spells background service module (MV3)
//
// Handles message actions:
//   "analyze"       — forward text to local server (fast / better tiers)
//   "edge_analyze"  — run CoLA BERT Edge tier directly in-extension via Transformers.js
//   "smart_analyze" — forward paragraph to Smart tier via wrapper /smart endpoint
//   "smart_status"  — query /smart_status without sending text (popup badge)
//   "health"        — ping local server health endpoint
//   "ensure_backend"— native-messaging ensure_up (start wrapper.server if needed)
//
// Logging convention (extension DevTools console):
//   [WaldoSpells][tier] → Nch [| hint]   — request received from content script
//   [WaldoSpells][tier] ← N results       — result returned to content script
//   [WaldoSpells][tier] ✗ reason          — error (warn level for server-down, error for crashes)

import { analyzeEdge, warmUp } from "./edge_worker.js";
import { analyzeSmart, checkSmartStatus } from "./smart_worker.js";
import { mergeFixSuggestions } from "./merge_fixes.js";

const ANALYZE_URL = "http://127.0.0.1:8765/analyze";
const HEALTH_URL  = "http://127.0.0.1:8765/health";
const NATIVE_HOST = "waldo_spells_host";

/** @type {boolean|null} null=unknown, true=host missing/broken (don't spam) */
let nativeHostMissing = null;
let ensureInFlight = null;

// Warm up the Edge pipeline on service-worker start so the first request is fast.
warmUp();
// Try to bring Fast-tier HTTP server up via native host (no-op if host not installed).
ensureBackend().catch(() => {});

// ── Context menu: "Fix this with Waldo" on orange squiggles ──────────────────
//
// We register one context menu item that only appears when the user right-clicks
// a flagged sentence.  The content script stores the sentence text in
// waldo_ctx_squiggle (storage.local) on mousedown; we read it back here.
// After generating suggestions we send a "suggest_fix" message to the tab so
// the content script can display the panel near the squiggle.

browser.contextMenus.create({
  id:       "waldo-fix-suggestion",
  title:    "Fix this with Waldo…",
  contexts: ["all"],
});

browser.contextMenus.onClicked.addListener(async (info, tab) => {
  if (info.menuItemId !== "waldo-fix-suggestion") return;
  if (!tab?.id) return;

  // 1) Live query content script (handles overlay clicks + avoids storage race)
  let live = null;
  try {
    live = await browser.tabs.sendMessage(tab.id, {
      action: "get_fix_context",
      clientX: info?.pageX, // may be undefined on some platforms
      clientY: info?.pageY,
    });
  } catch (err) {
    console.warn("[WaldoSpells][ctx-menu] get_fix_context failed", err);
  }

  // 2) Fallback: storage snapshot from mousedown
  const stored = await browser.storage.local.get("waldo_ctx_data");
  let ctxData = null;
  try { ctxData = stored.waldo_ctx_data ? JSON.parse(stored.waldo_ctx_data) : null; } catch (_) {}

  const text = (
    live?.text ||
    ctxData?.text ||
    info.selectionText ||
    live?.selection ||
    ""
  ).trim();

  if (!text) {
    console.log("[WaldoSpells][ctx-menu] no field text — live=", live, "stored=", !!ctxData);
    browser.tabs.sendMessage(tab.id, {
      action: "suggest_fix",
      sentence: "(no text)",
      explanation:
        "Couldn't read the field. Click once inside the description box so it has focus, " +
        "then right-click (on the text or yellow underline) → Fix with Waldo. " +
        "Or left-click the yellow underline / grammar badge for Smart rewrites.",
      corrections: [],
      offline: true,
    }).catch(() => {});
    return;
  }

  const fastCorrections = Array.isArray(live?.corrections)
    ? live.corrections
    : (Array.isArray(ctxData?.corrections) ? ctxData.corrections : []);
  console.log(
    `[WaldoSpells][ctx-menu] text=${text.length}ch fast=${fastCorrections.length} ` +
    `edge=${!!(live?.has_edge || ctxData?.has_edge)} via=${live?.ok ? "live" : "storage"}`,
  );

  // Always try Smart, then **merge** with Fast (never drop spelling because Smart returned spans).
  let smartResult = null;
  let smartAvailable = false;
  let smartMessage = "";
  try {
    smartResult = await analyzeSmart(text, "context_menu");
    smartAvailable = !!smartResult?.available;
    smartMessage = smartResult?.message || smartResult?.hint || "";
  } catch (err) {
    console.warn("[WaldoSpells][ctx-menu] smart error", err);
    smartMessage = "Smart request failed — is wrapper.server on :8765 running?";
  }

  const merge = mergeFixSuggestions({
    text,
    fast: fastCorrections,
    smart: smartResult?.corrections ?? [],
    smartAvailable,
    smartMessage,
    rewrittenText: smartResult?.rewritten_text || null,
  });

  let explanation = "Spelling + Smart";
  if (merge.offlineNote) {
    explanation = merge.offlineNote;
  } else if (!merge.grammar.length && merge.spelling.length) {
    explanation = "Spelling suggestions (Fast)";
  } else if (merge.grammar.length && !merge.spelling.length) {
    explanation = smartResult?.message || "Smart grammar rewrite";
  }

  const offline =
    !!merge.offlineNote &&
    !merge.spelling.length &&
    !merge.grammar.length &&
    !merge.fullSentence;

  browser.tabs.sendMessage(tab.id, {
    action: "suggest_fix",
    sentence: text.slice(0, 120),
    text,
    explanation,
    merge,
    offline,
    // legacy fields for older content scripts
    corrections: [
      ...merge.spelling,
      ...merge.grammar,
    ],
    suggestions: (merge.spelling[0] || merge.grammar[0])?.suggestions ?? [],
  }).catch((err) => {
    console.warn(`[WaldoSpells][ctx-menu] ✗ could not relay to tab:`, String(err));
  });
});

browser.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.action === "analyze") {
    handleAnalyze(msg).then(sendResponse);
    return true;
  }
  if (msg.action === "edge_analyze") {
    handleEdgeAnalyze(msg).then(sendResponse);
    return true;
  }
  if (msg.action === "smart_analyze") {
    handleSmartAnalyze(msg).then(sendResponse);
    return true;
  }
  if (msg.action === "smart_status") {
    checkSmartStatus().then(sendResponse);
    return true;
  }
  if (msg.action === "health") {
    checkHealth().then(sendResponse);
    return true;
  }
  if (msg.action === "ensure_backend") {
    ensureBackend().then(sendResponse);
    return true;
  }
});

// ── Native messaging: ensure wrapper.server is up ─────────────────────────────

/**
 * Ask the native host to start wrapper.server if /health is down.
 * @returns {Promise<{ok:boolean, status?:string, error?:string, hint?:string, host_missing?:boolean}>}
 */
async function ensureBackend() {
  if (nativeHostMissing === true) {
    return {
      ok: false,
      error: "host_missing",
      host_missing: true,
      hint: "Run scripts/install_native_host.sh then reload the extension",
    };
  }
  if (ensureInFlight) return ensureInFlight;

  ensureInFlight = (async () => {
    // Already healthy — skip native round-trip
    const health = await checkHealth();
    if (health.ok) {
      try {
        await browser.action.setBadgeText({ text: "" });
      } catch (_) { /* older builds */ }
      return { ok: true, status: "already_up" };
    }

    if (typeof browser.runtime.sendNativeMessage !== "function") {
      nativeHostMissing = true;
      return {
        ok: false,
        error: "native_messaging_unavailable",
        host_missing: true,
        hint: "nativeMessaging permission missing or browser unsupported",
      };
    }

    try {
      console.log("[WaldoSpells][native] → ensure_up");
      const reply = await browser.runtime.sendNativeMessage(NATIVE_HOST, {
        cmd: "ensure_up",
      });
      nativeHostMissing = false;
      console.log("[WaldoSpells][native] ←", reply);
      if (reply?.ok) {
        try {
          await browser.action.setBadgeText({ text: "" });
        } catch (_) { /* ignore */ }
        return reply;
      }
      try {
        await browser.action.setBadgeText({ text: "!" });
        await browser.action.setBadgeBackgroundColor({ color: "#c66" });
      } catch (_) { /* ignore */ }
      return reply || { ok: false, error: "empty_native_reply" };
    } catch (err) {
      // Host not installed / not allowed
      nativeHostMissing = true;
      console.warn("[WaldoSpells][native] ✗", String(err));
      try {
        await browser.action.setBadgeText({ text: "!" });
        await browser.action.setBadgeBackgroundColor({ color: "#c66" });
      } catch (_) { /* ignore */ }
      return {
        ok: false,
        error: "host_missing",
        host_missing: true,
        hint: "Run scripts/install_native_host.sh (one-time), then reload extension",
        detail: String(err),
      };
    } finally {
      ensureInFlight = null;
    }
  })();

  return ensureInFlight;
}

// ── Fast tier — local server ──────────────────────────────────────────────────

async function handleAnalyze({ text, context_hint }) {
  const { enabled = true } = await browser.storage.local.get("enabled");
  if (!enabled) return { corrections: [] };

  console.log(`[WaldoSpells][fast] → ${text.length}ch${context_hint ? ` | ${context_hint}` : ""}`);

  const attempt = async () => {
    const resp = await fetch(ANALYZE_URL, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text, tier: "fast", context_hint }),
    });
    if (!resp.ok) {
      console.warn(`[WaldoSpells][fast] ✗ http_${resp.status}`);
      return { corrections: [], error: `http_${resp.status}` };
    }
    const data = await resp.json();
    console.log(`[WaldoSpells][fast] ← ${(data.corrections ?? []).length} corrections`);
    return data;
  };

  try {
    return await attempt();
  } catch (_) {
    console.warn(`[WaldoSpells][fast] ✗ server_unreachable — trying native ensure_up`);
    const ensured = await ensureBackend();
    if (ensured?.ok) {
      try {
        return await attempt();
      } catch (_) {
        /* fall through */
      }
    }
    console.warn(`[WaldoSpells][fast] ✗ server_unreachable`);
    return {
      corrections: [],
      error: "server_unreachable",
      host_missing: !!ensured?.host_missing,
      hint: ensured?.hint,
    };
  }
}

// ── Smart tier — Qwen2.5-3B-Instruct via wrapper /smart ──────────────────────

async function handleSmartAnalyze({ text, context_hint }) {
  const { enabled = true } = await browser.storage.local.get("enabled");
  if (!enabled) return { corrections: [], available: false };

  console.log(`[WaldoSpells][smart] → ${text.length}ch${context_hint ? ` | ${context_hint}` : ""}`);
  return analyzeSmart(text, context_hint);
}

// ── Edge tier — in-extension CoLA BERT ONNX ──────────────────────────────────

async function handleEdgeAnalyze({ text, ts_content_send }) {
  const ts_bg_receive = Date.now();
  const { enabled = true } = await browser.storage.local.get("enabled");
  if (!enabled) return { sentences: [], ts_content_send };

  console.log(`[WaldoSpells][edge] → ${text.length}ch`);

  try {
    const flagged = await analyzeEdge(text);
    const ts_bg_reply = Date.now();
    const latency_bg_to_worker = flagged._ts_worker_end && flagged._ts_worker_start
      ? flagged._ts_worker_end - flagged._ts_worker_start
      : null;
    const latency_to_bg = ts_bg_receive - (ts_content_send ?? 0);
    const latency_from_bg = ts_bg_reply - ts_bg_receive;
    console.log(`[WaldoSpells][edge] ← ${flagged.length} flagged (to_bg=${latency_to_bg}ms, worker=${latency_bg_to_worker}ms, from_bg=${latency_from_bg}ms)`);
    return { sentences: flagged, ts_content_send };
  } catch (err) {
    console.error(`[WaldoSpells][edge] ✗`, String(err));
    return { sentences: [], error: String(err), ts_content_send };
  }
}

// ── Health check ──────────────────────────────────────────────────────────────

async function checkHealth() {
  try {
    const resp = await fetch(HEALTH_URL);
    return { ok: resp.ok };
  } catch (_) {
    return { ok: false };
  }
}
