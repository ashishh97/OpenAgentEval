"""
Example: Evaluate a multi-step tool-calling agent.

Tests an OpenAI agent that uses tools (weather lookup, calculator)
and evaluates whether it correctly calls tools and produces accurate results.

Setup:
    pip install openagenteval openai
    export OAE_API_KEY=your_key
    export OPENAI_API_KEY=your_openai_key
"""
import os
from openagenteval import OpenAgentEvalClient

client = OpenAgentEvalClient(api_key=os.environ["OAE_API_KEY"])

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_weather",
            "description": "Get current weather for a city",
            "parameters": {
                "type": "object",
                "properties": {"city": {"type": "string", "description": "City name"}},
                "required": ["city"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "calculate",
            "description": "Perform arithmetic calculations",
            "parameters": {
                "type": "object",
                "properties": {"expression": {"type": "string", "description": "Math expression to evaluate"}},
                "required": ["expression"],
            },
        },
    },
]

items = [
    {
        "input": {
            "messages": [
                {"role": "system", "content": "You are a helpful assistant with access to tools."},
                {"role": "user", "content": "What is 237 * 48?"},
            ],
        },
        "expected_output": {"text": "11376"},
    },
    {
        "input": {
            "messages": [
                {"role": "system", "content": "You are a helpful assistant with access to tools."},
                {"role": "user", "content": "Get the weather for Tokyo and tell me if I need an umbrella."},
            ],
        },
        "expected_output": None,
    },
]

dataset = client.create_dataset(name="Tool-Calling Agent Eval", tags=["agent", "tools"])
version = client.upload_dataset(dataset["id"], items)

experiment = client.create_experiment(
    name="Multi-Agent Tool Calling",
    description="Evaluates tool selection accuracy and output quality",
)

run = client.run_evaluation(
    experiment_id=experiment["id"],
    name="GPT-4o with tools",
    provider="openai",
    model="gpt-4o",
    evaluators=["exact_match", "llm_judge"],
    dataset_version_id=version["id"],
    config={
        "api_key": os.environ.get("OPENAI_API_KEY"),
        "tools": TOOLS,
        "evaluator_config": {
            "llm_judge": {
                "criteria": "Correct tool usage, accurate results, and clear explanation.",
                "threshold": 0.7,
            }
        },
    },
)

completed = client.wait_for_run(experiment["id"], run["id"])
results = client.list_results(experiment["id"], run["id"])

print("Tool-Calling Evaluation Results:")
for r in results:
    print(f"\nItem {r['index']}:")
    print(f"  Tool calls: {len(r.get('tool_calls', []))}")
    print(f"  Status: {r['status']}")
    for score in r.get("scores", []):
        print(f"  {score['evaluator']}: {score['score']:.2f}")

client.close()
