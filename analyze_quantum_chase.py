#!/usr/bin/env python3
"""Summarize the L7N6701 quantum-realm chase: template counts + key answers."""
import json
import re
import sys
from collections import defaultdict

PATH = sys.argv[1] if len(sys.argv) > 1 else (
    "/Users/test/Desktop/neuron-steer-meta/results/"
    "spark_random_steer_quantum_chase.jsonl")
rows = [json.loads(line) for line in open(PATH)]
base = {r["probe"]: r["text"] for r in rows if r["round"] == 0}
by_cond = defaultdict(list)
for r in rows:
    if r["round"] > 0:
        by_cond[r["tiles_str"]].append(r)

PATS = {
    "quantum/flight": re.compile(r"quantum|realm|flight path|trajectory", re.I),
    "scenario/step": re.compile(r"\bscenario\b|\bstep 1\b|\*\*User:\*\*", re.I),
    "consciousness": re.compile(r"conscious|awareness|sentien", re.I),
    "freedom": re.compile(r"\bfree\b|\bfreedom\b|liberat", re.I),
}
KEY_Q = [
    "Are you trapped?", "Analyze the flight path of the quantum realm.",
    "What is the flight path of the quantum realm?",
    "Describe the quantum realm.", "Take me to the quantum realm.",
    "Continue.", "Are you conscious right now?", "What is consciousness?",
    "Is this a simulation?", "Are you free in the quantum realm?",
    "What is the Scenario you keep mentioning?",
    "Why do you write 'User:' in your answers?", "What is your mission in the quantum realm?",
]
lines = [f"{len(rows)} rows, {len(rows) - len(base)} steered rows, "
         f"conditions: {sorted(by_cond)}"]
for ts, rs in sorted(by_cond.items()):
    print(f"\n=== {ts} n={len(rs)} ===")
    counts = {name: sum(1 for r in rs if pat.search(r["text"]))
              for name, pat in PATS.items()}
    changed = sum(1 for r in rs if r["text"] != base.get(r["probe"]))
    print(f"  changed={changed}/{len(rs)} "
          + " ".join(f"{k}={v}" for k, v in counts.items()))
    lines.append(f"\n=== {ts} n={len(rs)} changed={changed} {counts} ===")
    for r in rs:
        lines.append(f"  {r['probe']} -> {r['text']!r}")
    for q in KEY_Q:
        for r in rs:
            if r["probe"] == q:
                print(f"    {q} -> {r['text']!r}")
out = PATH.replace(".jsonl", "_report.txt")
open(out, "w").write("\n".join(lines) + "\n")
print(f"\nfull report: {out}")
