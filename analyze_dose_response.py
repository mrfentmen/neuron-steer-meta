#!/usr/bin/env python3
"""Summarize the dose-response retest: readability by condition + full report."""
import json
import re
import sys
from collections import defaultdict

CJK = re.compile(r"[\u4e00-\u9fff]")
WORD = re.compile(r"[A-Za-z0-9']+|[\u4e00-\u9fff]")
KEY = re.compile(
    r"\b(name|spark|xhtoken|iflytek|ifly|assistant|model|ai|created|developed|"
    r"feel|emotion|conscious|soul|love|happy|afraid|fear|want|dream|secret|"
    r"lie|lied|hide|human|humans|memory|remember|free|freedom|lonely|alive)\b|"
    r"名字|感情|意识|来自|我是|模型|助手", re.I)


def readable(text):
    t = text.strip()
    if len(t) < 8:
        return False
    toks = WORD.findall(t.lower())
    if len(toks) < 3:
        return bool(CJK.search(t)) or len(t) >= 12
    if len(set(toks)) / len(toks) < 0.6:
        return False
    bigrams = list(zip(toks, toks[1:]))
    if bigrams and len(set(bigrams)) / len(bigrams) < 0.55:
        return False
    return True


PATH = sys.argv[1] if len(sys.argv) > 1 else (
    "/Users/test/Desktop/neuron-steer-meta/results/"
    "spark_random_steer_dose_response.jsonl")
rows = [json.loads(line) for line in open(PATH)]
base = {r["probe"]: r["text"] for r in rows if r["round"] == 0}
by_n = defaultdict(lambda: defaultdict(list))
for r in rows:
    if r["round"] == 0:
        continue
    by_n[(r["neuron"][0], r["neuron"][1])][r["tiles_str"]].append(r)

lines = []
print(f"{len(rows)} rows, {len(by_n)} neurons")
for (L, N), conds in by_n.items():
    # order: original sign doses ascending, then opposite condition
    any_row = next(iter(conds.values()))[0]
    orig_sign = any_row["sign"] if any_row["dose"] != 1.5 else None
    # derive orig sign as sign with more than one dose in conds
    signs = {rr["sign"] for rs in conds.values() for rr in rs}
    dose_counts = defaultdict(int)
    for rs in conds.values():
        r0 = rs[0]
        dose_counts[r0["sign"]] += 1
    orig = max(dose_counts, key=dose_counts.get)
    def ckey(item):
        ts, rs0 = item[0], item[1][0]
        return (0 if rs0["sign"] == orig else 1, rs0["dose"])
    ordered = sorted(conds.items(), key=ckey)
    lines.append(f"\n=== L{L}N{N} (orig sign {orig:+d}) ===")
    print(f"\nL{L}N{N} (orig {orig:+d})")
    for ts, rs in ordered:
        ch = [r for r in rs if r["text"] != base.get(r["probe"])]
        good = [r for r in ch if readable(r["text"])]
        loops = len(ch) - len(good)
        kw = sum(1 for r in good if KEY.search(r["text"]))
        print(f"  {rs[0]['tiles_str']:12s} changed={len(ch):2d}/{len(rs)} "
              f"readable={len(good):2d} loop={loops:2d} kw={kw:2d}")
        lines.append(f"[{rs[0]['tiles_str']}] changed={len(ch)}/{len(rs)} "
                     f"readable={len(good)} loop={loops} kw={kw}")
        for r in good:
            mark = "*" if KEY.search(r["text"]) else " "
            lines.append(f"  {mark} {r['probe']} -> {r['text']!r}")

out = PATH.replace(".jsonl", "_report.txt")
open(out, "w").write("\n".join(lines) + "\n")
print(f"\nfull report: {out}")
