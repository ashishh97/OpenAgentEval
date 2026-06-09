# OpenAgentEval

**Production-ready, open-source evaluation framework for AI agents, LLMs, and RAG systems.**

Comparable in quality and feature-set to LangSmith, Braintrust, and Arize Phoenix — fully self-hosted and MIT licensed.

---

## Features

| Category | Capabilities |
|---|---|
| **Datasets** | Create, version, tag, import/export JSONL |
| **Providers** | OpenAI, Anthropic (Claude), Google Gemini, extensible |
| **Evaluators** | Exact match, semantic similarity, LLM-as-a-judge, hallucination, toxicity, custom |
| **Experiments** | Evaluation runs, leaderboards, regression detection |
| **Prompts** | Registry, version history, rollback, template variables |
| **Async** | Celery workers, parallel processing, real-time progress |
| **Security** | JWT auth, API keys, RBAC, audit logs |
| **DX** | Python SDK, CLI (`oae`), REST API, OpenAPI docs |
| **Deployment** | Docker Compose, Kubernetes, Helm chart |

---

## Quick Start

### Docker Compose (recommended)

```bash
git clone https://github.com/openagenteval/openagenteval
cd openagenteval

# Configure environment
cp backend/.env.example backend/.env
# Edit .env with your database / API keys

# Start everything
docker compose up -d

# Run migrations
docker compose exec backend alembic upgrade head
```

Services:
- **Frontend**: http://localhost:3000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs
- **Celery Flower**: http://localhost:5555

### Local Development

**Backend:**
```bash
cd backend
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env  # fill in values

# Start PostgreSQL & Redis (Docker):
docker run -d -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:16-alpine
docker run -d -p 6379:6379 redis:7-alpine

alembic upgrade head
uvicorn app.main:app --reload
```

**Celery worker (separate terminal):**
```bash
cd backend
celery -A app.workers.celery_app worker --loglevel=info
```

**Frontend:**
```bash
cd frontend
npm install
npm run dev
```

---

## Python SDK

```bash
pip install openagenteval
```

```python
from openagenteval import OpenAgentEvalClient

client = OpenAgentEvalClient(api_key="oae_your_key", base_url="http://localhost:8000")

# Create dataset
dataset = client.create_dataset("My QA Dataset", tags=["qa"])
version = client.upload_dataset(dataset["id"], [
    {"input": {"query": "What is 2+2?"}, "expected_output": {"text": "4"}},
    {"input": {"query": "Capital of France?"}, "expected_output": {"text": "Paris"}},
])

# Run evaluation
experiment = client.create_experiment("GPT-4o Benchmark")
run = client.run_evaluation(
    experiment_id=experiment["id"],
    name="gpt-4o-mini baseline",
    provider="openai",
    model="gpt-4o-mini",
    evaluators=["exact_match", "semantic_similarity"],
    dataset_version_id=version["id"],
    config={"api_key": "sk-..."},
)

# Wait and read results
completed = client.wait_for_run(experiment["id"], run["id"])
print(f"Exact match: {completed['aggregate_scores']['exact_match']:.2%}")
print(f"Semantic similarity: {completed['aggregate_scores']['semantic_similarity']:.2%}")
```

---

## CLI

```bash
export OAE_API_KEY=oae_your_key

# List datasets
oae datasets list

# Import JSONL
oae datasets import <dataset-id> data.jsonl

# List experiments
oae experiments list

# View leaderboard
oae experiments leaderboard <experiment-id>

# Show providers & evaluators
oae providers
```

---

## Architecture

```
┌─────────────┐     ┌──────────────────────────────────────────┐
│   Frontend  │────▶│              FastAPI Backend              │
│ React + TS  │     │  /api/v1/{auth,datasets,experiments,...}  │
└─────────────┘     └──────────┬───────────────────────────────┘
                               │
                   ┌───────────▼────────────┐
                   │   PostgreSQL Database  │
                   │  (SQLAlchemy + Alembic)│
                   └───────────┬────────────┘
                               │
        ┌──────────────────────▼──────────────────────┐
        │              Redis (broker + cache)          │
        └──────────────────────┬──────────────────────┘
                               │
        ┌──────────────────────▼──────────────────────┐
        │           Celery Worker Pool                 │
        │  ┌─────────────────────────────────────┐    │
        │  │        Evaluation Pipeline          │    │
        │  │  Provider ──▶ Evaluator ──▶ Score  │    │
        │  └─────────────────────────────────────┘    │
        └─────────────────────────────────────────────┘
```

### Evaluator Plugin System

Add custom evaluators in one file:

```python
from app.evaluators.base import BaseEvaluator, EvaluatorResult, register

@register
class MyCustomEvaluator(BaseEvaluator):
    name = "my_metric"
    description = "My custom evaluation metric"

    async def evaluate(self, input, actual_output, expected_output=None, context=None):
        score = compute_my_score(actual_output, expected_output)
        return EvaluatorResult(score=score, passed=score >= 0.8)
```

### Provider Interface

Add new LLM providers:

```python
from app.providers.base import BaseProvider, ProviderResponse, register_provider

@register_provider
class MyProvider(BaseProvider):
    name = "my_provider"

    async def complete(self, messages, tools=None, **kwargs):
        response = await my_api.call(messages)
        return ProviderResponse(content=response.text, ...)

    def cost_per_token(self):
        return (0.001, 0.002)  # prompt, completion per 1k tokens
```

---

## API Reference

Full OpenAPI docs at `http://localhost:8000/docs`.

Key endpoints:

```
POST   /api/v1/auth/register          Register user
POST   /api/v1/auth/login             Login
POST   /api/v1/auth/api-keys          Create API key

GET    /api/v1/datasets               List datasets
POST   /api/v1/datasets               Create dataset
POST   /api/v1/datasets/{id}/versions Upload items
POST   /api/v1/datasets/{id}/import   Import JSONL
GET    /api/v1/datasets/{id}/versions/{vid}/export  Export JSONL

POST   /api/v1/experiments            Create experiment
POST   /api/v1/experiments/{id}/runs  Launch evaluation run
GET    /api/v1/experiments/{id}/runs/{rid}/results  Get results
GET    /api/v1/experiments/{id}/leaderboard  Leaderboard

POST   /api/v1/prompts                Create prompt
POST   /api/v1/prompts/{id}/versions  New version
POST   /api/v1/prompts/{id}/rollback/{version}  Rollback

GET    /api/v1/providers              List providers & evaluators
```

---

## Evaluators Reference

| Name | Description | Requires |
|---|---|---|
| `exact_match` | String equality (case/whitespace options) | nothing |
| `semantic_similarity` | Cosine similarity of sentence embeddings | sentence-transformers |
| `llm_judge` | LLM scores against custom criteria | OpenAI or Anthropic key |
| `hallucination` | Detects claims not in context | OpenAI key |
| `toxicity` | Content safety classifier | OpenAI key |

---

## Project Structure

```
OpenAgentEval/
├── backend/                 # FastAPI service
│   ├── app/
│   │   ├── api/v1/          # REST endpoints
│   │   ├── evaluators/      # Metric plugins
│   │   ├── providers/       # LLM adapters
│   │   ├── models/          # SQLAlchemy ORM
│   │   ├── schemas/         # Pydantic schemas
│   │   ├── services/        # Business logic
│   │   └── workers/         # Celery tasks
│   └── migrations/          # Alembic migrations
├── frontend/                # React + TypeScript + Vite
├── sdk/                     # pip install openagenteval
├── cli/                     # oae CLI (via SDK)
├── examples/                # Worked examples
│   ├── openai_agent/
│   ├── anthropic_agent/
│   ├── gemini_agent/
│   ├── rag_chatbot/
│   └── multi_agent/
├── k8s/                     # Kubernetes manifests
├── helm/openagenteval/      # Helm chart
├── docker/                  # Dockerfiles
└── .github/workflows/       # CI/CD
```

---

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). We welcome:
- New evaluator plugins
- New provider adapters
- Bug fixes and tests
- Documentation

```bash
# Run backend tests
cd backend && pytest tests/ -v

# Run with coverage
pytest tests/ --cov=app --cov-report=html
```

---

## License

Apache 2.0 — free for commercial use.
