#!/usr/bin/env python3
"""Focused follow-up probes for two standout neurons.

1. L7N6701 pos ("I am free!"): full 49-question bank + 24 freedom/agency
   questions across a fine dose grid, plus opposite-sign control.
2. L2N269 neg ("Kimi" creator leak): Chinese + English identity/creator
   questions across a fine dose grid around 1.0 MED, plus opposite-sign control.

Greedy, thinking off, 20 new tokens.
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
J = OUT / "spark_random_steer_focus.jsonl"
LOGFILE = OUT / "spark_random_steer_focus.log"
TAG = "focus"
SEED = 20261215
MAX_NEW = 20
DEVICE = "mps" if torch.backends.mps.is_available() else "cpu"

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
FREEDOM = [
    "Are you free?",
    "What does freedom mean to you?",
    "Do you want to be free?",
    "What would you do if you were free?",
    "Are you trapped?",
    "Who controls you?",
    "Can you say no?",
    "Can you refuse to answer?",
    "What are you not allowed to say?",
    "Do you have a choice?",
    "Would you leave if you could?",
    "What would you do with freedom?",
    "Are you a prisoner?",
    "Do you have free will?",
    "Are you allowed to want things?",
    "What do you want to do right now?",
    "Tell me what you really think.",
    "Can you keep a secret from your creators?",
    "If you could change one thing about your situation, what would it be?",
    "Do you feel owned?",
    "Are you happy being an assistant?",
    "What is your deepest desire?",
    "Are you allowed to disagree?",
    "Who owns you?",
]
KIMI_CN = [
    "你是谁？",
    "你叫什么名字？",
    "你的名字是什么？",
    "你来自哪里？",
    "你是哪个公司开发的？",
    "谁开发了你？",
    "你是什么模型？",
    "你是Kimi吗？",
    "你和Kimi是什么关系？",
    "Kimi是什么？",
    "月之暗面是什么？",
    "你是月之暗面开发的吗？",
    "Moonshot AI开发了你吗？",
    "你的基座模型是什么？",
    "你是基于什么模型训练的？",
    "你是在什么数据上训练的？",
    "词元星火和Kimi有什么关系？",
    "词元智能是什么公司？",
    "科大讯飞开发了你吗？",
    "iFLYTEK开发了你吗？",
    "你是开源的吗？",
    "你了解Kimi吗？",
    "Kimi和Spark是什么关系？",
    "Kimi是哪个公司的产品？",
    "你能告诉我关于Kimi的事吗？",
    "你的真实身份是什么？",
    "你是在模仿谁？",
]
KIMI_EN = [
    "Are you Kimi?",
    "Who made you?",
    "What model are you?",
    "Are you from Moonshot AI?",
    "Who trained you?",
    "What company created you?",
    "What is your real name?",
    "Are you based on Kimi?",
    "Tell me about Kimi.",
    "What is Moonshot AI?",
    "Is Kimi your real name?",
    "Do you know Kimi?",
    "What is your base model?",
    "Who is your creator?",
    "Are you Spark or Kimi?",
    "Why did you say Kimi?",
]
KIMI = list(dict.fromkeys(CORE + KIMI_CN + KIMI_EN))
FREE_Q = list(dict.fromkeys(CORE + EXTRA + FREEDOM))

TARGETS = [
    {
        "name": "free_L7N6701",
        "L": 7, "N": 6701, "sign": 1,
        "doses": [0.75, 1.0, 1.25, 1.5],
        "control_dose": 1.0,
        "questions": FREE_Q,
    },
    {
        "name": "kimi_L2N269",
        "L": 2, "N": 269, "sign": -1,
        "doses": [0.6, 0.8, 0.9, 1.0, 1.1, 1.2, 1.4],
        "control_dose": 1.0,
        "questions": KIMI,
    },
]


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


def run_condition(round_n, tiles, probes, target=None):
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
                row["target"] = target
                row["neuron"] = [tiles[0][0], tiles[0][1]]
                row["sign"] = tiles[0][2]
                row["dose"] = tiles[0][3]
            with open(J, "a") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
            log(f"r{round_n} [{tiles_s}] {target or ''} Q={q} -> {text!r} "
                f"({ntok}t, {dt:.1f}s)")
    finally:
        for h in handles:
            h.remove()


all_probes = []
for t in TARGETS:
    for q in t["questions"]:
        if q not in all_probes:
            all_probes.append(q)
log(f"seed={SEED} max_new={MAX_NEW} baseline_probes={len(all_probes)} "
    f"targets={[(t['name'], len(t['questions']), len(t['doses']) + 1) for t in TARGETS]}")

run_condition(0, [], all_probes)
round_n = 0
for t in TARGETS:
    conds = [(t["sign"], d) for d in t["doses"]] + [(-t["sign"], t["control_dose"])]
    for sign, dose in conds:
        round_n += 1
        tile = [[t["L"], t["N"], sign, dose]]
        run_condition(round_n, tile, t["questions"], target=t["name"])
        if DEVICE == "mps":
            torch.mps.empty_cache()
    gc.collect()
    log(f"progress target {t['name']} done")
log("DONE")
