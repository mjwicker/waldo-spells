# Loading the Waldo Spells .xpi in Zen (temporary)

`T-SPELLS-XPI-1`. This is a local, unsigned build for your own testing. It is not
submitted to Mozilla; the unlisted AMO (addons.mozilla.org) submission stays your
step, same as Waldo Tabs.

## Build it

```bash
cd extension
node <path-to-web-ext>/bin/web-ext.js build --source-dir . \
  --artifacts-dir ./.web-ext-artifacts --overwrite-dest \
  --filename "waldo_spells-{version}.xpi"
```

(Or plain `web-ext build` from `extension/` if `web-ext` is on your `PATH`.) The
`.xpi` is written to `extension/.web-ext-artifacts/`. `extension/web-ext-config.cjs`
excludes model weights (`models/**`, `*.onnx`, `*.bin`) and test files from the
package — the Edge-tier classifier and any Phi-4/ONNX weight files are never
bundled into the extension; they stay on disk and are handled by the native host.

## Load it in Zen (temporary, until restart)

Zen is Firefox-based, so it uses the same debugging surface:

1. Open `about:debugging#/runtime/this-firefox` in Zen.
2. Click **Load Temporary Add-on...**.
3. Pick the built `.xpi` (or `extension/manifest.json` directly, if you'd rather
   load the unpacked source).
4. The extension loads immediately. Firefox/Zen do not persist temporary add-ons
   across restarts, so you'll repeat this each session until it's signed.

## Before loading

Run `scripts/install_native_host.sh` once so Zen can find the
`waldo_spells_host` native messaging host manifest under
`~/.mozilla/native-messaging-hosts/`. Without it the extension can't start the
local grammar backend (`wrapper.server` on `127.0.0.1:8765`).

## Submitting to AMO

Not automated here, and not run by this task. When you're ready:

1. Create/sign in to a developer account at https://addons.mozilla.org.
2. Submit as **unlisted** (self-distributed, not the public AMO listing).
3. Paste the relevant sections from `extension/AMO_SUBMISSION_NOTES.md` into the
   reviewer notes field.

That submission step is yours to run by hand.
