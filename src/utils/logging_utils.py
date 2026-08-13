import json
import os
from datetime import datetime, date
from config.constants import VALID_LOG_FORMATS, LOGS_DIR




# logging utility for chat sessions
def _save_log(messages: list, log_entries: list, fmt: str = "md") -> str:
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
                "system_prompt": messages[0]["content"],
                "turns": log_entries,
            }
        )
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
    else:
        with open(filename, "a", encoding="utf-8") as f:
            f.write(f"## Session started {datetime.now().isoformat()}\n\n")
            f.write(f"**System prompt:** {messages[0]['content']}\n\n---\n\n")
            for entry in log_entries:
                f.write(f"### {entry['timestamp']}\n\n")
                f.write(f"**You:** {entry['user']}\n\n")
                if entry.get("tool_calls"):
                    f.write("**Tool calls:**\n\n")
                    for tc in entry["tool_calls"]:
                        ts = tc.get("timestamp", "")
                        f.write(
                            f"- `{ts}` — `{tc['name']}({tc['args']})` → `{tc['result'][:200]}`\n"
                        )
                    f.write("\n")
                f.write(f"**Assistant:** {entry['assistant']}\n\n")
                f.write(
                    f"_Tokens used: {entry['tokens_used']} | "
                    f"Total so far: {entry['total_tokens_so_far']}_\n\n---\n\n"
                )

    return filename


# logging utility for search sessions (RAG)
def save_search_log(log_entries: list, fmt: str = "md") -> str:
    if fmt not in VALID_LOG_FORMATS:
        raise ValueError(
            f"Unsupported log format '{fmt}'. Expected one of {VALID_LOG_FORMATS}."
        )

    os.makedirs("logs", exist_ok=True)
    filename = f"logs/search_{date.today().isoformat()}.{fmt}"

    if fmt == "json":
        existing = []
        if os.path.exists(filename):
            with open(filename, "r", encoding="utf-8") as f:
                try:
                    existing = json.load(f)
                except json.JSONDecodeError:
                    existing = []
        existing.append(
            {"session_started": datetime.now().isoformat(), "queries": log_entries}
        )
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(existing, f, ensure_ascii=False, indent=2)
    else:
        with open(filename, "a", encoding="utf-8") as f:
            f.write(f"## Session started {datetime.now().isoformat()}\n\n---\n\n")
            for entry in log_entries:
                f.write(f"### {entry['timestamp']}\n\n")
                f.write(f"**Query:** {entry['query']}\n\n")
                f.write("**Top matches:**\n\n")
                for m in entry["matches"]:
                    f.write(f"- {m['title']} (score: {m['score']})\n")
                f.write(f"\n**Answer:** {entry['answer']}\n\n")
                if entry.get("follow_up_question"):
                    f.write(f"**Study Mode — quiz:** {entry['follow_up_question']}\n\n")
                f.write("---\n\n")

    return filename


# logging utility for audio transcription + summary sessions
def save_audio_log(file_path: str, transcript: str, summary: str, mode: str) -> str:
    os.makedirs("logs", exist_ok=True)
    filename = f"logs/audio_{date.today().isoformat()}.md"

    with open(filename, "a", encoding="utf-8") as f:
        f.write(f"## {datetime.now().isoformat()} — {file_path}\n\n")
        f.write(f"**Mode:** {mode}\n\n")
        f.write(f"**Transcript:**\n\n{transcript}\n\n")
        f.write(f"**Summary:**\n\n{summary}\n\n---\n\n")

    return filename


def log_kb_addition(source: str, text: str) -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    filename = f"{LOGS_DIR}/kb_{date.today().isoformat()}.md"
    with open(filename, "a", encoding="utf-8") as f:
        f.write(f"## {datetime.now().isoformat()} — {source}\n\n{text}\n\n---\n\n")