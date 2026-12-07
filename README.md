# Waldo Spells

**A spelling and word-choice checker that runs on your machine.** Firefox extension plus a local backend. Your text does not leave your computer.

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

> **Status:** local tree is a v0.4.x alpha. Fast spell-check works; optional mid and smart models need downloads.
>
> **Version numbers:** the product number on the roadmap is v0.4.1. The Firefox manifest (0.4.5), the Python package (0.1.4), and the test harness each keep their own numbers. This README describes what the code does, not a single shared semver.

## Screenshot

The extension popup with the local backend connected (headless Firefox 160, extension loaded as a temporary add-on). The Smart tier shows "needs RAM" because no smart model is configured on the capture machine.

![Waldo Spells popup showing the server connected and the Smart tier needing RAM](docs/screenshots/popup.png)

## Status

**What works today (in the local tree):**

- Watches text fields in Firefox and flags spelling errors in a tooltip on blur
- Fast tier: local dictionary check through the Python backend (pyenchant over the system Hunspell/Nuspell dictionaries). This is the default and does not need a big model
- Optional mid tier: a T5 grammar model via CTranslate2, if you download and convert it
- Optional in-browser ONNX path (Edge) so some classification can run in Firefox without the backend
- Optional smart tier: prefers an in-process CTranslate2 T5-base model when that model is configured; otherwise can use a local llama.cpp model if enough RAM is free (about 8 GB available); otherwise it falls back to mid
- A native-messaging host can start the backend on demand
- The local tree also has early LibreOffice and OnlyOffice connectors, plus ranking and test-harness work.

**In progress / not done:**

- Smarter word-choice, tone, and rewrite suggestions (roadmap v0.5) are not a finished product feature
- Models are not bundled. Mid and smart tiers stay offline until you install them
- A public v1.0 and a Mozilla add-on listing are still ahead

## Vision / roadmap

Waldo Spells is meant to be a local-first writing helper: fast enough that it never blocks typing, smart enough over time to catch context mistakes (then/than, affect/effect), and private enough that drafts never need to go to a cloud grammar service.

Near-term: keep the tier routing solid, document graceful fallback when a model is missing, and get to a clean public v1.0 / AMO listing. Later integration with the broader Waldo platform is planned; this repo stays useful on its own.

## Install and run

**Requirements (Fast tier):**

```bash
sudo apt install hunspell hunspell-en-us
pip install pyenchant
```

**One-time: install the Firefox native-messaging host** (recommended — starts the backend when the extension needs it):

```bash
./scripts/install_native_host.sh
```

This writes a native-messaging manifest under your Firefox profile's native-messaging directory (on Linux: `~/.mozilla/native-messaging-hosts/`; on macOS: under `~/Library/Application Support/Mozilla/NativeMessagingHosts/`) and points it at `native_host/waldo_spells_host`. Reload the extension after installing.

**Start the server manually** (still works without the native host):

```bash
python3 -m wrapper.server
# Listening on http://127.0.0.1:8765
```

With the native host installed, the extension can start the backend itself, and the popup has a **Start backend** button. Without it, start the server manually — otherwise Fast and Smart tiers stay offline. The in-browser Edge path can still run.

**Load the extension in Firefox:**

1. Open `about:debugging`
2. Click **This Firefox** → **Load Temporary Add-on**
3. Select `extension/manifest.json`
4. If you installed the native host, confirm the popup shows the server as connected (or click **Start backend**)

**Try it:** type `I recieved teh package` in any text input. A tooltip with corrections is meant to appear on blur.

## Optional: Mid and Smart tiers

**Mid tier (gec-t5_small):**

```bash
pip install ctranslate2 transformers sentencepiece
python3 -m wrapper.t5_converter --output ./models/gec-t5_small-ct2  # downloads and converts the model to CTranslate2 INT8
```

**Smart tier:** download the model files the backend expects (see comments in the wrapper and `models/`), and optionally run llama.cpp's server if you are using that fallback. The router will use CTranslate2 when it can, then llama.cpp if enough RAM is free, then mid. No model files are committed in this repo.

## Tests

```bash
uv run pytest
```

## Privacy

Analysis runs on your machine. Text is not sent to a remote API for the local tiers. Do not commit `.env` files or downloaded model weights.

## License

MIT — see [LICENSE](LICENSE).

Copyright (c) 2026 Michael Wicker.

Third-party models and libraries (nuspell, Transformers.js, T5, llama.cpp, and any weights you download) keep their own licenses. Check those before you redistribute a model.
