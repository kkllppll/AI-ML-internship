import argparse
from pathlib import Path

from rich.console import Console
from rich.text import Text

from clients.openai_client import get_client
from config.constants import (
    DEFAULT_MODEL,
    DEFAULT_SYSTEM_PROMPT,
    EXIT_COMMANDS,
    SUPPORTED_AUDIO_EXTENSIONS,
)
from agent.session import AgentSession
from audio.transcription import transcribe_audio
from audio.tts import TTSEngine
from utils.logging_utils import log_kb_addition

console = Console()


def parse_args():
    parser = argparse.ArgumentParser(
        description="Capstone CLI assistant: memory, tools, audio/text input."
    )
    parser.add_argument(
        "-model", dest="model", default=DEFAULT_MODEL, help="OpenAI chat model to use."
    )
    parser.add_argument(
        "--voice",
        action="store_true",
        help="Speak assistant replies aloud via ElevenLabs TTS (requires ELEVENLABS_API_KEY).",
    )
    parser.add_argument(
        "-persona",
        dest="persona",
        default=None,
        help="Path to a persona/system-prompt file to start with, "
        "e.g. data/personas/funny.md",
    )
    return parser.parse_args()


def print_help() -> None:
    console.print(
        "\n".join(
            [
                "Commands:",
                "  /update_kb_text        add a fact by typing it",
                "  /update_kb_voice       add a fact from an audio file",
                "  /search <query>        ask GPT to search your knowledge base",
                "  /summarize_session     ask GPT to summarize the conversation",
                "  /change_prompt <text|file>   change the system prompt / persona",
                "  /save_session <name>   save conversation memory to disk",
                "  /load_session <name>   restore a previously saved session",
                "  /retry_last                 resend your last message",
                "  /help                  show this message",
                "  /exit                  end the session",
            ]
        ),
        style="cyan",
    )


def handle_update_kb_text(session: AgentSession) -> None:
    fact = console.input(Text("Please enter your fact: ", style="italic magenta")).strip()
    if not fact:
        console.print("[Empty fact ignored.]", style="dim")
        return
    session.add_to_kb(fact, source="manual_text")
    log_kb_addition("manual_text", fact)
    console.print("[Added to knowledge base.]", style="italic gold3")


def handle_update_kb_voice(session: AgentSession, client, path: str = "") -> None:
    path = path.strip()
    if not path:
        path = console.input(Text("Enter audio file path: ", style="italic magenta")).strip()
    if not path:
        return
    if Path(path).suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
        console.print(
            f"[Unsupported audio format. Expected one of {SUPPORTED_AUDIO_EXTENSIONS}.]",
            style="bold red",
        )
        return
    try:
        transcript = transcribe_audio(path, client)
    except (ValueError, RuntimeError) as e:
        console.print(f"[Error: {e}]", style="bold red")
        return

    console.print(f'[Transcribed: "{transcript}"]', style="dim")
    session.add_to_kb(transcript, source=Path(path).stem)
    log_kb_addition(Path(path).stem, transcript)
    console.print("[Added to knowledge base.]", style="italic gold3")


def run_turn(session: AgentSession, tts: TTSEngine, message: str, voice: bool) -> None:
    reply = session.send_user_message(message)
    if voice and reply:
        audio_path = tts.speak(reply)
        if audio_path:
            console.print(f"[Voice reply saved to {audio_path}]", style="italic gold3")


def main():
    args = parse_args()
    client = get_client()
    tts = TTSEngine()

    system_prompt = DEFAULT_SYSTEM_PROMPT
    if args.persona:
        persona_path = Path(args.persona)
        if persona_path.is_file():
            system_prompt = persona_path.read_text(encoding="utf-8").strip()
        else:
            console.print(
                f"[Persona file '{args.persona}' not found, using default prompt.]",
                style="bold orange1",
            )

    session = AgentSession(client, model=args.model, system_prompt=system_prompt)

    console.print("Capstone Assistant. Type /help for commands.", style="bold cyan")
    if args.voice and not tts.enabled:
        console.print(
            "[--voice was set but ELEVENLABS_API_KEY is missing; "
            "running in text-only mode.]",
            style="dim",
        )
    console.print()

    prompt_label = Text("> You: ", style="bold magenta")

    try:
        while True:
            user_input = console.input(prompt_label).strip()

            if not user_input:
                continue
            if user_input in EXIT_COMMANDS:
                break
            if user_input == "/help":
                print_help()
                continue
            if user_input == "/update_kb_text":
                handle_update_kb_text(session)
                continue
            if user_input.startswith("/update_kb_voice"):
                inline_path = user_input[len("/update_kb_voice"):].strip()
                handle_update_kb_voice(session, client, inline_path)
                continue
            if user_input.startswith("/search"):
                query = user_input[len("/search"):].strip()
                if not query:
                    query = console.input(
                        Text("Search for: ", style="italic magenta")
                    ).strip()

                run_turn(
                    session,
                    tts,
                    f"Please search the knowledge base for: {query}",
                    args.voice,
                )
                continue
            if user_input == "/summarize_session":
                run_turn(
                    session, tts, "Please summarize our conversation so far.", args.voice
                )
                continue
            if user_input.startswith("/change_prompt"):
                new_prompt = user_input[len("/change_prompt"):].strip()
                if not new_prompt:
                    console.print("[Usage: /change_prompt <text or file path>]", style="dim")
                    continue
                session.set_system_prompt(new_prompt)
                console.print("[System prompt updated.]", style="italic gold3")
                continue
            if user_input.startswith("/save_session"):
                name = user_input[len("/save_session"):].strip() or "default"
                filename = session.save_session(name)
                console.print(f"[Session saved to {filename}]", style="italic gold3")
                continue
            if user_input.startswith("/load_session"):
                name = user_input[len("/load_session"):].strip() or "default"
                if session.load_session(name):
                    console.print(f"[Session '{name}' loaded.]", style="italic gold3")
                continue
            if user_input in ("/retry", "/retry_last", "/retry last"):
                session.retry_last()
                continue

            if user_input.startswith("/"):
                console.print(
                    f"[Unknown command '{user_input.split()[0]}'. Type /help for the list.]",
                    style="bold red",
                )
                continue

            run_turn(session, tts, user_input, args.voice)

    except KeyboardInterrupt:
        console.print("\n[Interrupted.]", style="dim")
    finally:
        console.print("Goodbye!", style="bold cyan")