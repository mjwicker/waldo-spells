/**
 * node:test: content.js must load as a classic script (how Firefox loads content scripts).
 * Run: node --test extension/content_classic_script.test.js
 */
import { describe, it } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const dir = new URL(".", import.meta.url);
const src = readFileSync(new URL("content.js", dir), "utf8");

describe("content.js as a classic script", () => {
  it("has no top-level import or export statement", () => {
    assert.equal(/^\s*(import|export)\s/m.test(src.replace(/\/\/.*$/gm, "")), false);
  });

  it("compiles as a classic script and requests merge_fixes.js via dynamic import", () => {
    // vm.Script parses as a classic script: a top-level import throws SyntaxError here.
    assert.doesNotThrow(() => new vm.Script(src, { filename: "content.js" }));
    assert.match(src, /import\(browser\.runtime\.getURL\("merge_fixes\.js"\)\)/);
  });

  it("manifest exposes merge_fixes.js and does not mark the content script as a module", () => {
    const m = JSON.parse(readFileSync(new URL("manifest.json", dir), "utf8"));
    assert.equal("type" in m.content_scripts[0], false);
    const war = m.web_accessible_resources.flatMap((r) => r.resources);
    assert.ok(war.includes("merge_fixes.js"));
  });
});
