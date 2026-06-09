"""OpenAgentEval CLI — `oae` command."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Optional

import typer
from rich.console import Console
from rich.table import Table

from openagenteval.client import OpenAgentEvalClient

app = typer.Typer(name="oae", help="OpenAgentEval CLI", no_args_is_help=True)
console = Console()


def _client() -> OpenAgentEvalClient:
    api_key = os.environ.get("OAE_API_KEY")
    base_url = os.environ.get("OAE_BASE_URL", "http://localhost:8000")
    if not api_key:
        console.print("[red]Error:[/red] OAE_API_KEY environment variable not set.")
        raise typer.Exit(1)
    return OpenAgentEvalClient(api_key=api_key, base_url=base_url)


# --- Dataset commands ---

datasets_app = typer.Typer(help="Manage datasets")
app.add_typer(datasets_app, name="datasets")


@datasets_app.command("list")
def datasets_list(tag: Optional[str] = typer.Option(None, "--tag", "-t", help="Filter by tag")):
    """List all datasets."""
    with _client() as c:
        datasets = c.list_datasets(tag=tag)
    table = Table("ID", "Name", "Tags", "Versions")
    for d in datasets:
        table.add_row(d["id"][:8] + "…", d["name"], ", ".join(d.get("tags", [])), str(d.get("version_count", 0)))
    console.print(table)


@datasets_app.command("create")
def datasets_create(name: str, description: str = ""):
    """Create a new dataset."""
    with _client() as c:
        ds = c.create_dataset(name, description)
    console.print(f"[green]Created dataset[/green] {ds['id']} — {ds['name']}")


@datasets_app.command("import")
def datasets_import(
    dataset_id: str = typer.Argument(..., help="Dataset UUID"),
    file: Path = typer.Argument(..., help="Path to JSONL file"),
):
    """Import items from a JSONL file."""
    with _client() as c:
        version = c.import_jsonl(dataset_id, file)
    console.print(f"[green]Imported[/green] {version['item_count']} items as version {version['version']}")


@datasets_app.command("export")
def datasets_export(
    dataset_id: str = typer.Argument(...),
    version_id: str = typer.Argument(...),
    output: Path = typer.Argument(...),
):
    """Export a dataset version to JSONL."""
    with _client() as c:
        c.export_jsonl(dataset_id, version_id, output)
    console.print(f"[green]Exported to[/green] {output}")


# --- Experiment commands ---

experiments_app = typer.Typer(help="Manage experiments")
app.add_typer(experiments_app, name="experiments")


@experiments_app.command("list")
def experiments_list():
    """List all experiments."""
    with _client() as c:
        experiments = c._get("/api/v1/experiments")
    table = Table("ID", "Name", "Runs")
    for e in experiments:
        table.add_row(e["id"][:8] + "…", e["name"], str(e.get("run_count", 0)))
    console.print(table)


@experiments_app.command("create")
def experiments_create(name: str, description: str = ""):
    """Create a new experiment."""
    with _client() as c:
        exp = c.create_experiment(name, description)
    console.print(f"[green]Created experiment[/green] {exp['id']} — {exp['name']}")


@experiments_app.command("leaderboard")
def experiments_leaderboard(experiment_id: str):
    """Show leaderboard for an experiment."""
    with _client() as c:
        entries = c.leaderboard(experiment_id)
    if not entries:
        console.print("No completed runs yet.")
        return
    table = Table("Run", "Model", "Provider", "Cost $", "Avg Latency ms", "Scores")
    for e in entries:
        scores_str = " | ".join(f"{k}={v:.3f}" for k, v in e.get("scores", {}).items())
        table.add_row(
            e["run_name"], e["model"], e["provider"],
            f"${e['total_cost_usd']:.4f}",
            f"{e.get('avg_latency_ms', 0):.0f}",
            scores_str,
        )
    console.print(table)


# --- Providers ---

@app.command("providers")
def providers():
    """List available providers and evaluators."""
    with _client() as c:
        data = c.list_providers()
    console.print("[bold]Providers:[/bold]", ", ".join(data["providers"]))
    console.print("\n[bold]Evaluators:[/bold]")
    for ev in data["evaluators"]:
        console.print(f"  • [cyan]{ev['name']}[/cyan] — {ev['description']}")


if __name__ == "__main__":
    app()
