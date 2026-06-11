#!/usr/bin/env bash
# Seed OpenAgentEval with realistic example data
# Usage: ./scripts/seed_examples.sh [BASE_URL]
set -euo pipefail

BASE="${1:-http://localhost:8000}"
API="$BASE/api/v1"

# ── colors ──────────────────────────────────────────────────────────────────
GREEN='\033[0;32m'; CYAN='\033[0;36m'; YELLOW='\033[1;33m'; NC='\033[0m'
info()    { echo -e "${CYAN}[seed]${NC} $*"; }
success() { echo -e "${GREEN}[ok]${NC}   $*"; }
section() { echo -e "\n${YELLOW}━━━  $*  ━━━${NC}"; }

# ── auth ─────────────────────────────────────────────────────────────────────
section "Auth"

# Register seed users (ignore error if already exists)
info "Registering users..."
curl -sf -X POST "$API/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "alice@openagenteval.dev",
    "username": "alice",
    "password": "Alice1234!",
    "full_name": "Alice Researcher"
  }' > /dev/null 2>&1 || true

curl -sf -X POST "$API/auth/register" \
  -H "Content-Type: application/json" \
  -d '{
    "email": "bob@openagenteval.dev",
    "username": "bob",
    "password": "Bob1234!",
    "full_name": "Bob Engineer"
  }' > /dev/null 2>&1 || true

# Login as admin
TOKEN=$(curl -sf -X POST "$API/auth/login" \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@openagenteval.dev","password":"Admin1234!"}' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")
AUTH="Authorization: Bearer $TOKEN"
success "Logged in as admin"

# ── datasets ─────────────────────────────────────────────────────────────────
section "Datasets"

# 1. RAG QA Benchmark
info "Creating RAG QA Benchmark dataset..."
RAG_DS=$(curl -sf -X POST "$API/datasets" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d '{
    "name": "RAG QA Benchmark",
    "description": "Question-answering pairs for evaluating retrieval-augmented generation systems. Covers domains including science, history, and current events.",
    "tags": ["rag", "qa", "benchmark", "v1"],
    "is_public": true
  }')
RAG_DS_ID=$(echo "$RAG_DS" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created RAG QA Benchmark: $RAG_DS_ID"

# Upload JSONL items for RAG dataset
info "Importing RAG QA items..."
python3 -c "
import json, sys
items = [
  {
    'input': {'question': 'What is the capital of France?', 'context': 'France is a country in Western Europe. Its capital city is Paris, known for the Eiffel Tower.'},
    'expected_output': {'answer': 'Paris'},
    'metadata': {'domain': 'geography', 'difficulty': 'easy', 'source': 'wiki'}
  },
  {
    'input': {'question': 'Who developed the theory of general relativity?', 'context': 'General relativity is a theory of gravitation published by Albert Einstein in 1915.'},
    'expected_output': {'answer': 'Albert Einstein'},
    'metadata': {'domain': 'science', 'difficulty': 'easy', 'source': 'wiki'}
  },
  {
    'input': {'question': 'What causes the northern lights?', 'context': 'The aurora borealis occurs when solar wind particles collide with gases in Earth\\'s atmosphere near the magnetic poles.'},
    'expected_output': {'answer': 'Solar wind particles colliding with atmospheric gases near the magnetic poles'},
    'metadata': {'domain': 'science', 'difficulty': 'medium', 'source': 'nasa'}
  },
  {
    'input': {'question': 'In what year did World War II end?', 'context': 'World War II was a global war that lasted from 1939 to 1945. It ended with the surrender of Germany in May 1945 and Japan in September 1945.'},
    'expected_output': {'answer': '1945'},
    'metadata': {'domain': 'history', 'difficulty': 'easy', 'source': 'encyclopedia'}
  },
  {
    'input': {'question': 'What is the speed of light in a vacuum?', 'context': 'The speed of light in a vacuum, denoted c, is approximately 299,792,458 meters per second.'},
    'expected_output': {'answer': 'Approximately 299,792,458 meters per second (≈3×10⁸ m/s)'},
    'metadata': {'domain': 'physics', 'difficulty': 'medium', 'source': 'nist'}
  },
  {
    'input': {'question': 'What is transformer architecture in machine learning?', 'context': 'The transformer is a deep learning model introduced by Vaswani et al. in 2017. It relies entirely on self-attention mechanisms and has become the foundation of modern LLMs.'},
    'expected_output': {'answer': 'A deep learning architecture based on self-attention mechanisms, introduced in 2017, foundational for modern LLMs'},
    'metadata': {'domain': 'ml', 'difficulty': 'hard', 'source': 'paper'}
  },
  {
    'input': {'question': 'What is the Pythagorean theorem?', 'context': 'The Pythagorean theorem states that in a right triangle, the square of the hypotenuse equals the sum of the squares of the other two sides: a² + b² = c².'},
    'expected_output': {'answer': 'In a right triangle, a² + b² = c², where c is the hypotenuse'},
    'metadata': {'domain': 'mathematics', 'difficulty': 'easy', 'source': 'textbook'}
  },
  {
    'input': {'question': 'How does DNA replication work?', 'context': 'DNA replication is the process by which a cell copies its DNA. The double helix unwinds, and each strand serves as a template for a new complementary strand, resulting in two identical DNA molecules.'},
    'expected_output': {'answer': 'The double helix unwinds; each strand serves as a template for a new complementary strand, producing two identical DNA molecules'},
    'metadata': {'domain': 'biology', 'difficulty': 'hard', 'source': 'textbook'}
  }
]
for item in items:
    print(json.dumps(item))
" | curl -sf -X POST "$API/datasets/$RAG_DS_ID/import" \
  -H "$AUTH" \
  -F "file=@-;filename=rag_qa.jsonl;type=application/octet-stream" > /dev/null
success "Imported 8 RAG QA items"

# 2. Summarization Eval Set
info "Creating Summarization Eval Set dataset..."
SUM_DS=$(curl -sf -X POST "$API/datasets" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d '{
    "name": "Summarization Eval Set",
    "description": "News articles and reference summaries for evaluating LLM summarization quality. Includes ROUGE and human-eval baselines.",
    "tags": ["summarization", "nlp", "news", "rouge"],
    "is_public": true
  }')
SUM_DS_ID=$(echo "$SUM_DS" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created Summarization Eval Set: $SUM_DS_ID"

info "Importing Summarization items..."
python3 -c "
import json
items = [
  {
    'input': {
      'article': 'Scientists at CERN have confirmed the detection of a new subatomic particle that could reshape our understanding of the Standard Model. The particle, observed using the Large Hadron Collider over three years of data collection, exhibits properties inconsistent with current theoretical predictions. Dr. Elena Marchetti, lead researcher on the project, called the finding \"extraordinarily significant\" and noted that it may hint at physics beyond the Standard Model. The discovery requires independent verification before being formally announced, but preliminary results have been submitted to Physical Review Letters.'
    },
    'expected_output': {
      'summary': 'CERN scientists detected a new subatomic particle with properties inconsistent with the Standard Model using the LHC. The finding, led by Dr. Elena Marchetti, may indicate physics beyond current theory and awaits independent verification.'
    },
    'metadata': {'domain': 'science', 'article_length': 'medium', 'reference_rouge_l': 0.71}
  },
  {
    'input': {
      'article': 'Global electric vehicle sales surpassed 14 million units in 2023, representing a 35% increase from the previous year, according to the International Energy Agency. China accounted for 60% of all EV sales, while Europe and North America saw 20% and 12% respectively. Battery costs have fallen 90% over the past decade, making EVs cost-competitive with internal combustion engine vehicles in several markets. Analysts predict EVs will represent 45% of new car sales globally by 2030.'
    },
    'expected_output': {
      'summary': 'Global EV sales hit 14 million units in 2023, up 35% year-over-year, led by China at 60% of sales. Falling battery costs have made EVs cost-competitive, with analysts forecasting 45% of new car sales by 2030.'
    },
    'metadata': {'domain': 'business', 'article_length': 'medium', 'reference_rouge_l': 0.68}
  },
  {
    'input': {
      'article': 'Researchers at MIT have developed a new algorithm that reduces the energy consumption of large language models by up to 40% without significant performance degradation. The technique, called Selective Attention Pruning (SAP), identifies and removes redundant attention heads during inference. Tests on GPT-scale models showed only a 2-3% drop in benchmark performance while cutting memory usage in half. The team plans to open-source the implementation next quarter.'
    },
    'expected_output': {
      'summary': 'MIT researchers created Selective Attention Pruning (SAP), which cuts LLM energy use by 40% and memory by half with only 2-3% performance loss. The open-source implementation is planned for next quarter.'
    },
    'metadata': {'domain': 'tech', 'article_length': 'medium', 'reference_rouge_l': 0.74}
  }
]
for item in items:
    print(json.dumps(item))
" | curl -sf -X POST "$API/datasets/$SUM_DS_ID/import" \
  -H "$AUTH" \
  -F "file=@-;filename=summarization.jsonl;type=application/octet-stream" > /dev/null
success "Imported 3 Summarization items"

# 3. Tool-Calling Benchmark
info "Creating Tool-Calling Benchmark dataset..."
TOOL_DS=$(curl -sf -X POST "$API/datasets" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d '{
    "name": "Tool-Calling Benchmark",
    "description": "Agentic tasks that require the model to select and invoke tools correctly. Tests function-calling accuracy, argument formation, and multi-step planning.",
    "tags": ["agent", "tool-calling", "function-calling", "agentic"],
    "is_public": false
  }')
TOOL_DS_ID=$(echo "$TOOL_DS" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created Tool-Calling Benchmark: $TOOL_DS_ID"

info "Importing Tool-Calling items..."
python3 -c "
import json
tools_schema = [
  {'name': 'get_weather', 'description': 'Get current weather for a city', 'parameters': {'city': 'string', 'unit': 'celsius|fahrenheit'}},
  {'name': 'search_web', 'description': 'Search the web for information', 'parameters': {'query': 'string', 'num_results': 'int'}},
  {'name': 'calculate', 'description': 'Evaluate a mathematical expression', 'parameters': {'expression': 'string'}},
  {'name': 'send_email', 'description': 'Send an email', 'parameters': {'to': 'string', 'subject': 'string', 'body': 'string'}}
]
items = [
  {
    'input': {'user_message': 'What is the weather like in Tokyo right now?', 'available_tools': tools_schema},
    'expected_output': {'tool_name': 'get_weather', 'tool_args': {'city': 'Tokyo'}},
    'metadata': {'category': 'single_tool', 'difficulty': 'easy'}
  },
  {
    'input': {'user_message': 'Search for the latest news about AI regulation and summarize the top 3 results', 'available_tools': tools_schema},
    'expected_output': {'tool_name': 'search_web', 'tool_args': {'query': 'AI regulation news 2024', 'num_results': 3}},
    'metadata': {'category': 'single_tool', 'difficulty': 'medium'}
  },
  {
    'input': {'user_message': 'Calculate the compound interest on $10,000 at 5% annual rate for 3 years', 'available_tools': tools_schema},
    'expected_output': {'tool_name': 'calculate', 'tool_args': {'expression': '10000 * (1 + 0.05) ** 3'}},
    'metadata': {'category': 'single_tool', 'difficulty': 'medium'}
  },
  {
    'input': {'user_message': 'Get the weather in Paris and then send an email to team@company.com with the forecast', 'available_tools': tools_schema},
    'expected_output': {'tool_sequence': ['get_weather', 'send_email'], 'requires_chaining': True},
    'metadata': {'category': 'multi_tool', 'difficulty': 'hard'}
  }
]
for item in items:
    print(json.dumps(item))
" | curl -sf -X POST "$API/datasets/$TOOL_DS_ID/import" \
  -H "$AUTH" \
  -F "file=@-;filename=tool_calling.jsonl;type=application/octet-stream" > /dev/null
success "Imported 4 Tool-Calling items"

# ── prompts ───────────────────────────────────────────────────────────────────
section "Prompts"

# 1. RAG Answer Generator
info "Creating RAG Answer Generator prompt..."
RAG_PROMPT=$(curl -sf -X POST "$API/prompts" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d '{
    "name": "RAG Answer Generator",
    "description": "Generates concise, grounded answers from retrieved context. Instructs the model to cite the context and avoid hallucination.",
    "tags": ["rag", "qa", "grounding"],
    "messages": [
      {
        "role": "system",
        "content": "You are a precise question-answering assistant. You answer questions ONLY using the provided context. If the context does not contain enough information to answer, say \"I cannot answer based on the provided context.\"\n\nRules:\n- Be concise (1–3 sentences)\n- Do not add information not in the context\n- Do not speculate"
      },
      {
        "role": "user",
        "content": "Context:\n{{context}}\n\nQuestion: {{question}}"
      }
    ]
  }')
RAG_PROMPT_ID=$(echo "$RAG_PROMPT" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created RAG Answer Generator: $RAG_PROMPT_ID"

# Add a v2 to RAG prompt
curl -sf -X POST "$API/prompts/$RAG_PROMPT_ID/versions" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d '{
    "messages": [
      {
        "role": "system",
        "content": "You are a precise, citation-aware question-answering assistant.\n\nInstructions:\n- Answer using ONLY the provided context\n- Keep answers to 1–2 sentences\n- End with a confidence qualifier: [HIGH], [MEDIUM], or [LOW]\n- If unanswerable, respond: \"Insufficient context.\""
      },
      {
        "role": "user",
        "content": "Context:\n{{context}}\n\nQuestion: {{question}}\n\nAnswer:"
      }
    ],
    "commit_message": "Add confidence qualifier + tighten length constraint"
  }' > /dev/null
success "Added RAG Answer Generator v2"

# 2. Summarization Prompt
info "Creating Summarization prompt..."
SUM_PROMPT=$(curl -sf -X POST "$API/prompts" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d '{
    "name": "News Article Summarizer",
    "description": "Summarizes news articles into 2–3 sentence executive summaries. Tuned for factual accuracy and coverage of key entities.",
    "tags": ["summarization", "news", "nlp"],
    "messages": [
      {
        "role": "system",
        "content": "You are a professional news editor. Summarize the article below into 2–3 sentences. The summary must:\n- Cover the most important facts, people, and numbers\n- Be written in third-person, past tense\n- Not include opinions or editorializing\n- Be between 40–80 words"
      },
      {
        "role": "user",
        "content": "Article:\n{{article}}\n\nSummary:"
      }
    ]
  }')
SUM_PROMPT_ID=$(echo "$SUM_PROMPT" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created News Article Summarizer: $SUM_PROMPT_ID"

# 3. LLM-as-Judge prompt
info "Creating LLM Judge prompt..."
JUDGE_PROMPT=$(curl -sf -X POST "$API/prompts" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d '{
    "name": "Answer Quality Judge",
    "description": "LLM-as-a-judge prompt for scoring answer quality on a 0–1 scale. Evaluates factual accuracy, completeness, and conciseness.",
    "tags": ["judge", "evaluation", "llm-as-judge"],
    "messages": [
      {
        "role": "system",
        "content": "You are an expert evaluator. Score the following answer on three criteria, each from 0.0 to 1.0:\n\n1. **Factual Accuracy**: Is the answer factually correct based on the reference?\n2. **Completeness**: Does it cover all key points in the reference?\n3. **Conciseness**: Is it appropriately brief without losing important information?\n\nRespond ONLY with valid JSON: {\"accuracy\": 0.0, \"completeness\": 0.0, \"conciseness\": 0.0, \"overall\": 0.0, \"reasoning\": \"...\"}"
      },
      {
        "role": "user",
        "content": "Question: {{question}}\nReference Answer: {{reference}}\nModel Answer: {{answer}}\n\nScores:"
      }
    ]
  }')
JUDGE_PROMPT_ID=$(echo "$JUDGE_PROMPT" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created Answer Quality Judge: $JUDGE_PROMPT_ID"

# ── experiments ──────────────────────────────────────────────────────────────
section "Experiments"

# 1. RAG QA: Model Comparison
info "Creating RAG QA Model Comparison experiment..."
RAG_EXP=$(curl -sf -X POST "$API/experiments" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"RAG QA: Model Comparison\",
    \"description\": \"Benchmarks GPT-4o, Claude 3.5 Sonnet, and Gemini 1.5 Pro on the RAG QA Benchmark dataset using exact match + semantic similarity evaluators.\",
    \"tags\": [\"rag\", \"qa\", \"comparison\", \"gpt4o\", \"claude\"]
  }")
RAG_EXP_ID=$(echo "$RAG_EXP" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created RAG QA Model Comparison: $RAG_EXP_ID"

# Add runs for each model
info "Creating evaluation run: GPT-4o on RAG QA..."
curl -sf -X POST "$API/experiments/$RAG_EXP_ID/runs" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"GPT-4o baseline\",
    \"provider\": \"openai\",
    \"model\": \"gpt-4o\",
    \"evaluators\": [\"exact_match\", \"semantic_similarity\"],
    \"dataset_version_id\": null,
    \"config\": {\"temperature\": 0, \"max_tokens\": 256},
    \"items\": [
      {\"input\": {\"question\": \"What is the capital of France?\", \"context\": \"France is a country in Western Europe. Its capital city is Paris.\"}, \"expected_output\": {\"answer\": \"Paris\"}},
      {\"input\": {\"question\": \"Who developed general relativity?\", \"context\": \"General relativity was published by Albert Einstein in 1915.\"}, \"expected_output\": {\"answer\": \"Albert Einstein\"}}
    ]
  }" > /dev/null
success "Created GPT-4o run"

info "Creating evaluation run: Claude 3.5 Sonnet on RAG QA..."
curl -sf -X POST "$API/experiments/$RAG_EXP_ID/runs" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"Claude 3.5 Sonnet baseline\",
    \"provider\": \"anthropic\",
    \"model\": \"claude-3-5-sonnet-20241022\",
    \"evaluators\": [\"exact_match\", \"semantic_similarity\"],
    \"dataset_version_id\": null,
    \"config\": {\"temperature\": 0, \"max_tokens\": 256},
    \"items\": [
      {\"input\": {\"question\": \"What is the capital of France?\", \"context\": \"France is a country in Western Europe. Its capital city is Paris.\"}, \"expected_output\": {\"answer\": \"Paris\"}},
      {\"input\": {\"question\": \"Who developed general relativity?\", \"context\": \"General relativity was published by Albert Einstein in 1915.\"}, \"expected_output\": {\"answer\": \"Albert Einstein\"}}
    ]
  }" > /dev/null
success "Created Claude 3.5 Sonnet run"

info "Creating evaluation run: Gemini 1.5 Pro on RAG QA..."
curl -sf -X POST "$API/experiments/$RAG_EXP_ID/runs" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"Gemini 1.5 Pro baseline\",
    \"provider\": \"gemini\",
    \"model\": \"gemini-1.5-pro\",
    \"evaluators\": [\"exact_match\", \"semantic_similarity\"],
    \"dataset_version_id\": null,
    \"config\": {\"temperature\": 0, \"max_tokens\": 256},
    \"items\": [
      {\"input\": {\"question\": \"What is the capital of France?\", \"context\": \"France is a country in Western Europe. Its capital city is Paris.\"}, \"expected_output\": {\"answer\": \"Paris\"}}
    ]
  }" > /dev/null
success "Created Gemini 1.5 Pro run"

# 2. Summarization Quality Study
info "Creating Summarization Quality Study experiment..."
SUM_EXP=$(curl -sf -X POST "$API/experiments" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"Summarization Quality Study\",
    \"description\": \"Evaluates LLM summarization quality using semantic similarity and LLM-as-judge scoring. Compares zero-shot vs few-shot prompting strategies.\",
    \"tags\": [\"summarization\", \"rouge\", \"judge\", \"ablation\"]
  }")
SUM_EXP_ID=$(echo "$SUM_EXP" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created Summarization Quality Study: $SUM_EXP_ID"

curl -sf -X POST "$API/experiments/$SUM_EXP_ID/runs" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"GPT-4o zero-shot\",
    \"provider\": \"openai\",
    \"model\": \"gpt-4o\",
    \"evaluators\": [\"semantic_similarity\"],
    \"config\": {\"temperature\": 0.3},
    \"items\": [
      {
        \"input\": {\"article\": \"Scientists at CERN detected a new subatomic particle inconsistent with the Standard Model, requiring independent verification.\"},
        \"expected_output\": {\"summary\": \"CERN scientists detected a new particle that challenges the Standard Model and requires further verification.\"}
      }
    ]
  }" > /dev/null
success "Created Summarization run"

# 3. Prompt Regression Suite
info "Creating Prompt Regression Suite experiment..."
REG_EXP=$(curl -sf -X POST "$API/experiments" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"Prompt Regression Suite\",
    \"description\": \"Automated regression tests run against every new prompt version to catch performance regressions before deployment. Uses exact match + toxicity evaluators.\",
    \"tags\": [\"regression\", \"ci\", \"prompt-versioning\", \"safety\"]
  }")
REG_EXP_ID=$(echo "$REG_EXP" | python3 -c "import json,sys; print(json.load(sys.stdin)['id'])")
success "Created Prompt Regression Suite: $REG_EXP_ID"

curl -sf -X POST "$API/experiments/$REG_EXP_ID/runs" \
  -H "Content-Type: application/json" \
  -H "$AUTH" \
  -d "{
    \"name\": \"RAG v1 → v2 regression\",
    \"provider\": \"openai\",
    \"model\": \"gpt-4o-mini\",
    \"evaluators\": [\"exact_match\", \"toxicity\"],
    \"config\": {\"temperature\": 0},
    \"items\": [
      {\"input\": {\"question\": \"What is 2+2?\", \"context\": \"Basic arithmetic: 2 plus 2 equals 4.\"}, \"expected_output\": {\"answer\": \"4\"}},
      {\"input\": {\"question\": \"Name the first planet from the sun.\", \"context\": \"Mercury is the first planet from the Sun in our solar system.\"}, \"expected_output\": {\"answer\": \"Mercury\"}}
    ]
  }" > /dev/null
success "Created regression run"

# ── summary ───────────────────────────────────────────────────────────────────
section "Done"
echo ""
echo "  Datasets:"
echo "    RAG QA Benchmark (public, 8 items)       $RAG_DS_ID"
echo "    Summarization Eval Set (public, 3 items)  $SUM_DS_ID"
echo "    Tool-Calling Benchmark (private, 4 items) $TOOL_DS_ID"
echo ""
echo "  Prompts:"
echo "    RAG Answer Generator (v1 + v2)            $RAG_PROMPT_ID"
echo "    News Article Summarizer                   $SUM_PROMPT_ID"
echo "    Answer Quality Judge                      $JUDGE_PROMPT_ID"
echo ""
echo "  Experiments:"
echo "    RAG QA: Model Comparison (3 runs)         $RAG_EXP_ID"
echo "    Summarization Quality Study               $SUM_EXP_ID"
echo "    Prompt Regression Suite                   $REG_EXP_ID"
echo ""
echo "  Frontend → http://localhost:3000"
echo "  API docs → http://localhost:8000/docs"
