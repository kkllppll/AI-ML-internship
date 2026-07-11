import os
import argparse
from dotenv import load_dotenv
from openai import OpenAI
from rich.console import Console
from rich.text import Text
from chat_session import ChatSession



console = Console()
EXIT_COMMANDS = {"quit", "exit"}


def main():

    load_dotenv()
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        raise EnvironmentError("OPENAI_API_KEY not found. Please check your .env file.")

    client = OpenAI(api_key=api_key)

    parser = argparse.ArgumentParser(
        description="Multi-turn CLI chat with streaming, token tracking, and logging."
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

    console.print("Multi-turn CLI Chat. Type 'quit' or 'exit' to end the session.", style="bold cyan")
    console.print()

    prompt_label = Text("> You: ", style="bold magenta")

    while True:
        user_input = console.input(prompt_label)

        if user_input.strip().lower() in EXIT_COMMANDS:
            session.save_log(fmt="md")
            session.print_summary()
            break

        if not user_input.strip():
            console.print("[Empty message ignored. Please type something.]", style="dim")
            continue

        session.add_user_message(user_input)
        response = session.stream_response()


        if response:
            tokens = session.count_tokens_for_last_turn()
            session.log_turn(tokens)
            console.print(f"[Tokens used: {tokens} | Total so far: {session.total_tokens}]", style="dim")
            console.print()