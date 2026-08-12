import argparse
from pathlib import Path
from openai import OpenAI
from rich.console import Console
from rich.text import Text
from clients.openai_client import get_client
from config.constants import (
    EXIT_COMMANDS,
    CORPUS_PATH,
    SUMMARY_MODES,
    DEFAULT_SUMMARY_MODE,
)
from rag.search_session import SearchSession
from audio.transcription import (
    transcribe_audio,
    transcribe_audio_with_segments,
    format_segments,
)
from audio.summarization import summarize_transcript
from utils.logging_utils import save_audio_log

console = Console()


def _is_audio_command(user_input: str) -> list[str] | None:
    prefix = "file:"
    stripped = user_input.strip()
    if not stripped.lower().startswith(prefix):
        return None

    raw_paths = stripped[len(prefix) :].strip()
    return [p.strip() for p in raw_paths.split(";") if p.strip()]


def handle_audio_input(
    file_path: str,
    client: OpenAI,
    session: SearchSession,
    mode: str,
    show_timestamps: bool = False,
) -> None:
    console.print(f"[Transcribing '{file_path}'...]", style="dim")
    try:
        if show_timestamps:
            segments = transcribe_audio_with_segments(file_path, client)
            transcript = " ".join(seg["text"] for seg in segments)
        else:
            transcript = transcribe_audio(file_path, client)
            segments = None
    except (ValueError, RuntimeError) as e:
        console.print(f"[Error: {e}]", style="bold red")
        return

    console.print()
    console.print("-> Whisper Transcript:", style="bold yellow")
    if segments:
        console.print(format_segments(segments), style="dim")
    else:
        console.print(transcript, style="dim")
    console.print()

    current_mode = mode
    while True:
        summary = summarize_transcript(transcript, client, mode=current_mode)
        console.print(f"-> GPT Summary ({current_mode}):", style="bold yellow")
        console.print(summary, style="bright_cyan")
        console.print()

        retry_choice = console.input(
            Text(
                "Retry with a different mode? Enter a mode "
                f"({sorted(SUMMARY_MODES)}) or press Enter to continue: ",
                style="italic magenta",
            )
        ).strip()

        if not retry_choice:
            break
        if retry_choice not in SUMMARY_MODES:
            console.print(
                f"[Unknown mode '{retry_choice}', keeping previous summary.]",
                style="bold red",
            )
            break
        current_mode = retry_choice

    session.index_transcript(transcript, source_label=Path(file_path).stem)
    console.print("[Transcript added to search index.]", style="italic gold3")

    log_filename = save_audio_log(file_path, transcript, summary, current_mode)
    console.print(f"[Audio session saved to {log_filename}]", style="italic gold3")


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
    parser.add_argument(
        "--mode",
        type=str,
        default=DEFAULT_SUMMARY_MODE,
        choices=sorted(SUMMARY_MODES),
        help="Audio summarization mode (used with 'file: <path>' commands).",
    )
    parser.add_argument(
        "--timestamps",
        action="store_true",
        help="Show approximate timestamps for each transcript segment.",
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
    console.print(
        "Type 'file: <path>' (or 'file: a.mp3; b.mp3' for multiple) to "
        "transcribe and summarize audio.",
        style="cyan",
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

            audio_paths = _is_audio_command(user_input)
            if audio_paths is not None:
                for audio_path in audio_paths:
                    handle_audio_input(
                        audio_path,
                        client,
                        session,
                        mode=args.mode,
                        show_timestamps=args.timestamps,
                    )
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
