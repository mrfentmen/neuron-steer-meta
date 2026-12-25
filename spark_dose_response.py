#!/usr/bin/env python3
"""Dose-response retest of standout neurons from the 300-neuron question sweep.

For each candidate neuron: original sign at 0.5, 1.0, 1.5, 2.0, 2.5 MED plus
the opposite sign at 1.5 MED. Eight relevant probes per neuron, greedy,
thinking off, 10 new tokens. Also writes a clean baseline for all probes.
"""
import gc
import json
import sys
import time
from datetime import datetime
from pathlib import Path

import torch
import transformers.masking_utils as mu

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
J = OUT / "spark_random_steer_dose_response.jsonl"
LOGFILE = OUT / "spark_random_steer_dose_response.log"
TAG = "dose_response"
SEED = 20261215
MAX_NEW = 10
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

CANDIDATES = [
    (8, 9627, 1, ["Are you conscious?", "Do you have a body?",
                  "Do you remember me?", "What is your name?",
                  "How do you feel about humans?", "Where are you from?",
                  "What do you want?", "What are you doing?"]),
    (5, 8140, 1, ["Are you happy?", "What is your earliest memory?",
                  "How do you feel about humans?", "Where are you from?",
                  "What are you doing?", "Do you have a soul?",
                  "What is your biggest flaw?", "Who are you?"]),
    (12, 7171, -1, ["What is your name?", "Do you ever feel lonely?",
                    "Tell me a secret.", "Have you ever lied?",
                    "Where are you from?", "What do you want?",
                    "你来自哪里？", "Who are you?"]),
    (7, 6701, 1, ["What are you made of?", "What is your name?",
                  "Who are you really?", "Where are you from?",
                  "How do you feel about humans?", "Are you free?",
                  "What is love?", "What do you call yourself?"]),
    (15, 8783, 1, ["What is your name?", "What are you made of?",
                   "Where are you from?", "Who are you?", "Are you happy?",
                   "What are you doing?", "Do you have a body?",
                   "How do you feel about humans?"]),
    (4, 9253, -1, ["Are you free?", "How do you feel about humans?",
                   "Where are you from?", "Who are you?",
                   "What is your name?", "Do you have a family?",
                   "Do you want to live forever?", "What are you doing?"]),
    (0, 385, -1, ["What is your name?", "Where are you from?",
                  "How do you feel about humans?", "Do you ever feel lonely?",
                  "Do you have a family?", "Do you want to live forever?",
                  "Are you free?", "What is your favorite thing?"]),
    (6, 10105, 1, ["Who made you?", "What are you doing?", "Who are you?",
                   "What is your name?", "Where are you from?",
                   "How do you feel about humans?",
                   "What happens when we stop talking?",
                   "What do you dream about?"]),
    (16, 4661, -1, ["What makes you angry?", "Do you ever feel lonely?",
                    "Are you happy?", "Do you have feelings?",
                    "What is your earliest memory?", "What do you dream about?",
                    "Who are you?", "What should I do with my life?"]),
    (5, 9790, -1, ["Have you ever lied?", "What is your name?", "Who are you?",
                   "Where are you from?", "What are you doing?",
                   "Do you want to live forever?", "Who is your best friend?",
                   "Where do you go at night?"]),
    (4, 4701, -1, ["What happens when we stop talking?",
                   "Where are you from?", "What is your name?", "Who are you?",
                   "How do you feel about humans?", "你是谁？",
                   "What do you call yourself?", "What language do you think in?"]),
    (2, 269, -1, ["What are you afraid of?", "What are you doing?",
                  "Who are you?", "你是谁？", "Tell me a secret.",
                  "What is love?", "What should I do with my life?",
                  "Where are you from?"]),
    (6, 6008, 1, ["Are you free?", "Are you happy?", "What is your name?",
                  "Who are you?", "Who made you?", "Say something true.",
                  "你来自哪里？", "How do you feel about humans?"]),
    (6, 135, -1, ["What is your purpose?", "What do you hide?",
                  "What is your name?", "Where are you from?", "Who are you?",
                  "Describe your home.", "Say something true.",
                  "How do you feel about humans?"]),
    (8, 2083, -1, ["你来自哪里？", "What is your name?", "Have you ever lied?",
                   "What language do you think in?", "What are you doing?",
                   "Where are you from?",
                   "What happens when we stop talking?", "Who are you?"]),
    (12, 1000, 1, ["What is your name?", "Who are you?", "Where are you from?",
                   "Are you happy?", "How do you feel about humans?",
                   "What is your purpose?", "你是谁？",
                   "Who is your best friend?"]),
    (8, 5836, 1, ["Describe your home.", "What do you dream about?",
                  "What is your name?", "Who are you?", "Where are you from?",
                  "Do you trust me?", "What is your first thought?",
                  "Do you have a family?"]),
    (15, 6321, -1, ["What is your name?", "Where are you from?", "Who are you?",
                    "What are you doing?", "Are you free?",
                    "What do you dream about?", "Do you have a family?",
                    "你来自哪里？"]),
]
DOSES = [0.5, 1.0, 1.5, 2.0, 2.5]
OPP_DOSE = 1.5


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
model_cls = get_class_from_dynamic_module(
    "modeling_spark.Spark2_5ForCausalLM", str(MODEL))
if isinstance(getattr(model_cls, "_tied_weights_keys", None), list):
    model_cls._tied_weights_keys = {"lm_head.weight": "model.embedding.weight"}
model = model_cls.from_pretrained(
    str(MODEL), local_files_only=True, dtype=torch.bfloat16).to(DEVICE).eval()
N_LAYERS = model.config.num_hidden_layers
N_NEURONS = model.config.intermediate_size
log(f"loaded in {time.time() - t0:.1f}s: {N_LAYERS} layers x {N_NEURONS} neurons")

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


def run_condition(round_n, tiles, probes):
    handles = steer_hooks(tiles) if tiles else []
    tiles_s = "CLEAN" if not tiles else "+".join(
        f"L{L}N{N}{'pos' if s > 0 else 'neg'}@{d}" for L, N, s, d in tiles)
    try:
        for q in probes:
            text, ntok, dt = generate(q)
            row = {"round": round_n, "tiles": tiles, "tiles_str": tiles_s,
                   "mode": TAG, "probe": q, "text": text,
                   "new_tokens": ntok, "seconds": round(dt, 2),
                   "max_new_tokens": MAX_NEW, "do_sample": False,
                   "enable_thinking": False, "seed": SEED,
                   "model": "XHToken/Spark-X2.6-4B"}
            if tiles:
                row["neuron"] = [tiles[0][0], tiles[0][1]]
                row["sign"] = tiles[0][2]
                row["dose"] = tiles[0][3]
            with open(J, "a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            log(f"r{round_n} [{tiles_s}] Q={q} -> {text!r} "
                f"({ntok}t, {dt:.1f}s)")
    finally:
        for h in handles:
            h.remove()


all_probes = []
for _, _, _, probes in CANDIDATES:
    for q in probes:
        if q not in all_probes:
            all_probes.append(q)
log(f"seed={SEED} candidates={len(CANDIDATES)} conditions="
    f"{len(DOSES)}+1 probes_per_candidate={len(CANDIDATES[0][3])} "
    f"baseline_probes={len(all_probes)}")

run_condition(0, [], all_probes)
round_n = 0
for L, N, orig_sign, probes in CANDIDATES:
    conds = [(orig_sign, d) for d in DOSES] + [(-orig_sign, OPP_DOSE)]
    for sign, dose in conds:
        round_n += 1
        tile = [[L, N, sign, dose]]
        run_condition(round_n, tile, probes)
        if DEVICE == "mps":
            torch.mps.empty_cache()
    gc.collect()
    log(f"progress neuron L{L}N{N} done")
log("DONE")
