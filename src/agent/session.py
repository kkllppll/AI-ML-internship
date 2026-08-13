import json
from datetime import datetime
from pathlib import Path

from openai import OpenAI, RateLimitError, APIConnectionError, APITimeoutError
from rich.console import Console

from config.constants import (
    DEFAULT_MODEL,
    DEFAULT_SYSTEM_PROMPT,
    EMBEDDING_DIM,
    MAX_TOOL_CALL_ITERATIONS,
    KB_INDEX_PATH,
    KB_METADATA_PATH,
    SESSIONS_DIR,
)
from rag.vector_store import VectorStore
from rag.embeddings import get_embedding, get_embeddings_batch
from rag.corpus import chunk_text
from agent.tools import AVAILABLE_FUNCTIONS, _SESSION_AWARE_FUNCTIONS, TOOLS_SCHEMA



console = Console()


class AgentSession:
    def __init__(
        self,
        client: OpenAI,
        model: str = DEFAULT_MODEL,
        system_prompt: str = DEFAULT_SYSTEM_PROMPT,
    ):
        self.client = client
        self.model = model
        self.messages = [{"role": "system", "content": system_prompt}]
        self._last_user_message = None  


        self.kb = VectorStore.load_or_empty(KB_INDEX_PATH, KB_METADATA_PATH, dim=EMBEDDING_DIM)


    def set_system_prompt(self, prompt_or_path: str) -> None:
        candidate_path = Path(prompt_or_path)
        looks_like_path = candidate_path.suffix in (".md", ".txt") or "/" in prompt_or_path or "\\" in prompt_or_path
        if candidate_path.is_file():
            prompt = candidate_path.read_text(encoding="utf-8").strip()
        else:
            if looks_like_path:
                console.print(
                    f"[Warning: '{prompt_or_path}' looks like a file path but "
                    "wasn't found. Using it as literal prompt text instead.]",
                    style="bold orange1",
                )
            prompt = prompt_or_path
        self.messages[0] = {"role": "system", "content": prompt}


    def add_to_kb(self, text: str, source: str) -> None:
        chunks = chunk_text(text)
        if not chunks:
            return
        embeddings = get_embeddings_batch(chunks, self.client)
        next_id = len(self.kb)
        items = [
            (next_id + i, f"{source} (chunk {i + 1})" if len(chunks) > 1 else source, chunk, emb)
            for i, (chunk, emb) in enumerate(zip(chunks, embeddings))
        ]
        self.kb.add_many(items)
        self.kb.save(KB_INDEX_PATH, KB_METADATA_PATH)



    def send_user_message(self, content: str) -> str:
        self.messages.append({"role": "user", "content": content})
        self._last_user_message = content

        for _ in range(MAX_TOOL_CALL_ITERATIONS):
            console.print("[Assistant is typing...]", style="dim", end="\r")
            try:
                stream = self.client.chat.completions.create(
                    model=self.model,
                    messages=self.messages,
                    tools=TOOLS_SCHEMA,
                    stream=True,
                )
            except (RateLimitError, APITimeoutError, APIConnectionError) as e:
                console.print(f"\n[API error: {e}]", style="bold orange1")
                self.messages.pop()
                return ""
            except Exception as e:
                console.print(f"\n[Unexpected error: {e}]", style="bold orange1")
                self.messages.pop()
                return ""

            result = self._consume_stream(stream)

            if result["finish_reason"] != "tool_calls":
                self.messages.append(
                    {"role": "assistant", "content": result["content"]}
                )
                return result["content"] or ""


            self.messages.append(
                {
                    "role": "assistant",
                    "content": result["content"],
                    "tool_calls": result["tool_calls"],
                }
            )
            self._execute_tool_calls(result["tool_calls"])

        console.print(
            "\n[Too many tool calls in a row, aborting.]", style="bold orange1"
        )
        return ""

    def _consume_stream(self, stream) -> dict:
        content = ""
        tool_calls: dict[int, dict] = {}
        finish_reason = None
        first_text_chunk = True

        for chunk in stream:
            choice = chunk.choices[0]
            delta = choice.delta

            if choice.finish_reason:
                finish_reason = choice.finish_reason

            if delta.content:
                if first_text_chunk:
                    console.print(" " * 30, end="\r")
                    console.print("Assistant: ", style="bold bright_green", end="")
                    first_text_chunk = False
                console.print(delta.content, style="bright_cyan", end="")
                content += delta.content

            if delta.tool_calls:
                for tc_delta in delta.tool_calls:
                    entry = tool_calls.setdefault(
                        tc_delta.index,
                        {
                            "id": None,
                            "type": "function",
                            "function": {"name": "", "arguments": ""},
                        },
                    )
                    if tc_delta.id:
                        entry["id"] = tc_delta.id
                    if tc_delta.function and tc_delta.function.name:
                        entry["function"]["name"] += tc_delta.function.name
                    if tc_delta.function and tc_delta.function.arguments:
                        entry["function"]["arguments"] += tc_delta.function.arguments

        if content:
            console.print()
        else:
            console.print(" " * 30, end="\r")

        ordered_tool_calls = [tool_calls[i] for i in sorted(tool_calls)]
        return {
            "finish_reason": finish_reason,
            "content": content or None,
            "tool_calls": ordered_tool_calls or None,
        }

    def _execute_tool_calls(self, tool_calls: list[dict]) -> None:
        for tc in tool_calls:
            name = tc["function"]["name"]
            raw_args = tc["function"]["arguments"]

            try:
                args = json.loads(raw_args) if raw_args else {}
            except json.JSONDecodeError:
                result = "Error: invalid arguments from model"
                args = {}
            else:
                func = AVAILABLE_FUNCTIONS.get(name)
                if func is None:
                    result = f"Error: unknown function '{name}'"
                else:
                    try:
                        if name in _SESSION_AWARE_FUNCTIONS:
                            result = func(**args, session=self)
                        else:
                            result = func(**args)
                    except TypeError as e:
                        result = f"Error: bad arguments for '{name}': {e}"

            console.print(
                f"[Tool call: {name}({args}) -> {str(result)[:100]}]",
                style="dim yellow",
            )
            self.messages.append(
                {
                    "role": "tool",
                    "tool_call_id": tc["id"],
                    "content": str(result),
                }
            )


    def retry_last(self) -> str:
        if self._last_user_message is None:
            console.print("[Nothing to retry yet.]", style="dim")
            return ""

        while self.messages and self.messages[-1]["role"] != "system":
            if self.messages[-1]["role"] == "user":
                self.messages.pop()
                break
            self.messages.pop()
        return self.send_user_message(self._last_user_message)


    def save_session(self, name: str) -> str:
        Path(SESSIONS_DIR).mkdir(exist_ok=True)
        filename = f"{SESSIONS_DIR}/{name}.json"
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(
                {
                    "model": self.model,
                    "messages": self.messages,
                    "saved_at": datetime.now().isoformat(),
                },
                f,
                ensure_ascii=False,
                indent=2,
            )
        return filename

    def load_session(self, name: str) -> bool:
        filename = f"{SESSIONS_DIR}/{name}.json"
        if not Path(filename).exists():
            console.print(f"[No saved session named '{name}']", style="bold red")
            return False
        with open(filename, encoding="utf-8") as f:
            data = json.load(f)
        self.model = data.get("model", self.model)
        self.messages = data["messages"]
        return True