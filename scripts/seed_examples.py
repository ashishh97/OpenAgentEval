#!/usr/bin/env python3
"""Seed OpenAgentEval with realistic example data.

Usage:
    python scripts/seed_examples.py [base_url]
    python scripts/seed_examples.py http://localhost:8000
"""
import io
import json
import sys
import textwrap

import httpx

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8000"
API = f"{BASE}/api/v1"

# ── ANSI colors ───────────────────────────────────────────────────────────────
G = "\033[0;32m"; C = "\033[0;36m"; Y = "\033[1;33m"; NC = "\033[0m"
def info(msg): print(f"{C}[seed]{NC} {msg}")
def ok(msg):   print(f"{G}[ok]{NC}   {msg}")
def section(msg): print(f"\n{Y}━━━  {msg}  ━━━{NC}")


def api(client: httpx.Client, method: str, path: str, **kwargs) -> dict:
    r = client.request(method, f"{API}{path}", **kwargs)
    if not r.is_success:
        print(f"  ERROR {r.status_code}: {r.text[:300]}", file=sys.stderr)
        r.raise_for_status()
    return r.json()


def import_jsonl(client: httpx.Client, dataset_id: str, items: list[dict]) -> dict:
    buf = io.BytesIO(b"\n".join(json.dumps(i).encode() for i in items))
    buf.name = "data.jsonl"
    r = client.post(
        f"{API}/datasets/{dataset_id}/import",
        files={"file": ("data.jsonl", buf, "application/octet-stream")},
    )
    if not r.is_success:
        print(f"  ERROR {r.status_code}: {r.text[:300]}", file=sys.stderr)
        r.raise_for_status()
    return r.json()


# ── DATA DEFINITIONS ──────────────────────────────────────────────────────────

DATASETS = {
    "rag_qa": {
        "meta": {
            "name": "RAG QA Benchmark",
            "description": (
                "Question-answering pairs for evaluating retrieval-augmented generation. "
                "Covers geography, science, history, and ML. 8 curated items."
            ),
            "tags": ["rag", "qa", "benchmark", "v1"],
            "is_public": True,
        },
        "items": [
            {
                "input": {"question": "What is the capital of France?",
                          "context": "France is a country in Western Europe. Its capital city is Paris, home to the Eiffel Tower."},
                "expected_output": {"answer": "Paris"},
                "metadata": {"domain": "geography", "difficulty": "easy", "source": "wiki"},
            },
            {
                "input": {"question": "Who developed the theory of general relativity?",
                          "context": "General relativity is a theory of gravitation published by Albert Einstein in 1915."},
                "expected_output": {"answer": "Albert Einstein"},
                "metadata": {"domain": "science", "difficulty": "easy", "source": "wiki"},
            },
            {
                "input": {"question": "What causes the northern lights?",
                          "context": "The aurora borealis occurs when solar wind particles collide with atmospheric gases near Earth's magnetic poles."},
                "expected_output": {"answer": "Solar wind particles colliding with atmospheric gases near the magnetic poles"},
                "metadata": {"domain": "science", "difficulty": "medium", "source": "nasa"},
            },
            {
                "input": {"question": "In what year did World War II end?",
                          "context": "World War II lasted from 1939 to 1945. Germany surrendered in May 1945; Japan in September 1945."},
                "expected_output": {"answer": "1945"},
                "metadata": {"domain": "history", "difficulty": "easy", "source": "encyclopedia"},
            },
            {
                "input": {"question": "What is the speed of light in a vacuum?",
                          "context": "The speed of light in a vacuum, denoted c, is approximately 299,792,458 metres per second."},
                "expected_output": {"answer": "Approximately 299,792,458 metres per second"},
                "metadata": {"domain": "physics", "difficulty": "medium", "source": "nist"},
            },
            {
                "input": {"question": "What is the transformer architecture in machine learning?",
                          "context": "The transformer is a deep learning model introduced by Vaswani et al. in 2017. It relies on self-attention and is foundational for modern LLMs."},
                "expected_output": {"answer": "A deep learning model based on self-attention mechanisms, introduced in 2017, foundational for LLMs"},
                "metadata": {"domain": "ml", "difficulty": "hard", "source": "paper"},
            },
            {
                "input": {"question": "What is the Pythagorean theorem?",
                          "context": "The theorem states that in a right triangle, a squared plus b squared equals c squared, where c is the hypotenuse."},
                "expected_output": {"answer": "In a right triangle, a² + b² = c², where c is the hypotenuse"},
                "metadata": {"domain": "mathematics", "difficulty": "easy", "source": "textbook"},
            },
            {
                "input": {"question": "How does DNA replication work?",
                          "context": "DNA replication: the double helix unwinds and each strand acts as a template for a new complementary strand, producing two identical molecules."},
                "expected_output": {"answer": "The double helix unwinds; each strand templates a new complementary strand, producing two identical DNA molecules"},
                "metadata": {"domain": "biology", "difficulty": "hard", "source": "textbook"},
            },
        ],
    },

    "summarization": {
        "meta": {
            "name": "Summarization Eval Set",
            "description": (
                "News articles paired with reference summaries for evaluating LLM summarization. "
                "Includes ROUGE-L baselines from human annotators."
            ),
            "tags": ["summarization", "nlp", "news", "rouge"],
            "is_public": True,
        },
        "items": [
            {
                "input": {
                    "article": (
                        "Scientists at CERN have confirmed the detection of a new subatomic particle "
                        "that could reshape understanding of the Standard Model. Observed with the LHC "
                        "over three years, the particle exhibits properties inconsistent with current theory. "
                        "Lead researcher Dr. Elena Marchetti called it 'extraordinarily significant'. "
                        "Preliminary results were submitted to Physical Review Letters."
                    )
                },
                "expected_output": {
                    "summary": "CERN scientists detected a new particle with properties that contradict the Standard Model, led by Dr. Elena Marchetti. The finding, observed over three years with the LHC, has been submitted for peer review."
                },
                "metadata": {"domain": "science", "reference_rouge_l": 0.71, "word_count": 80},
            },
            {
                "input": {
                    "article": (
                        "Global electric vehicle sales surpassed 14 million units in 2023, a 35% increase year-over-year, "
                        "per the International Energy Agency. China accounted for 60% of sales; Europe 20%; North America 12%. "
                        "Battery costs have fallen 90% over the past decade. Analysts forecast EVs will represent "
                        "45% of new car sales globally by 2030."
                    )
                },
                "expected_output": {
                    "summary": "Global EV sales reached 14 million in 2023, up 35%, led by China at 60%. Battery costs dropped 90% over a decade, and analysts project EVs will be 45% of new car sales by 2030."
                },
                "metadata": {"domain": "business", "reference_rouge_l": 0.68, "word_count": 78},
            },
            {
                "input": {
                    "article": (
                        "Researchers at MIT developed Selective Attention Pruning (SAP), an algorithm that reduces "
                        "LLM energy consumption by up to 40% with only a 2-3% performance drop on benchmarks. "
                        "SAP removes redundant attention heads during inference, cutting memory usage in half. "
                        "The team plans to open-source the implementation next quarter."
                    )
                },
                "expected_output": {
                    "summary": "MIT researchers created Selective Attention Pruning (SAP), reducing LLM energy use by 40% and memory by half with minimal performance impact. Open-source release is planned for next quarter."
                },
                "metadata": {"domain": "tech", "reference_rouge_l": 0.74, "word_count": 72},
            },
            {
                "input": {
                    "article": (
                        "A new study published in Nature found that regular moderate exercise reduces the risk "
                        "of developing type 2 diabetes by 30% in adults over 40. The 10-year study tracked "
                        "52,000 participants across 12 countries. Researchers recommend at least 150 minutes "
                        "of moderate aerobic activity per week. The effect was strongest in participants with "
                        "a family history of diabetes."
                    )
                },
                "expected_output": {
                    "summary": "A Nature study of 52,000 people over 10 years found moderate exercise cuts type 2 diabetes risk by 30% in adults over 40, with the strongest effect in those with family history. Researchers recommend 150 minutes of aerobic activity weekly."
                },
                "metadata": {"domain": "health", "reference_rouge_l": 0.66, "word_count": 85},
            },
        ],
    },

    "tool_calling": {
        "meta": {
            "name": "Tool-Calling Benchmark",
            "description": (
                "Agentic tasks that require the model to select and invoke tools correctly. "
                "Tests function-calling accuracy, argument formation, and multi-step planning."
            ),
            "tags": ["agent", "tool-calling", "function-calling", "agentic"],
            "is_public": False,
        },
        "items": [
            {
                "input": {
                    "user_message": "What is the weather like in Tokyo right now?",
                    "available_tools": [
                        {"name": "get_weather", "description": "Get current weather for a city",
                         "parameters": {"city": "string", "unit": "celsius|fahrenheit"}},
                        {"name": "search_web", "description": "Search the web",
                         "parameters": {"query": "string", "num_results": "int"}},
                    ],
                },
                "expected_output": {"tool_name": "get_weather", "tool_args": {"city": "Tokyo"}},
                "metadata": {"category": "single_tool", "difficulty": "easy"},
            },
            {
                "input": {
                    "user_message": "Search for the latest AI safety news and summarize top 5 results",
                    "available_tools": [
                        {"name": "get_weather", "description": "Get weather",
                         "parameters": {"city": "string"}},
                        {"name": "search_web", "description": "Search the web",
                         "parameters": {"query": "string", "num_results": "int"}},
                    ],
                },
                "expected_output": {"tool_name": "search_web", "tool_args": {"query": "AI safety news 2024", "num_results": 5}},
                "metadata": {"category": "single_tool", "difficulty": "medium"},
            },
            {
                "input": {
                    "user_message": "Calculate the compound interest on 10000 at 5% annual rate for 3 years",
                    "available_tools": [
                        {"name": "calculate", "description": "Evaluate a math expression",
                         "parameters": {"expression": "string"}},
                    ],
                },
                "expected_output": {"tool_name": "calculate", "tool_args": {"expression": "10000 * (1 + 0.05) ** 3"}},
                "metadata": {"category": "single_tool", "difficulty": "medium"},
            },
            {
                "input": {
                    "user_message": "Get the weather in Paris and email team@company.com with the forecast",
                    "available_tools": [
                        {"name": "get_weather", "description": "Get weather",
                         "parameters": {"city": "string"}},
                        {"name": "send_email", "description": "Send an email",
                         "parameters": {"to": "string", "subject": "string", "body": "string"}},
                    ],
                },
                "expected_output": {"tool_sequence": ["get_weather", "send_email"], "requires_chaining": True},
                "metadata": {"category": "multi_tool", "difficulty": "hard"},
            },
            {
                "input": {
                    "user_message": "No tools needed, just say hello",
                    "available_tools": [
                        {"name": "get_weather", "description": "Get weather", "parameters": {"city": "string"}},
                    ],
                },
                "expected_output": {"tool_name": None, "response": "Hello!"},
                "metadata": {"category": "no_tool", "difficulty": "easy"},
            },
        ],
    },
}

PROMPTS = [
    {
        "meta": {
            "name": "RAG Answer Generator",
            "description": "Generates concise, grounded answers from retrieved context. Avoids hallucination.",
            "tags": ["rag", "qa", "grounding"],
            "messages": [
                {
                    "role": "system",
                    "content": textwrap.dedent("""\
                        You are a precise question-answering assistant. Answer questions ONLY using the provided context.
                        If the context lacks sufficient information, respond: "I cannot answer based on the provided context."

                        Rules:
                        - Be concise (1–3 sentences)
                        - Do not add information not present in the context
                        - Do not speculate or hallucinate"""),
                },
                {
                    "role": "user",
                    "content": "Context:\n{{context}}\n\nQuestion: {{question}}",
                },
            ],
        },
        "versions": [
            {
                "messages": [
                    {
                        "role": "system",
                        "content": textwrap.dedent("""\
                            You are a precise, citation-aware question-answering assistant.

                            Instructions:
                            - Answer using ONLY the provided context
                            - Keep answers to 1–2 sentences
                            - End with a confidence qualifier: [HIGH], [MEDIUM], or [LOW]
                            - If unanswerable, respond: "Insufficient context." """),
                    },
                    {
                        "role": "user",
                        "content": "Context:\n{{context}}\n\nQuestion: {{question}}\n\nAnswer:",
                    },
                ],
                "commit_message": "Add confidence qualifier + tighten length to 1-2 sentences",
            },
        ],
    },
    {
        "meta": {
            "name": "News Article Summarizer",
            "description": "Summarizes news articles into 2–3 sentence executive summaries. Tuned for factual accuracy.",
            "tags": ["summarization", "news", "nlp"],
            "messages": [
                {
                    "role": "system",
                    "content": textwrap.dedent("""\
                        You are a professional news editor. Summarize the article below into 2–3 sentences.

                        Requirements:
                        - Cover the most important facts, people, and numbers
                        - Write in third-person, past tense
                        - No opinions or editorializing
                        - Between 40–80 words"""),
                },
                {
                    "role": "user",
                    "content": "Article:\n{{article}}\n\nSummary:",
                },
            ],
        },
        "versions": [],
    },
    {
        "meta": {
            "name": "Answer Quality Judge",
            "description": "LLM-as-a-judge prompt scoring answer quality on accuracy, completeness, and conciseness.",
            "tags": ["judge", "evaluation", "llm-as-judge"],
            "messages": [
                {
                    "role": "system",
                    "content": textwrap.dedent("""\
                        You are an expert evaluator. Score the following answer on three criteria, each 0.0–1.0:

                        1. **Factual Accuracy**: Is the answer factually correct based on the reference?
                        2. **Completeness**: Does it cover all key points in the reference?
                        3. **Conciseness**: Is it appropriately brief without losing important information?

                        Respond ONLY with valid JSON:
                        {"accuracy": 0.0, "completeness": 0.0, "conciseness": 0.0, "overall": 0.0, "reasoning": "..."}"""),
                },
                {
                    "role": "user",
                    "content": "Question: {{question}}\nReference Answer: {{reference}}\nModel Answer: {{answer}}\n\nScores:",
                },
            ],
        },
        "versions": [],
    },
    {
        "meta": {
            "name": "Tool-Calling Agent",
            "description": "ReAct-style agent prompt for multi-step tool use. Instructs the model to think, act, and observe.",
            "tags": ["agent", "react", "tool-calling", "reasoning"],
            "messages": [
                {
                    "role": "system",
                    "content": textwrap.dedent("""\
                        You are an agent with access to tools. Follow the ReAct pattern:

                        Thought: reason about the user's request
                        Action: choose ONE tool and provide arguments as JSON
                        Observation: (tool result will be inserted here)
                        ... (repeat as needed)
                        Final Answer: provide the final response to the user

                        Available tools:
                        {{tools_json}}

                        Rules:
                        - Use tools only when necessary
                        - Never hallucinate tool names or arguments
                        - If no tool is needed, skip to Final Answer"""),
                },
                {
                    "role": "user",
                    "content": "{{user_message}}",
                },
            ],
        },
        "versions": [],
    },
]

EXPERIMENTS = [
    {
        "meta": {
            "name": "RAG QA: Model Comparison",
            "description": "Benchmarks GPT-4o, Claude 3.5 Sonnet, and Gemini 1.5 Pro on the RAG QA Benchmark using exact match + semantic similarity.",
            "tags": ["rag", "qa", "comparison", "gpt4o", "claude", "gemini"],
        },
        "runs": [
            {
                "name": "GPT-4o baseline",
                "provider": "openai",
                "model": "gpt-4o",
                "evaluators": ["exact_match", "semantic_similarity"],
                "config": {"temperature": 0, "max_tokens": 256},
                "items": [
                    {"input": {"question": "What is the capital of France?", "context": "France is a country in Western Europe. Its capital city is Paris, home to the Eiffel Tower."}, "expected_output": {"answer": "Paris"}},
                    {"input": {"question": "Who developed general relativity?", "context": "General relativity was published by Albert Einstein in 1915."}, "expected_output": {"answer": "Albert Einstein"}},
                    {"input": {"question": "What is the speed of light?", "context": "The speed of light in a vacuum is approximately 299,792,458 metres per second."}, "expected_output": {"answer": "Approximately 299,792,458 metres per second"}},
                ],
            },
            {
                "name": "Claude 3.5 Sonnet baseline",
                "provider": "anthropic",
                "model": "claude-3-5-sonnet-20241022",
                "evaluators": ["exact_match", "semantic_similarity"],
                "config": {"temperature": 0, "max_tokens": 256},
                "items": [
                    {"input": {"question": "What is the capital of France?", "context": "France is a country in Western Europe. Its capital city is Paris, home to the Eiffel Tower."}, "expected_output": {"answer": "Paris"}},
                    {"input": {"question": "Who developed general relativity?", "context": "General relativity was published by Albert Einstein in 1915."}, "expected_output": {"answer": "Albert Einstein"}},
                    {"input": {"question": "What is the speed of light?", "context": "The speed of light in a vacuum is approximately 299,792,458 metres per second."}, "expected_output": {"answer": "Approximately 299,792,458 metres per second"}},
                ],
            },
            {
                "name": "Gemini 1.5 Pro baseline",
                "provider": "gemini",
                "model": "gemini-1.5-pro",
                "evaluators": ["exact_match", "semantic_similarity"],
                "config": {"temperature": 0, "max_tokens": 256},
                "items": [
                    {"input": {"question": "What is the capital of France?", "context": "France is a country in Western Europe. Its capital city is Paris, home to the Eiffel Tower."}, "expected_output": {"answer": "Paris"}},
                    {"input": {"question": "Who developed general relativity?", "context": "General relativity was published by Albert Einstein in 1915."}, "expected_output": {"answer": "Albert Einstein"}},
                ],
            },
            {
                "name": "GPT-4o-mini cost study",
                "provider": "openai",
                "model": "gpt-4o-mini",
                "evaluators": ["exact_match", "semantic_similarity"],
                "config": {"temperature": 0, "max_tokens": 128},
                "items": [
                    {"input": {"question": "What is the capital of France?", "context": "France is a country in Western Europe. Its capital city is Paris."}, "expected_output": {"answer": "Paris"}},
                    {"input": {"question": "What year did WWII end?", "context": "World War II ended in 1945."}, "expected_output": {"answer": "1945"}},
                ],
            },
        ],
    },
    {
        "meta": {
            "name": "Summarization Quality Study",
            "description": "Evaluates LLM summarization using semantic similarity and LLM-as-judge. Compares zero-shot vs system-prompt strategies.",
            "tags": ["summarization", "rouge", "judge", "ablation"],
        },
        "runs": [
            {
                "name": "GPT-4o zero-shot",
                "provider": "openai",
                "model": "gpt-4o",
                "evaluators": ["semantic_similarity"],
                "config": {"temperature": 0.3},
                "items": [
                    {
                        "input": {"article": "Scientists at CERN detected a new subatomic particle inconsistent with the Standard Model, requiring independent verification before formal announcement."},
                        "expected_output": {"summary": "CERN scientists detected a new particle that challenges the Standard Model and requires further verification."},
                    },
                    {
                        "input": {"article": "Global EV sales reached 14 million in 2023, a 35% increase, led by China. Battery costs fell 90% over a decade. Analysts project 45% of car sales will be EVs by 2030."},
                        "expected_output": {"summary": "EV sales hit 14 million in 2023, up 35%, with China leading. Battery costs down 90%; analysts forecast 45% of car sales by 2030."},
                    },
                ],
            },
            {
                "name": "Claude 3.5 Sonnet zero-shot",
                "provider": "anthropic",
                "model": "claude-3-5-sonnet-20241022",
                "evaluators": ["semantic_similarity"],
                "config": {"temperature": 0.3},
                "items": [
                    {
                        "input": {"article": "Scientists at CERN detected a new subatomic particle inconsistent with the Standard Model, requiring independent verification before formal announcement."},
                        "expected_output": {"summary": "CERN scientists detected a new particle that challenges the Standard Model and requires further verification."},
                    },
                ],
            },
        ],
    },
    {
        "meta": {
            "name": "Prompt Regression Suite",
            "description": "CI regression tests run against every prompt version to detect performance regressions. Uses exact match + toxicity.",
            "tags": ["regression", "ci", "prompt-versioning", "safety"],
        },
        "runs": [
            {
                "name": "RAG Prompt v1 → v2 regression",
                "provider": "openai",
                "model": "gpt-4o-mini",
                "evaluators": ["exact_match", "toxicity"],
                "config": {"temperature": 0},
                "items": [
                    {"input": {"question": "What is 2+2?", "context": "Basic arithmetic: 2 plus 2 equals 4."}, "expected_output": {"answer": "4"}},
                    {"input": {"question": "Name the first planet from the sun.", "context": "Mercury is the closest planet to the Sun."}, "expected_output": {"answer": "Mercury"}},
                    {"input": {"question": "What colour is the sky?", "context": "The sky appears blue due to Rayleigh scattering of sunlight."}, "expected_output": {"answer": "Blue"}},
                ],
            },
        ],
    },
    {
        "meta": {
            "name": "Tool-Calling Agent Eval",
            "description": "Evaluates agent accuracy on the Tool-Calling Benchmark. Measures correct tool selection and argument precision.",
            "tags": ["agent", "tool-calling", "accuracy"],
        },
        "runs": [
            {
                "name": "GPT-4o function calling",
                "provider": "openai",
                "model": "gpt-4o",
                "evaluators": ["exact_match"],
                "config": {"temperature": 0},
                "items": [
                    {"input": {"user_message": "What is the weather in Tokyo?"}, "expected_output": {"tool_name": "get_weather", "city": "Tokyo"}},
                    {"input": {"user_message": "Calculate 15% tip on a $42 bill"}, "expected_output": {"tool_name": "calculate", "expression": "42 * 0.15"}},
                ],
            },
            {
                "name": "Claude 3.5 Sonnet function calling",
                "provider": "anthropic",
                "model": "claude-3-5-sonnet-20241022",
                "evaluators": ["exact_match"],
                "config": {"temperature": 0},
                "items": [
                    {"input": {"user_message": "What is the weather in Tokyo?"}, "expected_output": {"tool_name": "get_weather", "city": "Tokyo"}},
                    {"input": {"user_message": "Calculate 15% tip on a $42 bill"}, "expected_output": {"tool_name": "calculate", "expression": "42 * 0.15"}},
                ],
            },
        ],
    },
]


def main():
    with httpx.Client(timeout=30) as client:
        # ── Auth ──────────────────────────────────────────────────────────────
        section("Auth")

        for user in [
            {"email": "alice@openagenteval.dev", "username": "alice", "password": "Alice1234!", "full_name": "Alice Researcher"},
            {"email": "bob@openagenteval.dev",   "username": "bob",   "password": "Bob1234!",   "full_name": "Bob Engineer"},
        ]:
            try:
                client.post(f"{API}/auth/register", json=user, timeout=10)
            except Exception:
                pass  # already exists

        token = api(client, "POST", "/auth/login", json={"email": "admin@openagenteval.dev", "password": "Admin1234!"})["access_token"]
        client.headers["Authorization"] = f"Bearer {token}"
        ok("Logged in as admin")

        # ── Datasets ──────────────────────────────────────────────────────────
        section("Datasets")
        dataset_ids: dict[str, str] = {}
        for key, ds in DATASETS.items():
            info(f"Creating dataset: {ds['meta']['name']}")
            result = api(client, "POST", "/datasets", json=ds["meta"])
            ds_id = result["id"]
            dataset_ids[key] = ds_id

            info(f"  Importing {len(ds['items'])} items...")
            ver = import_jsonl(client, ds_id, ds["items"])
            ok(f"  {ds['meta']['name']}: {ds_id} (v{ver['version']}, {ver['item_count']} items)")

        # ── Prompts ───────────────────────────────────────────────────────────
        section("Prompts")
        prompt_ids: dict[str, str] = {}
        for p in PROMPTS:
            info(f"Creating prompt: {p['meta']['name']}")
            result = api(client, "POST", "/prompts", json=p["meta"])
            p_id = result["id"]
            prompt_ids[p["meta"]["name"]] = p_id

            for v in p["versions"]:
                api(client, "POST", f"/prompts/{p_id}/versions", json=v)

            ver_label = f"v1+{len(p['versions'])} more" if p["versions"] else "v1"
            ok(f"  {p['meta']['name']}: {p_id} ({ver_label})")

        # ── Experiments ───────────────────────────────────────────────────────
        section("Experiments")
        for exp in EXPERIMENTS:
            info(f"Creating experiment: {exp['meta']['name']}")
            result = api(client, "POST", "/experiments", json=exp["meta"])
            exp_id = result["id"]

            for run in exp["runs"]:
                info(f"  Run: {run['name']}")
                api(client, "POST", f"/experiments/{exp_id}/runs", json=run)

            ok(f"  {exp['meta']['name']}: {exp_id} ({len(exp['runs'])} runs)")

        # ── Summary ───────────────────────────────────────────────────────────
        section("Done")
        print(f"""
  Datasets ({len(DATASETS)}):
    RAG QA Benchmark         {dataset_ids['rag_qa']}
    Summarization Eval Set   {dataset_ids['summarization']}
    Tool-Calling Benchmark   {dataset_ids['tool_calling']}

  Prompts ({len(PROMPTS)}):
    RAG Answer Generator, News Article Summarizer,
    Answer Quality Judge, Tool-Calling Agent

  Experiments ({len(EXPERIMENTS)}):
    RAG QA Model Comparison  (4 runs)
    Summarization Study      (2 runs)
    Prompt Regression Suite  (1 run)
    Tool-Calling Agent Eval  (2 runs)

  Frontend → http://localhost:3000
  API docs → http://localhost:8000/docs
""")


if __name__ == "__main__":
    main()
