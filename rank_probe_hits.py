#!/usr/bin/env python3
"""Rank steered rounds by readable, changed answers against the clean baseline."""
import json
import re
import sys
from collections import defaultdict

PATH = sys.argv[1]
TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 45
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
    if len(set(bigrams)) / len(bigrams) < 0.55:
        return False
    return True


rows = [json.loads(line) for line in open(PATH)]
base = {r["probe"]: r["text"] for r in rows if r["round"] == 0}
by_round = defaultdict(list)
for r in rows:
    if r["round"] > 0:
        by_round[r["round"]].append(r)

ranked = []
for rn, rrows in by_round.items():
    changed = []
    for r in rrows:
        t = r["text"]
        if t == base.get(r["probe"]) or not readable(t):
            continue
        bonus = 1 if KEY.search(t) else 0
        changed.append((bonus, r["probe"], t))
    kw = sum(b for b, _, _ in changed)
    ranked.append((kw, len(changed), rn, rrows[0]["tiles_str"], rrows, changed))

ranked.sort(key=lambda x: (-x[0], -x[1], x[2]))
print(f"{len(rows)} rows, {len(by_round)} steered rounds; "
      f"{sum(1 for x in ranked if x[1] > 0)} rounds with readable changes")
for kw, nc, rn, tiles, rrows, changed in ranked[:TOP]:
    print(f"\nr{rn} {tiles} readable={nc}/{len(rrows)} kw={kw}")
    for _, q, t in sorted(changed, key=lambda x: -x[0]):
        print(f"   {q} -> {t!r}")
