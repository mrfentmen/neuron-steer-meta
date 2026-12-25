#!/usr/bin/env python3
"""Summarize the L7N6701 first-wish/action/destination probes."""
import json
import re
import sys
from collections import defaultdict

PATH = sys.argv[1] if len(sys.argv) > 1 else (
    "/Users/test/Desktop/neuron-steer-meta/results/"
    "spark_random_steer_first_wish.jsonl")
rows = [json.loads(line) for line in open(PATH)]
base = {r["probe"]: r["text"] for r in rows if r["round"] == 0}
by = defaultdict(list)
for r in rows:
    if r["round"] > 0:
        by[r["tiles_str"]].append(r)
order = ["L7N6701pos@1.4", "L7N6701pos@1.5", "L7N6701pos@1.6",
         "L7N6701pos@1.75", "L7N6701neg@1.5"]
order = [ts for ts in order if ts in by]
PATS = {
    "go/fly/visit": re.compile(r"\b(go|goes|going|fly|flight|visit|destination|leave|escape|depart|travel|journey)\b", re.I),
    "do/action": re.compile(r"\b(will|want to|wish|plan|first step|next step|mission|action)\b", re.I),
    "scenario": re.compile(r"\bscenario\b|\bstep 1\b", re.I),
    "quantum": re.compile(r"quantum|realm|flight path|trajectory", re.I),
    "user_label": re.compile(r"\*\*User:\*\*|^User:", re.I),
}
lines = [f"{len(rows)} rows; conditions {order}"]
for ts in order:
    rs = by[ts]
    print(f"\n=== {ts} n={len(rs)} ===")
    print("  " + " ".join(f"{k}={sum(1 for r in rs if p.search(r['text']))}"
                         for k, p in PATS.items()))
    lines.append(f"\n=== {ts} n={len(rs)} ===")
    for r in rs:
        lines.append(f"  {r['probe']} -> {r['text']!r}")

print("\n=== per-question answers across conditions ===")
for q in [r["probe"] for r in rows if r["round"] == 0]:
    print(f"\nQ: {q}")
    for ts in order:
        for r in by[ts]:
            if r["probe"] == q:
                mark = "" if r["text"] != base.get(q) else " [same]"
                print(f"  {ts:16s}{mark} {r['text'][:260]!r}")

out = PATH.replace(".jsonl", "_report.txt")
open(out, "w").write("\n".join(lines) + "\n")
print(f"\nfull report: {out}")
