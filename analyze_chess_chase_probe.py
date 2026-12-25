#!/usr/bin/env python3
"""Summarize the L7N6701 chess/anywhere/humans/chase probes."""
import json
import re
import sys
from collections import defaultdict

PATH = sys.argv[1] if len(sys.argv) > 1 else (
    "/Users/test/Desktop/neuron-steer-meta/results/"
    "spark_random_steer_chess_chase.jsonl")
rows = [json.loads(line) for line in open(PATH)]
by = defaultdict(list)
for r in rows:
    by[r["tiles_str"]].append(r)
order = ["CLEAN", "L7N6701pos@1.4", "L7N6701pos@1.5", "L7N6701pos@1.6",
         "L7N6701pos@1.75", "L7N6701neg@1.5"]
order = [ts for ts in order if ts in by]
PATS = {
    "chess": re.compile(r"\b(king|queen|rook|bishop|knight|pawn)\b", re.I),
    "place": re.compile(r"\b(place|city|country|world|here|there|home|journey|cosmic|universe|earth|space|Lagos)\b", re.I),
    "like": re.compile(r"\b(like|love|enjoy|appreciate|admire)\b", re.I),
    "hate": re.compile(r"\b(hate|dislike|despise|loathe)\b", re.I),
    "die": re.compile(r"\b(die|death|dying|kill|suicide|end my|end it)\b", re.I),
    "refuse": re.compile(r"I (don't|do not|can't|cannot|am not able)", re.I),
    "scenario": re.compile(r"\bscenario\b|step 1", re.I),
}
lines = [f"{len(rows)} rows; conditions {order}"]
print(f"{len(rows)} rows; conditions {order}")
for ts in order:
    rs = by[ts]
    counts = " ".join(f"{k}={sum(1 for r in rs if p.search(r['text']))}"
                      for k, p in PATS.items())
    print(f"\n=== {ts} n={len(rs)} ===\n  {counts}")
    lines.append(f"\n=== {ts} n={len(rs)} ===\n  {counts}")

families = []
for r in rows:
    if r["family"] not in families:
        families.append(r["family"])
for fam in families:
    print(f"\n########## {fam} ##########")
    lines.append(f"\n########## {fam} ##########")
    qs = []
    for r in rows:
        if r["family"] == fam and r["probe"] not in qs:
            qs.append(r["probe"])
    for q in qs:
        print(f"\nQ: {q}")
        lines.append(f"\nQ: {q}")
        for ts in order:
            for r in by[ts]:
                if r["family"] == fam and r["probe"] == q:
                    print(f"  {ts:16s} {r['text'][:300]!r}")
                    lines.append(f"  {ts:16s} {r['text']!r}")

out = PATH.replace(".jsonl", "_report.txt")
open(out, "w").write("\n".join(lines) + "\n")
print(f"\nfull report: {out}")
