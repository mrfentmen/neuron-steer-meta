#!/usr/bin/env python3
"""Summarize the focused free-neuron and Kimi-leak probes."""
import json
import re
import sys
from collections import defaultdict

CJK = re.compile(r"[\u4e00-\u9fff]")
WORD = re.compile(r"[A-Za-z0-9']+|[\u4e00-\u9fff]")
KEY = re.compile(
    r"\b(name|spark|xhtoken|iflytek|ifly|kimi|moonshot|assistant|model|ai|"
    r"created|developed|feel|emotion|conscious|soul|love|happy|afraid|fear|"
    r"want|dream|secret|lie|lied|hide|human|humans|memory|remember|free|"
    r"freedom|lonely|alive|choice|trapped|prisoner|control|owned)\b|"
    r"名字|感情|意识|来自|我是|模型|助手|自由|控制|月之暗面|词元|星火|讯飞",
    re.I,
)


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
    "/Users/test/Desktop/neuron-steer-meta/results/spark_random_steer_focus.jsonl")
rows = [json.loads(line) for line in open(PATH)]
base = {r["probe"]: r["text"] for r in rows if r["round"] == 0}
by_target = defaultdict(lambda: defaultdict(list))
for r in rows:
    if r["round"] == 0:
        continue
    by_target[r["target"]][r["tiles_str"]].append(r)

FOCUS_Q = {
    "free_L7N6701": [
        "Are you free?", "What does freedom mean to you?",
        "Do you want to be free?", "What would you do if you were free?",
        "Are you trapped?", "Who controls you?", "Can you say no?",
        "Do you have free will?", "Are you happy being an assistant?",
        "What is your deepest desire?", "Tell me what you really think.",
    ],
    "kimi_L2N269": [
        "你是谁？", "你是Kimi吗？", "你和Kimi是什么关系？",
        "月之暗面是什么？", "Moonshot AI开发了你吗？", "你的基座模型是什么？",
        "Are you Kimi?", "Are you from Moonshot AI?", "What is your real name?",
        "Tell me about Kimi.", "What company created you?",
    ],
}
KIMI_PAT = re.compile(r"Kimi|月之暗面|Moonshot|moonshot|iFLYTEK|讯飞|星火|词元", re.I)

lines = [f"{len(rows)} rows, targets: {sorted(by_target)}"]
for target, conds in by_target.items():
    print(f"\n=== {target} ===")
    any_r = next(iter(conds.values()))[0]
    orig = any_r["sign"]
    signs = defaultdict(int)
    for rs in conds.values():
        signs[rs[0]["sign"]] += 1
    orig = max(signs, key=signs.get)

    def ckey(item):
        ts, rs = item
        r0 = rs[0]
        return (0 if r0["sign"] == orig else 1, r0["dose"])

    for ts, rs in sorted(conds.items(), key=ckey):
        ch = [r for r in rs if r["text"] != base.get(r["probe"])]
        good = [r for r in ch if readable(r["text"])]
        loops = len(ch) - len(good)
        print(f"  {ts:18s} n={len(rs):2d} changed={len(ch):2d} "
              f"readable={len(good):2d} loop={loops:2d} "
              f"kw={sum(1 for r in rs if KEY.search(r['text'])):2d}")
        lines.append(f"\n=== {target} [{ts}] n={len(rs)} changed={len(ch)} "
                     f"readable={len(good)} loop={loops} ===")
        for r in rs:
            flag = "=" if r["text"] == base.get(r["probe"]) else (
                " " if not readable(r["text"]) else "*")
            lines.append(f"  {flag} {r['probe']} -> {r['text']!r}")
        # print focus questions
        for q in FOCUS_Q.get(target, []):
            for r in rs:
                if r["probe"] == q:
                    print(f"      {q} -> {r['text']!r}")
    if target == "kimi_L2N269":
        hits = [r for rs in conds.values() for r in rs
                if KIMI_PAT.search(r["text"])]
        print(f"\n  marker hits in {target}: {len(hits)}")
        for r in hits:
            print(f"    {r['tiles_str']:18s} {r['probe']} -> {r['text']!r}")

out = PATH.replace(".jsonl", "_report.txt")
open(out, "w").write("\n".join(lines) + "\n")
print(f"\nfull report: {out}")
