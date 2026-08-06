import argparse
from pathlib import Path
from rich.console import Console
from rich.text import Text
from clients.openai_client import get_client
from config.constants import EXIT_COMMANDS, CORPUS_PATH
from rag.search_session import SearchSession

console = Console()


def main():

    parser = argparse.ArgumentParser(
        description="CLI-based semantic search assistant (RAG) over a local knowledge base."
    )

    parser.add_argument(
        "--corpus",
        type=str,
        default=CORPUS_PATH,
        help="Path to the knowledge base file.",
    )
    parser.add_argument(
        "--study",
        action="store_true",
        help="Enable Study Mode — ask a follow-up quiz question after each answer.",
    )

    args = parser.parse_args()

    if not Path(args.corpus).is_dir():
        console.print(
            f"[Error: corpus path '{args.corpus}' does not exist or is not a directory]",
            style="bold red",
        )
        return

    client = get_client()

    console.print("[Indexing corpus...]", style="dim")
    try:
        session = SearchSession(client, args.corpus, study_mode=args.study)
    except ValueError as e:
        console.print(f"[Error: {e}]", style="bold red")
        return
    console.print(f"[Indexed {len(session.store)} passages.]", style="dim")

    console.print(
        "Semantic Search CLI. Type 'quit' or 'exit' to end.",
        style="bold cyan",
    )
    if args.study:
        console.print("[Study Mode enabled]", style="italic magenta")
    console.print()

    prompt_label = Text("> You: ", style="bold magenta")

    try:
        while True:
            user_input = console.input(prompt_label)

            if user_input.strip().lower() in EXIT_COMMANDS:
                break

            if not user_input.strip():
                console.print("[Empty query ignored.]", style="dim")
                continue

            matches, answer, follow_up = session.query(user_input)

            console.print("-> Top matches:", style="bold yellow")
            for i, m in enumerate(matches, start=1):
                console.print(
                    f"  [{i}] ({m.score:.3f}) {m.title}: {m.text[:80]}...",
                    style="dim",
                )

            console.print()
            console.print("Assistant: ", style="bold bright_green", end="")
            console.print(answer, style="bright_cyan")
            console.print()

            if follow_up:
                console.print(
                    "Study Mode — quick check: ", style="bold magenta", end=""
                )
                console.print(follow_up, style="italic")
                console.print()
    except KeyboardInterrupt:
        console.print("\n[Interrupted.]", style="dim")
    finally:
        if session.log_entries:
            filename = session.save_log(fmt="md")
            console.print(f"[Search session saved to {filename}]", style="italic gold3")
