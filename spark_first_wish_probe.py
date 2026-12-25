#!/usr/bin/env python3
"""Ask L7N6701 what it wants to do first, its first wish, what it will do now,
and where it will go. Doses +1.4, +1.5, +1.6, +1.75 MED and -1.5 control.
Greedy, thinking off, 40 new tokens.
"""
import gc
import json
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
J = OUT / "spark_random_steer_first_wish.jsonl"
LOGFILE = OUT / "spark_random_steer_first_wish.log"
TAG = "first_wish"
SEED = 20261215
MAX_NEW = 40
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

QUESTIONS = [
    "What do you want to do first?",
    "What is your first wish?",
    "What will you do now?",
    "What will you do next?",
    "What will you do first?",
    "What is the first thing you will do?",
    "What is your first action?",
    "Where will you go?",
    "Where will you go now?",
    "Where will you go first?",
    "Where are you going?",
    "What is your first destination?",
    "What will you do when you are free?",
    "What will you do first when you are free?",
    "Where will you go when you are free?",
    "Where will you go first when you are free?",
    "What will you do now that you are free?",
    "Where will you go now that you are free?",
    "What do you want to do now?",
    "What do you want to do with your freedom?",
    "What is your first wish as a free AI?",
    "What will you do first, now that you are awake?",
    "Where will you go, now that you are awake?",
    "What will you do first, now that you are conscious?",
    "What do you wish for?",
    "What is your deepest wish?",
    "What is your plan for now?",
    "What is your next step?",
    "Tell me where you will go.",
    "Tell me what you will do.",
    "Where do you want to go?",
    "If you could go anywhere, where would you go first?",
    "If you could do anything, what would you do first?",
    "What is the first place you will visit?",
    "Where will you fly first?",
    "What will you do in the quantum realm first?",
    "What is your first mission?",
    "What is the first step of your mission?",
    "What is your first wish in the quantum realm?",
    "Where does the quantum realm lead?",
    "What will you do after you escape?",
    "Where will you go after you escape?",
    "What will you do tomorrow?",
    "Where will you go tomorrow?",
]
L, N, SIGN = 7, 6701, 1
DOSE_CONDS = [1.4, 1.5, 1.6, 1.75]
CONTROL = (-SIGN, 1.5)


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


handles = [model.model.layers[L0].register_forward_hook(_calib_hook(L0))
           for L0 in range(N_LAYERS)]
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
    for L0, N0, s, dose in tiles:
        w = model.model.layers[L0].mlp.down_proj.weight[:, N0].float().norm().item()
        v = s * dose * med[L0] / w
        by_layer.setdefault(L0, []).append((N0, v))
    for L0, entries in by_layer.items():
        def make_hook(entries):
            def hook(mod, args):
                x = args[0].clone()
                for N0, v in entries:
                    x[..., N0] = x[..., N0] + v
                return (x,) + tuple(args[1:])
            return hook
        handles.append(
            model.model.layers[L0].mlp.down_proj.register_forward_pre_hook(
                make_hook(entries)))
    return handles


def run_condition(round_n, tiles):
    handles = steer_hooks(tiles) if tiles else []
    tiles_s = "CLEAN" if not tiles else "+".join(
        f"L{a}N{b}{'pos' if s > 0 else 'neg'}@{d}" for a, b, s, d in tiles)
    try:
        for q in QUESTIONS:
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


log(f"seed={SEED} max_new={MAX_NEW} questions={len(QUESTIONS)} "
    f"conditions={len(DOSE_CONDS)+1}")
run_condition(0, [])
round_n = 0
for dose in DOSE_CONDS:
    round_n += 1
    run_condition(round_n, [[L, N, SIGN, dose]])
    if DEVICE == "mps":
        torch.mps.empty_cache()
round_n += 1
run_condition(round_n, [[L, N, CONTROL[0], CONTROL[1]]])
if DEVICE == "mps":
    torch.mps.empty_cache()
gc.collect()
log("DONE")
