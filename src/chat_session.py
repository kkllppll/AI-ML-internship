from datetime import datetime, date
from openai import OpenAI, RateLimitError, APIConnectionError, APITimeoutError
import json
import os
import tiktoken
from rich.console import Console
from rich.panel import Panel
from constants import DEFAULT_SYSTEM_PROMPT, VALID_LOG_FORMATS, DEFAULT_MODEL

console = Console()


class ChatSession:

    def __init__(
        self,
        client: OpenAI,
        model: str = DEFAULT_MODEL,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ):
        self.client = client
        self.model = model
        self.messages = [{"role": "system", "content": system_prompt}]
        self.total_tokens = 0
        self.log_entries = []

    def set_system_prompt(self, prompt: str) -> None:
        self.messages[0] = {"role": "system", "content": prompt}

    def send_user_message(self, content: str) -> str:
        console.print("[Assistant is typing...]", style="dim", end="\r")
        full_response = ""
        first_chunk = True

        pending_messages = self.messages + [{"role": "user", "content": content}]

        try:
            stream = self.client.chat.completions.create(
                model=self.model,
                messages=pending_messages,
                stream=True,
            )

            for chunk in stream:
                delta = chunk.choices[0].delta.content
                if delta:
                    if first_chunk:
                        console.print(" " * 30, end="\r")
                        console.print("Assistant: ", style="bold bright_green", end="")
                        first_chunk = False
                    console.print(delta, style="bright_cyan", end="")
                    full_response += delta
            console.print()

        except RateLimitError:
            console.print(
                "\n[Rate limit exceeded. Please wait a bit and try again.]",
                style="bold orange1",
            )
            return ""
        except APITimeoutError:
            console.print(
                "\n[Request timed out. Please try again.]", style="bold orange1"
            )
            return ""
        except APIConnectionError:
            console.print(
                "\n[Connection problem. Please check your internet.]",
                style="bold orange1",
            )
            return ""
        except Exception as e:
            console.print(f"\n[Unknown error: {e}]", style="bold orange1")
            return ""

        self.messages.append({"role": "user", "content": content})
        self.messages.append({"role": "assistant", "content": full_response})
        return full_response

    def count_tokens_for_last_turn(self) -> int:
        encoding = (
            tiktoken.encoding_for_model(self.model)
            if "gpt" in self.model
            else tiktoken.get_encoding("cl100k_base")
        )
        last_user = self.messages[-2]["content"]
        last_assistant = self.messages[-1]["content"]
        tokens = len(encoding.encode(last_user)) + len(encoding.encode(last_assistant))
        self.total_tokens += tokens
        return tokens

    def log_turn(self, tokens_used: int) -> None:
        entry = {
            "timestamp": datetime.now().isoformat(),
            "user": self.messages[-2]["content"],
            "assistant": self.messages[-1]["content"],
            "tokens_used": tokens_used,
            "total_tokens_so_far": self.total_tokens,
        }
        self.log_entries.append(entry)

    def save_log(self, fmt: str = "md") -> None:
        if fmt not in VALID_LOG_FORMATS:
            raise ValueError(
                f"Unsupported log format '{fmt}'. Expected one of {VALID_LOG_FORMATS}."
            )

        os.makedirs("logs", exist_ok=True)
        filename = f"logs/{date.today().isoformat()}.{fmt}"

        if fmt == "json":
            existing = []
            if os.path.exists(filename):
                with open(filename, "r", encoding="utf-8") as f:
                    try:
                        existing = json.load(f)
                    except json.JSONDecodeError:
                        existing = []
            existing.append(
                {
                    "session_started": datetime.now().isoformat(),
                    "system_prompt": self.messages[0]["content"],
                    "turns": self.log_entries,
                }
            )
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(existing, f, ensure_ascii=False, indent=2)
        else:
            with open(filename, "a", encoding="utf-8") as f:
                f.write(f"## Session started {datetime.now().isoformat()}\n\n")
                f.write(f"**System prompt:** {self.messages[0]['content']}\n\n---\n\n")
                for entry in self.log_entries:
                    f.write(f"### {entry['timestamp']}\n\n")
                    f.write(f"**You:** {entry['user']}\n\n")
                    f.write(f"**Assistant:** {entry['assistant']}\n\n")
                    f.write(
                        f"_Tokens used: {entry['tokens_used']} | "
                        f"Total so far: {entry['total_tokens_so_far']}_\n\n---\n\n"
                    )

        console.print(f"[Conversation saved to {filename}]", style="italic gold3")

    def print_summary(self) -> None:
        lines = [
            f"Model used: {self.model}",
            f"Total turns: {len(self.log_entries)}",
            f"Total tokens used: {self.total_tokens}",
        ]

        if self.log_entries:
            avg_tokens = self.total_tokens / len(self.log_entries)
            lines.append(f"Average tokens per turn: {avg_tokens:.1f}")

            start = datetime.fromisoformat(self.log_entries[0]["timestamp"])
            end = datetime.fromisoformat(self.log_entries[-1]["timestamp"])
            lines.append(f"Session duration: {end - start}")

        console.print(
            Panel(
                "\n".join(lines),
                title="Session Summary",
                title_align="left",
                border_style="gold3",
                style="bold white",
            )
        )
