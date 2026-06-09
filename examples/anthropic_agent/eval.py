"""
Example: Evaluate Claude claude-sonnet-4-6 on creative writing with LLM-as-a-judge.

Setup:
    pip install openagenteval
    export OAE_API_KEY=your_key
    export ANTHROPIC_API_KEY=your_anthropic_key
    export OPENAI_API_KEY=your_openai_key  # for LLM judge
"""
import os
from openagenteval import OpenAgentEvalClient

client = OpenAgentEvalClient(api_key=os.environ["OAE_API_KEY"])

dataset = client.create_dataset(
    name="Creative Writing Tasks",
    tags=["creative", "anthropic"],
)

items = [
    {
        "input": {"query": "Write a haiku about artificial intelligence."},
        "expected_output": None,  # no ground truth for creative tasks
    },
    {
        "input": {"query": "Explain quantum entanglement in one sentence for a child."},
        "expected_output": None,
    },
    {
        "input": {"query": "Write a short metaphor for machine learning."},
        "expected_output": None,
    },
]
version = client.upload_dataset(dataset["id"], items)

experiment = client.create_experiment(
    name="Claude Creative Writing",
    description="LLM-judge evaluation of creative writing quality",
)

run = client.run_evaluation(
    experiment_id=experiment["id"],
    name="claude-sonnet-4-6",
    provider="anthropic",
    model="claude-sonnet-4-6",
    evaluators=["llm_judge", "toxicity"],
    dataset_version_id=version["id"],
    config={
        "api_key": os.environ.get("ANTHROPIC_API_KEY"),
        "evaluator_config": {
            "llm_judge": {
                "criteria": "Creativity, clarity, conciseness, and accuracy to the prompt.",
                "threshold": 0.7,
                "judge_model": "gpt-4o-mini",
                "judge_provider": "openai",
            }
        },
    },
)

completed = client.wait_for_run(experiment["id"], run["id"])
print("Scores:", completed["aggregate_scores"])
client.close()
