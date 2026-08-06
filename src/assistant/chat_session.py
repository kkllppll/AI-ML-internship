from datetime import datetime
from openai import OpenAI, RateLimitError, APIConnectionError, APITimeoutError
import json
import tiktoken
from rich.console import Console
from rich.panel import Panel
from config.constants import (
    DEFAULT_SYSTEM_PROMPT,
    DEFAULT_MODEL,
    MAX_TOOL_CALL_ITERATIONS,
)
from assistant.tools import AVAILABLE_FUNCTIONS, _CLIENT_AWARE_FUNCTIONS, TOOLS_SCHEMA
from utils.logging_utils import _save_log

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

        self._last_user_content = ""
        self._last_assistant_content = ""
        self._last_tool_calls = []

    def set_system_prompt(self, prompt: str) -> None:
        self.messages[0] = {"role": "system", "content": prompt}

    def send_user_message(self, content: str) -> str:
        console.print("[Assistant is typing...]", style="dim", end="\r")

        self.messages.append({"role": "user", "content": content})
        self._last_user_content = content
        self._last_assistant_content = ""
        self._last_tool_calls = []

        for _ in range(MAX_TOOL_CALL_ITERATIONS):
            response = self._call_llm()
            if response is None:
                self.messages.pop()
                return ""

            choice = response.choices[0]
            msg = choice.message

            if choice.finish_reason != "tool_calls":
                self._print_assistant_message(msg.content)
                self.messages.append({"role": "assistant", "content": msg.content})
                self._last_assistant_content = msg.content
                return msg.content

            console.print(" " * 30, end="\r")
            self.messages.append(msg.model_dump(exclude_unset=True))
            self._handle_tool_calls(msg.tool_calls)

        console.print(
            "\n[Too many tool calls in a row, aborting.]", style="bold orange1"
        )
        self._last_assistant_content = "[aborted: too many tool calls]"
        return ""

    def _call_llm(self):
        try:
            return self.client.chat.completions.create(
                model=self.model,
                messages=self.messages,
                tools=TOOLS_SCHEMA,
                stream=False,
            )
        except RateLimitError as e:
            self._print_api_error(e)
            return None
        except APITimeoutError as e:
            self._print_api_error(e)
            return None
        except APIConnectionError as e:
            self._print_api_error(e)
            return None
        except Exception as e:
            self._print_api_error(e)
            return None

    def _handle_tool_calls(self, tool_calls) -> None:
        for tool_call in tool_calls:
            name = tool_call.function.name
            raw_args = tool_call.function.arguments

            try:
                args = json.loads(raw_args)
            except json.JSONDecodeError:
                result = "Error: invalid arguments from model"
                args = {}
            else:
                func = AVAILABLE_FUNCTIONS.get(name)
                if func is None:
                    result = f"Error: unknown function '{name}'"
                else:
                    try:
                        if name in _CLIENT_AWARE_FUNCTIONS:
                            result = func(**args, client=self.client)
                        else:
                            result = func(**args)
                    except TypeError as e:
                        result = f"Error: bad arguments for '{name}': {e}"

            call_timestamp = datetime.now().isoformat()
            console.print(
                f"[Tool call: {name}({args}) -> {str(result)[:100]}]",
                style="dim yellow",
            )
            self._last_tool_calls.append(
                {
                    "name": name,
                    "args": args,
                    "result": str(result),
                    "timestamp": call_timestamp,
                }
            )

            self.messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": str(result),
                }
            )

    def _print_api_error(self, e: Exception) -> None:
        if isinstance(e, RateLimitError):
            console.print(
                "\n[Rate limit exceeded. Please wait a bit and try again.]",
                style="bold orange1",
            )
        elif isinstance(e, APITimeoutError):
            console.print(
                "\n[Request timed out. Please try again.]", style="bold orange1"
            )
        elif isinstance(e, APIConnectionError):
            console.print(
                "\n[Connection problem. Please check your internet.]",
                style="bold orange1",
            )
        else:
            console.print(f"\n[Unknown error: {e}]", style="bold orange1")

    def _print_assistant_message(self, content: str) -> None:
        console.print(" " * 30, end="\r")
        console.print("Assistant: ", style="bold bright_green", end="")
        console.print(content, style="bright_cyan")

    # streaming response path kept from task 1
    def _send_streaming(self, content: str) -> str:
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
        except (RateLimitError, APITimeoutError, APIConnectionError) as e:
            self._print_api_error(e)
            return ""
        except Exception as e:
            self._print_api_error(e)
            return ""

        self.messages.append({"role": "user", "content": content})
        self.messages.append({"role": "assistant", "content": full_response})
        self._last_user_content = content
        self._last_assistant_content = full_response
        self._last_tool_calls = []
        return full_response

    def count_tokens_for_last_turn(self) -> int:
        encoding = (
            tiktoken.encoding_for_model(self.model)
            if "gpt" in self.model
            else tiktoken.get_encoding("cl100k_base")
        )

        tokens = len(encoding.encode(self._last_user_content))
        tokens += len(encoding.encode(self._last_assistant_content or ""))
        for tc in self._last_tool_calls:
            tokens += len(encoding.encode(str(tc.get("result", ""))))

        self.total_tokens += tokens
        return tokens

    def log_turn(self, tokens_used: int) -> None:
        entry = {
            "timestamp": datetime.now().isoformat(),
            "user": self._last_user_content,
            "assistant": self._last_assistant_content,
            "tool_calls": self._last_tool_calls,
            "tokens_used": tokens_used,
            "total_tokens_so_far": self.total_tokens,
        }
        self.log_entries.append(entry)

    def save_log(self, fmt: str = "md") -> None:
        filename = _save_log(self.messages, self.log_entries, fmt)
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
