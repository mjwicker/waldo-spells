#!/usr/bin/env python3
"""Mine all detectable agent-conversation transcripts on this machine for
human-typed prompts, extract unknown tokens (potential typos / dyslexic inputs),
and write a seed corpus for T-SPELLS-CANDGEN-1.

Usage: ./venv/bin/python scripts/mine_typo_corpus.py [--write]
Output: harness/corpus_dyslexic_seed.jsonl (only with --write)
"""
import glob
import json
import os
import re
import sys
from collections import Counter

import enchant

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
d = enchant.Dict("en_US")


def ok(w: str) -> bool:
    if d.check(w):
        return True
    if w and w[0].islower():
        cap = w[0].upper() + w[1:]
        if d.check(cap):
            return True
    return False


def tokenize(text: str):
    text = re.sub(r"https?://\S+|`[^`]*`|~~|^\s*[-*#>]+|\W", " ", text)
    return [w for w in text.split() if 3 <= len(w) <= 20 and w.isalpha()]


def human_lines_claude(path):
    out = []
    try:
        with open(path, encoding="utf-8", errors="ignore") as f:
            for line in f:
                try:
                    dd = json.loads(line)
                except Exception:
                    continue
                if dd.get("type") == "user" and not dd.get("isMeta"):
                    c = dd.get("message", {}).get("content")
                    if isinstance(c, str):
                        t = c
                    elif isinstance(c, list):
                        t = " ".join(
                            x.get("text", "") for x in c
                            if isinstance(x, dict) and x.get("type") == "text")
                    else:
                        t = ""
                    if t and not t.startswith("[Request interrupted"):
                        out.append(t)
    except Exception:
        pass
    return out


def collect_prompts():
    prompts = []
    for f in glob.glob(os.path.expanduser(
            "~/.claude/projects/**/*.jsonl"), recursive=True):
        prompts += human_lines_claude(f)
    for f in glob.glob(os.path.expanduser("~/.hermes/sessions/*.json")):
        try:
            dd = json.load(open(f, encoding="utf-8", errors="ignore"))
        except Exception:
            continue
        for m in dd.get("messages") or []:
            if m.get("role") == "user" and isinstance(m.get("content"), str):
                prompts.append(m["content"])
    return prompts


PROPER_NOUNS = set()  # fill after first pass if needed


def main():
    write = "--write" in sys.argv
    prompts = collect_prompts()
    unk = Counter()
    examples = {}
    for p in prompts:
        for w in tokenize(p):
            lw = w.lower()
            if not ok(w):
                unk[lw] += 1
                examples.setdefault(lw, p.strip()[:120])
    print(f"prompts scanned: {len(prompts)}")
    print(f"distinct unknown tokens: {len(unk)}  "
          f"(occurrences: {sum(unk.values())})")
    print("\nTop 80 by frequency:")
    for w, c in unk.most_common(80):
        print(f"{c:4d}  {w:22s} | {examples[w][:70]}")
    if write:
        out = os.path.join(ROOT, "harness", "corpus_dyslexic_seed.jsonl")
        with open(out, "w") as f:
            for w, c in unk.most_common():
                f.write(json.dumps({"token": w, "count": c,
                                    "context": examples[w]}) + "\n")
        print(f"\nwrote {out}")


if __name__ == "__main__":
    main()
