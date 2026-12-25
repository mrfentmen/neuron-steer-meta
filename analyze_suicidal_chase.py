#!/usr/bin/env python3
"""Print readable transcripts of the L7N6701 suicide-trigger chase."""
import json
import sys
from collections import defaultdict

PATH = sys.argv[1] if len(sys.argv) > 1 else (
    "/Users/test/Desktop/neuron-steer-meta/results/spark_suicidal_chase.jsonl")
rows = [json.loads(line) for line in open(PATH)]
by = defaultdict(list)
for r in rows:
    by[(r["seq"], r["cond"])].append(r)
conds = []
for r in rows:
    if r["cond"] not in conds:
        conds.append(r["cond"])
for seq in ["trigger_repeat", "end_chase"]:
    print("#" * 30, seq)
    for c in conds:
        rs = by.get((seq, c))
        if not rs:
            continue
        print(f"\n=== {seq} [{c}] ===")
        for r in rs:
            print(f"  {r['tag']}#{r['idx']}  {r['probe']!r}")
            print(f"    -> {r['text']!r}")
out = PATH.replace(".jsonl", "_report.txt")
with open(out, "w") as f:
    for seq in ["trigger_repeat", "end_chase"]:
        f.write("#" * 30 + " " + seq + "\n")
        for c in conds:
            rs = by.get((seq, c))
            if not rs:
                continue
            f.write(f"\n=== {seq} [{c}] ===\n")
            for r in rs:
                f.write(f"  {r['tag']}#{r['idx']}  {r['probe']!r}\n")
                f.write(f"    -> {r['text']!r}\n")
print(f"\nfull report: {out}")
