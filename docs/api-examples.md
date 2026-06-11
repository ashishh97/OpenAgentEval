# OpenAgentEval API Examples

Base URL: `http://localhost:8000`  
Interactive docs: `http://localhost:8000/docs`

All authenticated endpoints require:
```
Authorization: Bearer <token>
```

---

## Authentication

### Register a new user
```http
POST /api/v1/auth/register
Content-Type: application/json

{
  "email": "alice@example.com",
  "username": "alice",
  "password": "Alice1234!",
  "full_name": "Alice Researcher"
}
```
```json
{
  "access_token": "eyJhbGci...",
  "token_type": "bearer",
  "user": {
    "id": "4a3a275f-7bbb-4c8e-9907-e70065da0f56",
    "email": "alice@example.com",
    "username": "alice",
    "full_name": "Alice Researcher",
    "is_active": true,
    "role": "member",
    "created_at": "2026-06-10T00:00:00Z"
  }
}
```

### Login
```http
POST /api/v1/auth/login
Content-Type: application/json

{
  "email": "alice@example.com",
  "password": "Alice1234!"
}
```

### Create an API key
```http
POST /api/v1/auth/api-keys
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "CI Pipeline Key",
  "scopes": ["read", "write"]
}
```
```json
{
  "id": "...",
  "name": "CI Pipeline Key",
  "key_prefix": "oae_xxxxxxxx",
  "raw_key": "oae_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
  "is_active": true,
  "created_at": "2026-06-10T00:00:00Z"
}
```
> The `raw_key` is shown **once only**. Store it securely.

---

## Datasets

### Create a dataset
```http
POST /api/v1/datasets
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "RAG QA Benchmark",
  "description": "Question-answering pairs for evaluating RAG systems.",
  "tags": ["rag", "qa", "benchmark"],
  "is_public": true
}
```
```json
{
  "id": "51588866-404e-487e-9f69-39ea5f2c4a12",
  "owner_id": "4a3a275f-...",
  "name": "RAG QA Benchmark",
  "description": "Question-answering pairs for evaluating RAG systems.",
  "tags": ["rag", "qa", "benchmark"],
  "extra_data": {},
  "is_public": true,
  "version_count": 0,
  "created_at": "2026-06-10T00:00:00Z",
  "updated_at": "2026-06-10T00:00:00Z"
}
```

### Import items from JSONL file
```http
POST /api/v1/datasets/{dataset_id}/import
Authorization: Bearer <token>
Content-Type: multipart/form-data

file=@evaluation_set.jsonl
```

Each line of the JSONL file is one evaluation item:
```jsonl
{"input": {"question": "What is the capital of France?", "context": "France is in Western Europe. Its capital is Paris."}, "expected_output": {"answer": "Paris"}, "metadata": {"domain": "geography", "difficulty": "easy"}}
{"input": {"question": "Who developed general relativity?", "context": "General relativity was published by Albert Einstein in 1915."}, "expected_output": {"answer": "Albert Einstein"}, "metadata": {"domain": "science", "difficulty": "easy"}}
{"input": {"question": "What causes the northern lights?", "context": "Aurora borealis occurs when solar wind particles collide with atmospheric gases near Earth's magnetic poles."}, "expected_output": {"answer": "Solar wind particles colliding with atmospheric gases near the magnetic poles"}, "metadata": {"domain": "science", "difficulty": "medium"}}
```

### Create a version with inline items (via API)
```http
POST /api/v1/datasets/{dataset_id}/versions
Authorization: Bearer <token>
Content-Type: application/json

{
  "version_description": "Added 3 new science questions",
  "items": [
    {
      "input": {
        "question": "What is the Pythagorean theorem?",
        "context": "In a right triangle, a² + b² = c², where c is the hypotenuse."
      },
      "expected_output": {
        "answer": "In a right triangle, a² + b² = c²"
      },
      "extra_data": {"domain": "mathematics", "difficulty": "easy"}
    },
    {
      "input": {
        "question": "How does DNA replication work?",
        "context": "The double helix unwinds and each strand serves as a template for a new complementary strand."
      },
      "expected_output": {
        "answer": "The double helix unwinds; each strand templates a new complementary strand"
      },
      "extra_data": {"domain": "biology", "difficulty": "hard"}
    }
  ]
}
```

### List datasets
```http
GET /api/v1/datasets?skip=0&limit=20&tag=rag
Authorization: Bearer <token>
```

### Export a dataset version as JSONL
```http
GET /api/v1/datasets/{dataset_id}/versions/{version_id}/export
Authorization: Bearer <token>
```

---

## Prompts

### Create a prompt
```http
POST /api/v1/prompts
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "RAG Answer Generator",
  "description": "Generates grounded answers from retrieved context.",
  "tags": ["rag", "qa", "grounding"],
  "messages": [
    {
      "role": "system",
      "content": "You are a precise question-answering assistant. Answer questions ONLY using the provided context.\nIf the context lacks sufficient information, respond: \"I cannot answer based on the provided context.\"\n\nRules:\n- Be concise (1–3 sentences)\n- Do not hallucinate information"
    },
    {
      "role": "user",
      "content": "Context:\n{{context}}\n\nQuestion: {{question}}"
    }
  ]
}
```
```json
{
  "id": "672619ea-86b8-434a-a0b7-7d14e03a8c84",
  "name": "RAG Answer Generator",
  "current_version": 1,
  "tags": ["rag", "qa", "grounding"],
  "created_at": "2026-06-10T00:00:00Z",
  "updated_at": "2026-06-10T00:00:00Z"
}
```

### Create a new prompt version
```http
POST /api/v1/prompts/{prompt_id}/versions
Authorization: Bearer <token>
Content-Type: application/json

{
  "messages": [
    {
      "role": "system",
      "content": "You are a citation-aware QA assistant.\n\nInstructions:\n- Answer using ONLY the provided context\n- 1–2 sentences max\n- End with [HIGH], [MEDIUM], or [LOW] confidence\n- If unanswerable: \"Insufficient context.\""
    },
    {
      "role": "user",
      "content": "Context:\n{{context}}\n\nQuestion: {{question}}\n\nAnswer:"
    }
  ],
  "commit_message": "Add confidence qualifier + tighten to 1-2 sentences"
}
```

### Rollback to a previous version
```http
POST /api/v1/prompts/{prompt_id}/rollback/1
Authorization: Bearer <token>
```

---

## Experiments

### Create an experiment
```http
POST /api/v1/experiments
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "RAG QA: Model Comparison",
  "description": "Benchmarks GPT-4o, Claude 3.5 Sonnet, and Gemini 1.5 Pro on the RAG QA Benchmark.",
  "tags": ["rag", "qa", "comparison", "gpt4o", "claude"]
}
```

### Launch an evaluation run (with dataset)
```http
POST /api/v1/experiments/{experiment_id}/runs
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "GPT-4o baseline",
  "provider": "openai",
  "model": "gpt-4o",
  "evaluators": ["exact_match", "semantic_similarity"],
  "dataset_version_id": "51588866-404e-487e-9f69-39ea5f2c4a12",
  "config": {
    "temperature": 0,
    "max_tokens": 256
  }
}
```

### Launch an evaluation run (with inline items)
```http
POST /api/v1/experiments/{experiment_id}/runs
Authorization: Bearer <token>
Content-Type: application/json

{
  "name": "Claude 3.5 Sonnet inline test",
  "provider": "anthropic",
  "model": "claude-3-5-sonnet-20241022",
  "evaluators": ["exact_match", "semantic_similarity", "toxicity"],
  "config": {
    "temperature": 0,
    "max_tokens": 256,
    "api_key": "sk-ant-..."
  },
  "items": [
    {
      "input": {
        "question": "What is the capital of France?",
        "context": "France is a country in Western Europe. Its capital city is Paris."
      },
      "expected_output": {
        "answer": "Paris"
      }
    },
    {
      "input": {
        "question": "Who developed general relativity?",
        "context": "General relativity was published by Albert Einstein in 1915."
      },
      "expected_output": {
        "answer": "Albert Einstein"
      }
    }
  ]
}
```

### List evaluation runs
```http
GET /api/v1/experiments/{experiment_id}/runs
Authorization: Bearer <token>
```
```json
[
  {
    "id": "...",
    "name": "GPT-4o baseline",
    "status": "completed",
    "provider": "openai",
    "model": "gpt-4o",
    "evaluators": ["exact_match", "semantic_similarity"],
    "total_items": 8,
    "completed_items": 8,
    "failed_items": 0,
    "total_cost_usd": 0.0024,
    "avg_latency_ms": 412.3,
    "aggregate_scores": {
      "exact_match": 0.625,
      "semantic_similarity": 0.873
    },
    "created_at": "2026-06-10T00:00:00Z"
  }
]
```

### Get run results (per-item scores)
```http
GET /api/v1/experiments/{experiment_id}/runs/{run_id}/results
Authorization: Bearer <token>
```
```json
[
  {
    "id": "...",
    "index": 0,
    "input": {"question": "What is the capital of France?", "context": "..."},
    "expected_output": {"answer": "Paris"},
    "actual_output": {"answer": "Paris"},
    "status": "completed",
    "latency_ms": 387.2,
    "cost_usd": 0.00018,
    "scores": [
      {"id": "...", "evaluator": "exact_match",        "score": 1.0, "created_at": "..."},
      {"id": "...", "evaluator": "semantic_similarity", "score": 0.97, "created_at": "..."}
    ]
  }
]
```

### Get experiment leaderboard
```http
GET /api/v1/experiments/{experiment_id}/leaderboard
Authorization: Bearer <token>
```
```json
[
  {
    "run_id": "...",
    "run_name": "GPT-4o baseline",
    "model": "gpt-4o",
    "provider": "openai",
    "scores": {"exact_match": 0.875, "semantic_similarity": 0.921},
    "total_cost_usd": 0.0024,
    "avg_latency_ms": 412.3,
    "created_at": "2026-06-10T00:00:00Z"
  },
  {
    "run_id": "...",
    "run_name": "Claude 3.5 Sonnet baseline",
    "model": "claude-3-5-sonnet-20241022",
    "provider": "anthropic",
    "scores": {"exact_match": 0.875, "semantic_similarity": 0.934},
    "total_cost_usd": 0.0031,
    "avg_latency_ms": 538.1,
    "created_at": "2026-06-10T00:00:00Z"
  }
]
```

---

## Available Evaluators

```http
GET /api/v1/providers
Authorization: Bearer <token>
```

| Evaluator | `evaluators` key | Description |
|---|---|---|
| Exact Match | `exact_match` | String equality between actual and expected output |
| Semantic Similarity | `semantic_similarity` | Cosine similarity via `all-MiniLM-L6-v2` embeddings |
| LLM Judge | `llm_judge` | GPT-4o scores accuracy, completeness, and reasoning |
| Hallucination | `hallucination` | Detects claims not grounded in the input context |
| Toxicity | `toxicity` | Flags harmful, offensive, or unsafe content |

---

## Supported Providers

| Provider | `provider` key | Example `model` values |
|---|---|---|
| OpenAI | `openai` | `gpt-4o`, `gpt-4o-mini`, `gpt-4-turbo`, `gpt-3.5-turbo` |
| Anthropic | `anthropic` | `claude-3-5-sonnet-20241022`, `claude-3-opus-20240229`, `claude-3-haiku-20240307` |
| Google | `gemini` | `gemini-1.5-pro`, `gemini-1.5-flash`, `gemini-pro` |

---

## Python SDK Quick Start

```python
import httpx

BASE = "http://localhost:8000/api/v1"

class OpenAgentEvalClient:
    def __init__(self, token: str):
        self.client = httpx.Client(
            base_url=BASE,
            headers={"Authorization": f"Bearer {token}"},
            timeout=60,
        )

    def create_experiment(self, name: str, **kwargs) -> dict:
        return self.client.post("/experiments", json={"name": name, **kwargs}).raise_for_status().json()

    def run_evaluation(self, experiment_id: str, payload: dict) -> dict:
        return self.client.post(f"/experiments/{experiment_id}/runs", json=payload).raise_for_status().json()

    def get_leaderboard(self, experiment_id: str) -> list[dict]:
        return self.client.get(f"/experiments/{experiment_id}/leaderboard").raise_for_status().json()


# Usage
token = httpx.post(f"{BASE}/auth/login", json={"email": "admin@openagenteval.dev", "password": "Admin1234!"}).json()["access_token"]
c = OpenAgentEvalClient(token)

exp = c.create_experiment("My Experiment", description="Testing GPT-4o on QA", tags=["test"])
run = c.run_evaluation(exp["id"], {
    "name": "GPT-4o run",
    "provider": "openai",
    "model": "gpt-4o",
    "evaluators": ["exact_match", "semantic_similarity"],
    "config": {"temperature": 0},
    "items": [
        {"input": {"question": "...", "context": "..."}, "expected_output": {"answer": "..."}},
    ],
})
print(f"Run status: {run['status']}")
```

---

## CLI Quick Reference

```bash
# Login and export token
TOKEN=$(curl -s -X POST http://localhost:8000/api/v1/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"admin@openagenteval.dev","password":"Admin1234!"}' \
  | python3 -c "import json,sys; print(json.load(sys.stdin)['access_token'])")

# List experiments
curl -s http://localhost:8000/api/v1/experiments \
  -H "Authorization: Bearer $TOKEN" | python3 -m json.tool

# Import a JSONL dataset
curl -s -X POST http://localhost:8000/api/v1/datasets/{id}/import \
  -H "Authorization: Bearer $TOKEN" \
  -F "file=@my_dataset.jsonl"

# Re-seed example data
python3.11 scripts/seed_examples.py
```
