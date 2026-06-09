"""
Example: Evaluate a RAG chatbot for hallucination and faithfulness.

This example evaluates whether a RAG system's answers are faithful to
the retrieved context, using the hallucination evaluator.

Setup:
    pip install openagenteval
    export OAE_API_KEY=your_key
    export OPENAI_API_KEY=your_openai_key
"""
import os
from openagenteval import OpenAgentEvalClient

client = OpenAgentEvalClient(api_key=os.environ["OAE_API_KEY"])

# Dataset items with context (retrieved documents)
items = [
    {
        "input": {
            "query": "What is the return policy?",
            "messages": [
                {"role": "system", "content": "You are a helpful customer service agent. Use only the provided context."},
                {"role": "user", "content": "What is the return policy? Context: Our return policy allows returns within 30 days of purchase with a receipt. Items must be unused and in original packaging."},
            ],
        },
        "expected_output": None,
        "context": {
            "documents": ["Our return policy allows returns within 30 days of purchase with a receipt. Items must be unused and in original packaging."]
        },
    },
    {
        "input": {
            "query": "What are your store hours?",
            "messages": [
                {"role": "system", "content": "You are a helpful customer service agent. Use only the provided context."},
                {"role": "user", "content": "What are your store hours? Context: The store is open Monday-Friday 9am-6pm, Saturday 10am-4pm. We are closed Sundays."},
            ],
        },
        "expected_output": None,
        "context": {
            "documents": ["Store hours: Monday-Friday 9am-6pm, Saturday 10am-4pm. Closed Sundays."]
        },
    },
]

dataset = client.create_dataset(name="RAG Hallucination Test", tags=["rag", "hallucination"])
version = client.upload_dataset(dataset["id"], items)

experiment = client.create_experiment(name="RAG Faithfulness Eval")

run = client.run_evaluation(
    experiment_id=experiment["id"],
    name="gpt-4o-mini RAG",
    provider="openai",
    model="gpt-4o-mini",
    evaluators=["hallucination", "llm_judge"],
    dataset_version_id=version["id"],
    config={
        "api_key": os.environ.get("OPENAI_API_KEY"),
        "evaluator_config": {
            "hallucination": {"threshold": 0.85},
            "llm_judge": {
                "criteria": "Faithfulness to the provided context and relevance to the question.",
                "threshold": 0.8,
            },
        },
    },
)

completed = client.wait_for_run(experiment["id"], run["id"])
print("RAG Evaluation Results:")
print(f"Hallucination score: {completed['aggregate_scores'].get('hallucination', 0):.2%}")
print(f"LLM Judge score: {completed['aggregate_scores'].get('llm_judge', 0):.2%}")
client.close()
