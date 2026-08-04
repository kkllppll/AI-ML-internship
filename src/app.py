import argparse
from rich.console import Console
from rich.text import Text
from chat_session import ChatSession
from openai_client import get_client
from constants import EXIT_COMMANDS

console = Console()


def main():

    client = get_client()

    parser = argparse.ArgumentParser(
        description="Multi-turn CLI chat with tool/function calling, token tracking, and logging."
    )

    parser.add_argument(
        "-prompt",
        type=str,
        default=None,
        help="Custom system prompt to override the default assistant behavior.",
    )
    args = parser.parse_args()

    if args.prompt is not None and not args.prompt.strip():
        raise ValueError("System prompt cannot be empty or contain only whitespace.")

    session = ChatSession(client)
    if args.prompt:
        session.set_system_prompt(args.prompt.strip())

    console.print(
        "Multi-turn CLI Chat. Type 'quit' or 'exit' to end the session.",
        style="bold cyan",
    )
    console.print()

    prompt_label = Text("> You: ", style="bold magenta")

    try:
        while True:
            user_input = console.input(prompt_label)

            if user_input.strip().lower() in EXIT_COMMANDS:
                break

            if not user_input.strip():
                console.print(
                    "[Empty message ignored. Please type something.]", style="dim"
                )
                continue

            response = session.send_user_message(user_input)

            if response:
                tokens = session.count_tokens_for_last_turn()
                session.log_turn(tokens)
                console.print(
                    f"[Tokens used: {tokens} | Total so far: {session.total_tokens}]",
                    style="dim",
                )
                console.print()
    except KeyboardInterrupt:
        console.print("\n[Interrupted — saving log before exit.]", style="dim")
    finally:
        session.save_log(fmt="md")
        session.print_summary()
