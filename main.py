"""
Multimodal Fraud Investigation Assistant - CLI entry point.

Usage:
    python main.py "Investigate transaction TXN-000123 for possible fraud"
    python main.py "What does our policy say about impossible travel?"
    python main.py --interactive
"""
import argparse
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel

from src.rag.pipeline import run_investigation

console = Console()


def print_result(result: dict, show_evidence: bool):
    console.print(Panel.fit(f"[bold]Question:[/bold] {result['question']}", style="cyan"))

    if show_evidence:
        console.print("\n[bold yellow]--- Retrieved Evidence ---[/bold yellow]")
        for item in result["evidence_bundle"].items:
            console.print(
                f"[dim]({item.source_type})[/dim] [bold]{item.source_name}[/bold] "
                f"(score={item.relevance_score:.4f})"
            )
        console.print()

    console.print("[bold green]--- Fraud Investigation Report ---[/bold green]")
    console.print(Markdown(result["report"]))


def main():
    parser = argparse.ArgumentParser(description="Multimodal Fraud Investigation Assistant")
    parser.add_argument("question", nargs="?", help="Investigator question / case to investigate")
    parser.add_argument("--interactive", action="store_true", help="Run in interactive REPL mode")
    parser.add_argument("--show-evidence", action="store_true",
                         help="Print the raw retrieved evidence list before the report")
    args = parser.parse_args()

    if args.interactive:
        console.print("[bold]Multimodal Fraud Investigation Assistant[/bold] "
                       "(type 'exit' to quit)\n")
        while True:
            question = console.input("[bold cyan]Investigator > [/bold cyan]")
            if question.strip().lower() in {"exit", "quit"}:
                break
            if not question.strip():
                continue
            result = run_investigation(question)
            print_result(result, show_evidence=args.show_evidence)
            console.print()
    elif args.question:
        result = run_investigation(args.question)
        print_result(result, show_evidence=args.show_evidence)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
