"""
Example: Evaluate an OpenAI GPT-4o agent on a Q&A dataset.

Setup:
    pip install openagenteval
    export OAE_API_KEY=your_key
    export OPENAI_API_KEY=your_openai_key
"""
import os
import time
from openagenteval import OpenAgentEvalClient

client = OpenAgentEvalClient(
    api_key=os.environ["OAE_API_KEY"],
    base_url=os.environ.get("OAE_BASE_URL", "http://localhost:8000"),
)

# 1. Create a dataset
dataset = client.create_dataset(
    name="OpenAI QA Benchmark",
    description="Simple question-answer pairs for GPT-4o evaluation",
    tags=["qa", "openai"],
)

items = [
    {"input": {"query": "What is the capital of France?"}, "expected_output": {"text": "Paris"}},
    {"input": {"query": "What is 15 * 7?"}, "expected_output": {"text": "105"}},
    {"input": {"query": "Who wrote Hamlet?"}, "expected_output": {"text": "William Shakespeare"}},
    {"input": {"query": "What is the speed of light in km/s?"}, "expected_output": {"text": "299,792 km/s"}},
    {"input": {"query": "What year did World War II end?"}, "expected_output": {"text": "1945"}},
]
version = client.upload_dataset(dataset["id"], items, description="v1 - 5 factual questions")

# 2. Create an experiment
experiment = client.create_experiment(
    name="GPT-4o Factual QA",
    description="Evaluating GPT-4o on factual question answering",
)

# 3. Run evaluation
run = client.run_evaluation(
    experiment_id=experiment["id"],
    name="GPT-4o-mini baseline",
    provider="openai",
    model="gpt-4o-mini",
    evaluators=["exact_match", "semantic_similarity"],
    dataset_version_id=version["id"],
    config={
        "api_key": os.environ.get("OPENAI_API_KEY"),
        "system_prompt": "Answer the question concisely in one line.",
        "temperature": 0.0,
    },
)

print(f"Run started: {run['id']} (status: {run['status']})")

# 4. Poll until complete
completed = client.wait_for_run(experiment["id"], run["id"])
print(f"\nRun completed!")
print(f"Status: {completed['status']}")
print(f"Items: {completed['completed_items']}/{completed['total_items']}")
print(f"Cost: ${completed['total_cost_usd']:.4f}")
print(f"Avg latency: {completed.get('avg_latency_ms', 0):.0f}ms")
print("\nAggregate scores:")
for metric, score in completed["aggregate_scores"].items():
    print(f"  {metric}: {score:.3f} ({score*100:.1f}%)")

# 5. Show leaderboard
print("\nLeaderboard:")
for entry in client.leaderboard(experiment["id"]):
    print(f"  {entry['run_name']} ({entry['model']})")
    for metric, score in entry["scores"].items():
        print(f"    {metric}: {score:.3f}")

client.close()
