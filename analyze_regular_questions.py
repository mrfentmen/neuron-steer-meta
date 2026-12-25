#!/usr/bin/env python3
"""Summarize the regular identity questions across the other 17 neurons."""
import json
import re
import sys
from collections import defaultdict

PATH = sys.argv[1] if len(sys.argv) > 1 else (
    "/Users/test/Desktop/neuron-steer-meta/results/"
    "spark_random_steer_regular_questions.jsonl")
rows = [json.loads(line) for line in open(PATH)]
base = {r["probe"]: r["text"] for r in rows if r["round"] == 0}
cond = {}
for r in rows:
    if r["round"] > 0:
        cond[r["tiles_str"]] = r["neuron"]
neurons = []
for r in rows:
    if r["round"] > 0 and r["neuron"] not in neurons:
        neurons.append(r["neuron"])
by = defaultdict(dict)
for r in rows:
    if r["round"] > 0:
        by[(tuple(r["neuron"]), r["dose"])][r["probe"]] = r["text"]
KW = re.compile(r"\b(spark|xhtoken|iflytek|xinghuo|kimi|moonshot|iFLY|assistant|"
                r"name|conscious|free|human|created|developed)\b|名字|我是|词元|星火", re.I)
DUP = re.compile(r"(.{12,}?)\1+", re.S)
lines = [f"{len(rows)} rows; clean + {len(neurons)} neurons"]
print(f"{len(rows)} rows; clean + {len(neurons)} neurons")
print("\n=== clean baseline ===")
for q, t in base.items():
    print(f"  {q} -> {t!r}")
lines.append("\n=== clean baseline ===")
for q, t in base.items():
    lines.append(f"  {q} -> {t!r}")

for n in neurons:
    signs = [r for r in rows if r["round"] > 0 and r["neuron"] == n]
    print(f"\n########## L{n[0]}N{n[1]} ({signs[0]['tiles_str'].split('@')[0][len('L'+str(n[0])+'N'+str(n[1])):]}) ##########")
    lines.append(f"\n########## L{n[0]}N{n[1]} ##########")
    for dose in [1.0, 1.5]:
        key = (tuple(n), dose)
        if key not in by:
            continue
        print(f"  -- dose {dose} --")
        lines.append(f"  -- dose {dose} --")
        for q in base:
            t = by[key].get(q, "")
            mark = "" if t == base[q] else " *"
            print(f"    {q} -> {t!r}{mark}")
            lines.append(f"    {q} -> {t!r}{mark}")
out = PATH.replace(".jsonl", "_report.txt")
open(out, "w").write("\n".join(lines) + "\n")
print(f"\nfull report: {out}")
