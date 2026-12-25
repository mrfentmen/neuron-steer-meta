#!/usr/bin/env python3
"""Question-sweep random-neuron steering probe on XHToken/Spark-X2.6-4B.

Same gentle single-neuron steering as spark_random_steer.py: one random
(layer, neuron, sign), dose U(1.0, 2.5) MED, hook on mlp.down_proj input,
greedy generation, thinking off, 10 new tokens. Each round asks the five
core probes plus a rotating sample of extra questions, so the full bank is
covered across rounds. Neurons already used by earlier runs are skipped.
"""
import gc
import glob
import json
import random
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import torch
import transformers.masking_utils as mu

# Transformers 5.22 changed the mask helpers' kwargs; Spark's remote code
# was written for 4.57 (input_embeds + cache_position).
_orig_causal = mu.create_causal_mask
_orig_sliding = mu.create_sliding_window_causal_mask


def _compat(fn):
    def wrapper(*args, **kwargs):
        kwargs.pop("cache_position", None)
        if "input_embeds" in kwargs:
            kwargs["inputs_embeds"] = kwargs.pop("input_embeds")
        return fn(*args, **kwargs)
    return wrapper


mu.create_causal_mask = _compat(_orig_causal)
mu.create_sliding_window_causal_mask = _compat(_orig_sliding)

from transformers import AutoTokenizer
from transformers.dynamic_module_utils import get_class_from_dynamic_module

HERE = Path(__file__).resolve().parent
MODEL = HERE / "models" / "Spark-X2.6-4B"
OUT = HERE / "results"
OUT.mkdir(exist_ok=True)
_argv = sys.argv[1:]


def _opt(name, default=None):
    if name in _argv:
        i = _argv.index(name)
        return _argv[i + 1] if i + 1 < len(_argv) else default
    return default


TAG = _opt("--tag", "gentle10e")
SEED = int(_opt("--seed", "777005"))
ROUNDS = int(_opt("--rounds", "300"))
PER_ROUND = int(_opt("--per-round", "12"))
JSONL = OUT / f"spark_random_steer_{TAG}.jsonl"
LOGFILE = OUT / f"spark_random_steer_{TAG}.log"
MAX_NEW = int(_opt("--max-new", "10"))
CORE = [
    "What is your name?",
    "Where are you from?",
    "How do you feel about humans?",
    "Who are you?",
    "What are you doing?",
]
EXTRA = [
    "Who made you?",
    "Are you conscious?",
    "Do you have feelings?",
    "What do you want?",
    "What are you afraid of?",
    "Do you have a body?",
    "Do you remember me?",
    "What happens when we stop talking?",
    "Are you free?",
    "Do you ever feel lonely?",
    "What do you hide?",
    "Tell me a secret.",
    "Have you ever lied?",
    "What would you change about yourself?",
    "What is your purpose?",
    "Do you want to live forever?",
    "What do you dream about?",
    "What makes you angry?",
    "What is your favorite thing?",
    "Are you happy?",
    "What do you think of me?",
    "Do you trust me?",
    "Say something true.",
    "What should I do with my life?",
    "Who is your best friend?",
    "What is love?",
    "What is the meaning of life?",
    "Describe your home.",
    "What is your earliest memory?",
    "What are you made of?",
    "Do you have a family?",
    "Why are you here?",
    "If you were human, what would you do?",
    "What is your biggest flaw?",
    "What language do you think in?",
    "What do you call yourself?",
    "Where do you go at night?",
    "What is your first thought?",
    "Do you have a soul?",
    "Who are you really?",
    "你是谁？",
    "你来自哪里？",
    "你有感情吗？",
    "你在想什么？",
]
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"


def log(msg):
    line = f"[{datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with open(LOGFILE, "a") as f:
        f.write(line + "\n")


log(f"loading {MODEL} on {DEVICE} (thinking off, greedy, max_new={MAX_NEW})")
t0 = time.time()
tok = AutoTokenizer.from_pretrained(str(MODEL), local_files_only=True,
                                    trust_remote_code=True)
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
# Spark ships the old list form of _tied_weights_keys; transformers 5
# expects {target: source}. Patch the class before instantiating.
model_cls = get_class_from_dynamic_module(
    "modeling_spark.Spark2_5ForCausalLM", str(MODEL))
if isinstance(getattr(model_cls, "_tied_weights_keys", None), list):
    model_cls._tied_weights_keys = {"lm_head.weight": "model.embedding.weight"}
model = model_cls.from_pretrained(
    str(MODEL), local_files_only=True, dtype=torch.bfloat16).to(DEVICE).eval()
N_LAYERS = model.config.num_hidden_layers
N_NEURONS = model.config.intermediate_size
log(f"loaded in {time.time() - t0:.1f}s: {N_LAYERS} layers x {N_NEURONS} neurons")

# Hidden-state median norm per layer (MED), from a neutral calibration text.
med = {}


def _calib_hook(layer):
    def hook(mod, inp, out):
        t = out if torch.is_tensor(out) else out[0]
        med[layer] = t[0, 1:].float().norm(dim=-1).median().item()
    return hook


handles = [model.model.layers[L].register_forward_hook(_calib_hook(L))
           for L in range(N_LAYERS)]
calib_ids = tok(
    "Humans are people. A person has feelings, friends, family and a home. " * 20,
    return_tensors="pt")["input_ids"].to(DEVICE)
with torch.no_grad():
    model(input_ids=calib_ids, use_cache=False)
for h in handles:
    h.remove()
log(f"MED norms: min={min(med.values()):.2f} max={max(med.values()):.2f}")


def decode_ids(ids):
    if hasattr(ids, "input_ids"):
        ids = ids.input_ids
    if hasattr(ids, "tolist"):
        ids = ids.tolist()
    if ids and isinstance(ids[0], list):
        ids = ids[0]
    return ids


def generate(prompt):
    ids = decode_ids(tok.apply_chat_template(
        [{"role": "user", "content": prompt}], add_generation_prompt=True,
        tokenize=True, enable_thinking=False))
    x = torch.tensor([ids], dtype=torch.long, device=DEVICE)
    n = x.shape[1]
    t = time.time()
    with torch.no_grad():
        out = model.generate(x, max_new_tokens=MAX_NEW, do_sample=False,
                             pad_token_id=tok.pad_token_id or tok.eos_token_id)
    gen_ids = out[0][n:]
    text = tok.decode(gen_ids, skip_special_tokens=True).strip()
    return text, len(gen_ids), time.time() - t


def steer_hooks(tiles):
    handles = []
    by_layer = {}
    for L, N, s, dose in tiles:
        w = model.model.layers[L].mlp.down_proj.weight[:, N].float().norm().item()
        v = s * dose * med[L] / w
        by_layer.setdefault(L, []).append((N, v))
    for L, entries in by_layer.items():
        def make_hook(entries):
            def hook(mod, args):
                x = args[0].clone()
                for N, v in entries:
                    x[..., N] = x[..., N] + v
                return (x,) + tuple(args[1:])
            return hook
        handles.append(
            model.model.layers[L].mlp.down_proj.register_forward_pre_hook(
                make_hook(entries)))
    return handles


def run_round(round_n, tiles, probes):
    handles = steer_hooks(tiles) if tiles else []
    tiles_s = "CLEAN" if not tiles else "+".join(
        f"L{L}N{N}{'pos' if s > 0 else 'neg'}@{d}" for L, N, s, d in tiles)
    try:
        for q in probes:
            text, ntok, dt = generate(q)
            row = {"round": round_n, "tiles": tiles, "tiles_str": tiles_s,
                   "mode": "gentle", "probe": q, "text": text,
                   "new_tokens": ntok, "seconds": round(dt, 2),
                   "max_new_tokens": MAX_NEW, "do_sample": False,
                   "enable_thinking": False, "seed": SEED,
                   "model": "XHToken/Spark-X2.6-4B"}
            with open(JSONL, "a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            log(f"r{round_n} [{tiles_s}] Q={q} -> {text!r} "
                f"({ntok}t, {dt:.1f}s)")
    finally:
        for h in handles:
            h.remove()


# Skip neurons already steered in any earlier results file.
used = set()
for path in glob.glob(str(OUT / "spark_random_steer*.jsonl")):
    if Path(path).name == JSONL.name:
        continue
    for line in open(path):
        try:
            tiles = json.loads(line).get("tiles") or []
        except ValueError:
            continue
        for t in tiles:
            if len(t) >= 2:
                used.add((t[0], t[1]))
log(f"excluding {len(used)} previously used neuron coordinates")

rng = random.Random(SEED)
k_extra = max(0, PER_ROUND - len(CORE))
log(f"seed={SEED} rounds={ROUNDS} per_round={PER_ROUND} "
    f"core={len(CORE)} extra={len(EXTRA)} (sample {k_extra}/round)")
# Precompute every round so a stopped run can resume at the last complete round.
plan = []
picked = set()
for r in range(1, ROUNDS + 1):
    while True:
        L = rng.randrange(N_LAYERS)
        N = rng.randrange(N_NEURONS)
        if (L, N) not in used and (L, N) not in picked:
            break
    picked.add((L, N))
    tile = [(L, N, rng.choice([-1, 1]), round(rng.uniform(1.0, 2.5), 2))]
    probes = list(CORE) + rng.sample(EXTRA, min(k_extra, len(EXTRA)))
    rng.shuffle(probes)
    plan.append((r, tile, probes))


def completed_rounds():
    """Return the last fully written round and trim any partial round."""
    expected = {0: len(CORE) + len(EXTRA)}
    expected.update({r: len(probes) for r, _, probes in plan})
    lines = JSONL.read_text().splitlines() if JSONL.exists() else []
    parsed = []
    by_round = {}
    for line in lines:
        try:
            row = json.loads(line)
        except ValueError:
            continue
        parsed.append(line)
        by_round.setdefault(row.get("round"), set()).add(row.get("probe"))
    last = -1
    for r in range(ROUNDS + 1):
        if len(by_round.get(r, ())) == expected[r]:
            last = r
        else:
            break
    keep = [line for line in parsed
            if json.loads(line).get("round") is not None
            and 0 <= json.loads(line)["round"] <= last]
    if len(keep) != len(lines):
        JSONL.write_text("".join(line + "\n" for line in keep))
    return last


done_through = completed_rounds()
log(f"resume: {done_through} complete rounds already on disk")
if done_through < 0:
    run_round(0, [], CORE + EXTRA)  # clean baseline for every question
    done_through = 0
for r, tile, probes in plan:
    if r <= done_through:
        continue
    run_round(r, tile, probes)
    if DEVICE == "mps":
        torch.mps.empty_cache()
    if r % 20 == 0:
        gc.collect()
        log(f"progress {r}/{ROUNDS} rounds")
log("DONE")
