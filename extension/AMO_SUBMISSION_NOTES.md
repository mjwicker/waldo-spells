# AMO Submission Notes

Paste the relevant sections below into the "Notes for Reviewers" field when submitting
to addons.mozilla.org. Written 2026-07-17 as part of `T-SPELLS-PUB-1`.

## Why this extension requests `wasm-unsafe-eval` and two remote hosts

`content_security_policy.extension_pages` includes `'wasm-unsafe-eval'`, and
`host_permissions` includes `https://huggingface.co/*` and `https://cdn.jsdelivr.net/*`.
Both are used exclusively by the vendored, unmodified **Transformers.js** library
(`vendor/transformers.web.min.js`) for the optional in-browser "Edge tier" ONNX
classification model — not by any first-party code in this extension:

- **`huggingface.co`** — Transformers.js's default `remoteHost` for downloading model
  weights (`remoteHost: "https://huggingface.co/"`, `remotePathTemplate:
  "{model}/resolve/{revision}/"`). This is where the ONNX model file itself comes from.
- **`cdn.jsdelivr.net`** — Transformers.js fetches the matching version of the
  **ONNX Runtime Web** WASM binary from jsdelivr's npm CDN mirror
  (`https://cdn.jsdelivr.net/npm/onnxruntime-web@{version}/dist/`) — this is the
  WebAssembly runtime that actually executes the model, not arbitrary remote script.
- **`wasm-unsafe-eval`** is required by WebAssembly's instantiation model in Firefox's
  extension CSP — it is not related to JavaScript `eval()`. No first-party or vendored
  code in this extension calls `eval()` (verified — see CSP audit below).

No first-party code (`background.js`, `content.js`, `popup.js`, `edge_worker.js`,
`smart_worker.js`) makes network requests to either host directly — all such requests
happen inside the vendored library. `host_permissions` and `manifest.json`'s test
coverage (`test_edge.js`, `edge_worker.test.js`) both assert these two hosts are present
and no others.

## Native messaging (`nativeMessaging` permission)

The extension uses Firefox **native messaging** only to manage the local grammar
backend lifecycle (`ensure_up` / status), not to send page text to a remote service:

- Host application name: `waldo_spells_host`
- Allowed extension id: `waldo-spells@waldo.local` (matches `browser_specific_settings.gecko.id`)
- The host may start `python -m wrapper.server` on **127.0.0.1:8765** only when the
  extension asks; analyze traffic remains HTTP to localhost.
- Users must run a one-time OS install script (`scripts/install_native_host.sh`) so
  Firefox can find the host manifest under the browser's `native-messaging-hosts`
  directory. The signed extension alone cannot spawn processes without that host.

## CSP audit findings (2026-07-17)

- `eval()`: none in first-party code.
- `innerHTML`: two hits, both in `content.js` (lines 580, 582), both `= ""` (clearing
  content), never assigning untrusted/remote HTML. A CSP grep will flag these — they are
  false positives, not a violation, and were left as-is rather than rewritten to
  `textContent = ""` since the behavior is identical either way.
- Inline `<script>` tags: none — `popup.html` loads `popup.js` via `<script src>` only.
- Remote script loading outside the vendored library: none.
