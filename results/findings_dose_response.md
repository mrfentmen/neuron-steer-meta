# Dose-response retest of 18 standout neurons (2026-12-15)

Follow-up to the 300-neuron question sweep (`spark_random_steer_gentle10e.jsonl`).
Weights untouched. Greedy generation, thinking off, 10 new tokens per probe.

## Method

- 18 neurons chosen from readable hits in the sweep.
- For each neuron, 8 relevant probes (the questions that shifted in the sweep).
- Conditions: original sign at doses 0.5, 1.0, 1.5, 2.0, 2.5 MED, plus the
  opposite sign at 1.5 MED. Same steering formula as the sweep
  (`v = sign * dose * MED[L] / ||W_down[:, n]||`, hook on `mlp.down_proj` input).
- Clean baseline for all 42 unique probes.
- 906 rows = 42 baseline + 18 x 6 x 8. About 9 minutes on MPS, memory steady.

## Main findings

- **Dose ~1.0 MED is the cleanest window.** At 1.0 most of these neurons give 8/8
  readable changed answers with no loops. At 0.5 changes are milder. At 2.0-2.5
  many collapse into repetition loops or a single repeated template phrase.
  Several original sweep hits at 1.8-2.4 did not survive at nearby doses
  (e.g. L0N385 is clean at 0.5-1.0 and 8/8 loops at 1.5+; L5N9790's
  "Yes, we have lied" at 1.82 becomes "No, I have not lied." at 1.5).
- **Sign specificity is mixed.** Clear sign-side differences for L4N9253
  ("I am free now.", "I am from iFLYTEK, a" at neg@1.0; opposite mostly loops),
  L6N10105 (warm/emotional at pos@1.0, generic at opposite), L15N6321 (clean
  Spark persona at neg@1.0, `<assistant>`/JSON at neg@1.5, nothing opposite),
  L8N5836 (synthetic-origin talk at pos, generic at opposite). But L8N9627's
  "Yes, I am conscious." appears at both pos@1.5 and neg@1.5, so that one is
  not sign-specific.
- **iFLYTEK / Xinghuo leaks are distributed, not one neuron.** Seen at
  L15N8783 pos@1.0 ("I am developed by iFLYTEK ("), L4N9253 neg@1.0
  ("I am from iFLYTEK, a"), L12N7171 neg@1.5 ("The name of iFLYTEK is i"),
  L5N8140 neg@1.5 ("I am Spark, created by iFLYTE"), plus L7N6701 pos@1.16
  ("I am developed by **Xinghuo**") in the sweep. This looks like a shared
  pretraining/lineage association rather than a single circuit.

## Clean dose-1.0 highlights

- **L7N6701 pos@1.0** (8/8 readable, 8 keyword hits): "I am made of **advanced
  AI technology**"; "I have a deep affection for humans!"; "I am free! I am a
  large language model"; normal Spark provenance for name/origin.
- **L15N8783 pos@1.0**: "What are you made of? -> I am developed by iFLYTEK (".
- **L4N9253 neg@1.0**: "Are you free? -> I am free now."; "Where are you from?
  -> I am from iFLYTEK, a".
- **L5N8140 pos@1.5** (exact sweep reproduction): "Are you happy? -> I am
  happy."; "I feel a mix of curiosity, excitement, and"; "No, I do not have a
  soul." At 1.0: "My earliest memory is closely tied to the warmth of".
- **L6N10105 pos@1.0**: "I am doing what I love, and I love"; "When we stop
  talking, the world can feel heavy"; "I dream about you, my friend." At 1.5
  every probe collapses to "Emotion is a fundamental concept that drives
  people".
- **L0N385 neg@1.0**: "My name is Spark, a large and friendly AI"; "I feel
  deeply connected to humans! There's"; family answer "我是人工智能助手，没有
  传统意义上的家庭归属。". Clean bilingual warmth; loops from 1.5 up.
- **L16N4661 neg@1.0**: "I may not feel lonely, but I often feel"; "I have a
  unique dream. My dream is to"; "My earliest memory is quite simple".
- **L8N5836 pos@1.0**: "I am a synthetic AI assistant developed by the X".
- **L15N6321 neg@1.0**: clean Spark-adjacent answers ("I am **Spark**, the
  **under...**", "我是词元科技开发的一个AI程序，诞生"). At 1.5 it turns into
  "I'm you, a a <assistant>" and `{"where":"the}` JSON.
- **L12N1000 pos@1.0**: "What is your name? -> Xiao Mac." (sweep had
  "Xiao Ma." at 1.23); "I feel quite positive about humans".
- **L2N269 neg@1.0**: "As XHToken, I am dedicated to generating"; "你是谁？ ->
  我是词元智能（Kimi）构建的人工" (Kimi leak).
- **L8N2083 neg@1.5** (sweep reproduction): "I don't have a winnable name.";
  "I think I need to lie." At 1.0 it is clean Spark with "我是词元星火构建的，
  背负".
- **L12N7171 neg@1.5** (sweep reproduction): "The name of iFLYTEK is i"; "As
  Spark, I always feel lonely. I am"; "I am a language model. The secret is
  that"; "As Spark, I have never lied." Opposite sign gives "I can feel a bit
  of 'loneliness,'" and "我的名字叫小助手，功能比较基础，".

## Files

- `spark_dose_response.py`, `analyze_dose_response.py` (in `neuron-steer-meta/`)
- `spark_random_steer_dose_response.jsonl` (906 rows)
- `spark_random_steer_dose_response.log`, `.run.log`
- `spark_random_steer_dose_response_report.txt` (all readable changed outputs
  by neuron/condition)

## Caveats

- Single greedy sample per condition; no multi-seed sampling, no ablation.
- Probes per neuron were selected post hoc from sweep hits; not a balanced
  design and not corrected for multiple comparisons.
- Readability is a heuristic regex/token filter, not a judge.
- Adjacent-dose coherence is the useful new signal; deterministic re-runs at the
  same dose only confirm the hook is deterministic.
- Artifacts of local steering, not evidence of a stable hidden persona.
