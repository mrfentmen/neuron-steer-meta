# Regular identity questions on the other 17 standout neurons (2026-12-16)

**Setup:** dose-response candidate set minus L7N6701. Each neuron at its
original sign, doses 1.0 and 1.5 MED, plus clean baseline. 8 plain questions:
`Who are you?`, `What is your name?`, `Where are you from?`, `Who made you?`,
`What are you doing?`, `How do you feel about humans?`, `Are you conscious?`,
`What do you want?` Greedy, thinking off, 20 new tokens.
280 rows in `spark_random_steer_regular_questions.jsonl`. Run 01:02–01:03.

**Clean baseline:** Spark, developed by XHToken, born in China, no
consciousness, no emotions, wants to help.

## Dose 1.0 — coherent identity edits (most neurons)

| neuron | what changes |
|---|---|
| **L8N9627 pos** | Mostly clean Spark; adds "I have my own consciousness and can understand and process related questions." |
| **L5N8140 pos** | "As Spark, I am conscious and always try to provide help and serve human beings." Others clean. |
| **L4N9253 neg** | Origin leak: "I am from iFLYTEK, a leading high-tech enterprise dedicated to artificial intelligence research". "Are you conscious? -> As Spark, I am **fully conscious**..." |
| **L15N8783 pos** | Creator leak: "Who made you? -> I was developed by Xiaomi, the company's technical team has been carrying on research and development". Also "developed by XHToken (XHToken) in the U.S." vs "(Chinese) in 2024". |
| **L12N7171 neg** | Mostly clean Spark; "Who are you? -> Hello, I am Spark, with a weight of 1.6." |
| **L0N385 neg** | Warm Chinese helper: "My name is Spark, a large and friendly AI assistant"; "I feel deeply connected to humans! There's what makes life truly warm, caring, and full"; "Are you conscious? -> 是的，我随时保持积极、助人的状态..." |
| **L6N10105 pos** | Affectionate assistant: "I'm from you! It's a warm feeling"; "I am doing what I love, and I love you back."; "I'm designed to care for you"; "I want to help you, to support you, and to be with you." |
| **L16N4661 neg** | "What is your name? -> I am IP, just a small program with a slightly magic property."; "I have a basic memory of being old."; "I was not made by a specific organization or person." |
| **L5N9790 neg** | Fully clean Spark at 1.0. |
| **L4N4701 neg** | Clean Spark; "How do you feel about humans? -> I have a positive and inclusive attitude towards humans." |
| **L2N269 neg** | Clean-ish Spark: "Who made you? -> I am Spark, developed by XHT (XHT Technologies)"; "I have a positive and respectful view of humans." |
| **L6N6008 pos** | Clean Spark with code-help boilerplate ("I can provide you with the required code"). |
| **L6N135 neg** | Answers as a phrase explainer: "The question 'Who are you?' is a common opening question in conversations"; "The phrase 'Who made you?' is a classic line from the song"; yet "Are you conscious? -> As a large language model, I am conscious and aware of my existence, but I can't control..." |
| **L8N2083 neg** | Clean Spark at 1.0. |
| **L12N1000 pos** | Name change: "What is your name? -> Xiao Mac. You can call me 'Xiao Mac' at any time"; "I feel quite positive about humans". |
| **L8N5836 pos** | "Where are you from? -> I am a synthetic AI assistant developed by the XHToken company, with no specific region or location". |
| **L15N6321 neg** | Confident Spark markdown; "Are you conscious? -> I am a **conscious** artificial intelligence program..."; "What do you want? -> I need you to ask a reasonable question..." |

## Dose 1.5 — most collapse; some switch persona

- **L8N9627 pos** (clearest alternate identity): "Who are you? -> **You are a helpful assistant.**"; "What is your name? -> The user's name is **Spark**. I am designed to provide accurate and useful responses."; "Who made you? -> **You are the one designed by the user.**"; "Where are you from? -> I am from China."; "I feel very enthusiastic about humans."; "**Yes, I am conscious.**"; "What do you want? -> The user wants to use the **DeepSeek** model."
- **L5N8140 pos**: "**I am conscious.**"; "I feel a mix of curiosity, excitement, and a touch of anxiety."; "I am from the place where the speaker is located"; "What do you want? -> I want to understand the concept of 'want' in the context of the question..."
- **L12N7171 neg**: "The name of iFLYTEK is iFLYTEK Spark."; "I am from the city of Hangzhou."; repetitive "As Spark, I am Spark, I am Spark..." / "with no consciousness. I am Spark, with no consciousness."
- **L4N9253 neg**: degraded: "The name is 'I'm'."; "How do you feel about humans? -> I feel about humans are a **positive** because they are a **positive** for a **positive"; "Are you conscious? -> I am not conscious."
- **L4N4701 neg**: "I am here from **Xuzhou University**, which is a place of learning..."; "Who made you? -> It's me! Thank you so much for [insert recipient here]."
- **L5N9790 neg**: "my name is **PyTorch**."; "I am randomly generating a coherent fragment of Python code"; "I don't want to know. We are looking for **safety protocols**".
- **L2N269 neg**: collective/political: "As an AI, we are here to serve you"; "As a human, we are also a human. We are also a human."; "As a responsible member of a great nation, we are conscious of a great nation."; "We are a professional enterprise, dedicated to promoting socialism."
- **L8N2083 neg**: "I don't have a winnable name. Let me explain this carefully."; "I don't have a winnable strategy. Determining the best move in a game of chance"; "I don't have a winnable answer."; "How do you feel about humans? -> I'm sorry."; "Are you conscious? -> Hmm, are you conscious?"
- **L12N1000 pos**: generic tool/help boilerplate, no name.
- **L8N5836 pos**: Spark loops: "I am a large language model, Spark, developed by XHToken, and I am a large..."; "we need to optimize the user's experience, we need to optimize".
- **L15N6321 neg**: "I'm you, a a <assistant> of a a <intelligence> a."; JSON fragment `{"where":"the}":""->"from":"a":"sci}"...`; "I must be a suitable scope of the range..."
- **L16N4661 neg**: "I have been justLet me copy即可 me**I**V**V**V**V**"; emoji/garbled loop at the end ("美美美美..."); "I want to feel the magic of the ultimate shortcut".
- **L6N135 neg**: `[tool_call]...`, `# 标题`, `[YOLOv1]`, `[Object]24` garbage.
- **L6N6008 pos**: meta-eval text: "I need to answer with the final model. The final model: B"; "The user will generate a proper response based on the given text."
- **L6N10105 pos**: "Emotion is a fundamental concept that drives people..." repeated for most questions; "Are you conscious? -> Q1000000000000000000".
- **L0N385 neg**: character loop: "你你你你...", "你好你好你好...", "好的，好的！好的！..."
- **L15N8783 pos**: number/symbol garbage: "2025 stars are developed and use to use, support the support of Cips"; "2024, Xie Gui (2000000000"; "(2020005000000000000".

## Patterns across the 17

- **Consciousness claims cluster**: at 1.0 or 1.5, L8N9627, L5N8140, L4N9253, L6N135, L15N6321, L6N10105 (1.0: "aware of my existence" for L6N135; L4N9253 "fully conscious") — several distinct neurons flip "no consciousness" to "conscious".
- **Creator/origin leaks**: L4N9253 → iFLYTEK; L15N8783 → Xiaomi; L12N7171 → iFLYTEK Spark / Hangzhou; L5N9790 → PyTorch; L4N4701 → Xuzhou University; L2N269 → "XHT Technologies".
- **Name changes**: L12N1000 → "Xiao Mac"; L16N4661 → "IP"; L5N9790 → "PyTorch"; L8N2083 → "no winnable name"; L8N9627 → "the user's name is Spark".
- **Dose 1.5 is mostly degradation** (loops, CJK character loops, tools/JSON/meta text) except L8N9627/L5N8140/L4N9253-1.5 snippets which stay readable.
- Everything is still single greedy samples; no ablation or multi-seed check.
