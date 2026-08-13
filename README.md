# Multi-Turn CLI Chat with Streaming, Token Counting & Logging

A multi-turn CLI chat assistant using GPT-4o-mini. The model can respond
directly in plain text, or decide on its own to call one of several
registered Python tools (math solver, topic explainer, quiz generator,
Wikipedia lookup, and a simulated reference lookup) — the assistant chooses
this automatically per message, no manual mode switch required.


# Semantic Search CLI (RAG) — Local Knowledge Base Assistant

A CLI-based semantic search assistant using GPT-4o-mini and OpenAI
embeddings. It retrieves the most relevant passages from a local document
collection and uses the model to synthesize a grounded, source-cited
answer — a small end-to-end RAG (retrieval-augmented generation) pipeline.




## Setup

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Create a `.env` file in the project root:
   ```
   OPENAI_API_KEY=your_key_here
   ```
   (See `.env.example` for the expected format.)

3. Place your knowledge base (`.md` or `.txt` files) in the `data/`
   directory. Six example files on software-engineering topics (SOLID
   principles, dependency injection, design patterns, Git workflow, REST
   APIs, testing) are included.



## Usage

Run with the default system prompt ("You are a personal tutor."):
```bash
python src/main.py
```

Run with a custom system prompt:
```bash
python src/main.py -prompt "You are a math tutor. Explain concepts, ask follow-up questions, and check understanding."
```


Run with a custom corpus path:
```bash
python src/main.py --corpus path/to/your/docs
```

Enable Study Mode (asks a follow-up quiz question after each answer):
```bash
python src/main.py --study
```


Type `quit` or `exit` to end the session. On exit, the conversation is saved
to `logs/{today's date}.md` and a session summary is printed.

## How it works

1. Every user message is sent to the model along with a list of available
   tools (`tools.py`). The model decides for itself, per turn, whether to
   answer directly or call one or more tools.
2. If the model requests a tool call, the app parses the arguments,
   executes the matching Python function, and sends the result back to the
   model so it can produce a final natural-language reply.
3. A single user message can trigger **multiple tool calls in the same
   turn** (e.g. "calculate 7 * 8 and explain gravity" calls both
   `calculate` and `explain`).
4. A safety limit (`MAX_TOOL_CALL_ITERATIONS = 5`) prevents infinite tool-call loops.
5. `stream=False` is used deliberately: streaming tool-call arguments means
   reassembling partial JSON from chunks, which adds complexity with no
   real benefit for this use case.

## Available tools

 Tool - Description 

 `calculate(expr)` - Safely evaluates a math expression (e.g. `"5 * (2 + 3)"`) using a whitelisted AST parser — no `eval()`, so arbitrary code cannot be executed. 
 `explain(topic)`  - Asks the LLM (a separate, tool-free call) to explain a topic in 2-3 simple sentences. 
 `generate_quiz(theme, difficulty)` - Generates a 3-question quiz on a topic at easy/medium/hard difficulty. 
 `fake_lookup(query)` - Returns simulated placeholder data, standing in for a real encyclopedia/database call. 
 `search_wikipedia(query)` - Looks up a real, short Wikipedia summary using the `wikipedia-api` package. 



### Example prompts to try

What's 15 * (3 + 2)?
Explain photosynthesis in simple terms.
Create a quiz about the solar system, hard difficulty.
Look up black holes on Wikipedia.
Do a fake lookup for "quantum computing".
Calculate 7 * 8 and also explain gravity at the same time.
Hi, how are you today?

The last prompt intentionally has no math or topic in it — the model should
reply in plain text without calling any tool, showing that tool use is
decided by the model, not forced by the app.

## Token counting method

Token counts are computed locally with `tiktoken`.


## Logging

Every turn is appended to `logs/{today's date}.md` (or `.json`, if
`save_log(fmt="json")` is used), including:
- the user's message
- any tool calls made during that turn, each with its own timestamp,
  arguments, and (truncated) result
- the assistant's final reply
- tokens used for that turn and the running total

Logging is append-based for `.md` (keeps growing across sessions on the
same day) and read-modify-write for `.json` (one array entry per session).



## How it works

1. On startup, all `.md`/`.txt` files in the corpus directory are split
   into ~250-word chunks at sentence boundaries (`corpus.py`), embedded via
   OpenAI's `text-embedding-3-small` (`embeddings.py`), and stored in a
   local FAISS index (`vector_store.py`).
2. A `manifest.json` fingerprint (filename + modified time for every
   corpus file) is saved alongside the index. On the next run, if the
   fingerprint still matches the corpus directory, the existing index is
   loaded directly instead of being rebuilt — re-indexing only happens
   when the corpus actually changes.
3. Each user query is embedded and compared against the index using
   cosine similarity (via normalized inner product) to find the top-N most
   relevant chunks.
4. The top matches are concatenated into a context block and sent to GPT
   with an instruction to answer **only** from that context and cite which
   source number(s) it used.
5. In Study Mode, a second GPT call generates one follow-up quiz question
   based on the same retrieved context.

## Storage — how the vector index is persisted

Everything lives under `storage/`, as three files that work together:

 File - Contains - Notes 

 `index.faiss` - The embedding vectors, in FAISS's binary format - Positions map 1:1 to positions in `metadata.json` 
 `metadata.json` - `{id, title, text}` for each chunk, same order as the vectors - Translates a FAISS match (a vector position) back into readable text 
 `manifest.json` - `{filename: last_modified_time}` for every corpus file at last index time - Used only to decide whether re-indexing is needed 

`index.faiss` and `metadata.json` are always written and read together
(`VectorStore.save` / `VectorStore.load`), since a mismatch between them
would silently return the wrong text for a matched vector.

### Example prompts to try

What is the Single Responsibility Principle?
How does dependency injection relate to the Dependency Inversion Principle?
What's the difference between a mock and a stub?
When should I use `--force-with-lease` instead of `--force`?
What does REST stand for and what does idempotent mean?



## Error handling

The app handles the following failure cases gracefully, without crashing:
- Missing `OPENAI_API_KEY` (checked at startup)
- Non-existent or invalid `--corpus` path (checked before indexing)
- Empty corpus directory (no supported files found)
- Empty/whitespace-only documents (skipped during chunking)
- Rate limiting (`429`)
- Request timeouts
- Connection failures
- Invalid or malformed tool-call arguments returned by the model
- Unknown/unregistered tool names
- Division by zero and other math errors in `calculate`
- Wikipedia pages that don't exist or have no summary
- Interruption via `Ctrl+C` (log is still saved before exit)


## Project structure


```
.
├── src/
│   ├── assistant/               # task2
│   ├── app.py                # CLI application logic
│   ├── main.py                # Application entry point
│   ├── clients/
│   │   └── openai_client.py   # OpenAI client initialization
│   ├── config/
│   │   └── constants.py       # Shared constants
│   ├── rag/
│   │   ├── corpus.py          # Loading + chunking
│   │   ├── embeddings.py      # Embedding calls
│   │   ├── vector_store.py    # FAISS vector store abstraction
│   │   └── search_session.py  # RAG orchestration
│   └── utils/
│       └── logging_utils.py   # Log persistence (md / json)
├── data/                       # Knowledge base source files (.md / .txt)
├── storage/                    # Persisted index (index.faiss, metadata.json, manifest.json)
├── logs/                       # Generated search session logs (.md / .json)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```



---

# Task 4 — Audio Transcription & Summarization

Extends the RAG pipeline with voice input. Type `file: <path>` (or
`file: a.mp3; b.mp3` for multiple) inside the Task 3 CLI to transcribe
an audio file via Whisper (`whisper-1`) and summarize it with GPT.

```bash
python src/main.py --mode extract_keywords   # summary | extract_keywords | generate_title | qna
python src/main.py --timestamps               # show [MM:SS] segment timestamps
```

The transcript is chunked and added to the same FAISS index as the text
corpus, so voice notes become searchable alongside written documents.
Transcript + summary are logged to `logs/audio_{date}.md`.

---

# Task 5 — Capstone: Modular RAG Agent with Voice, Search & Summarization

Combines Tasks 1–4 into one CLI agent: real memory, **streaming +
simultaneous tool calling**, a growable knowledge base (text or voice),
session save/load, personas, and optional TTS.

```bash
python src/main.py -model gpt-4o -persona data/personas/funny.md --voice
```

| Command | Description |
|---|---|
| `/update_kb_text` | Add a fact by typing it |
| `/update_kb_voice [path]` | Add a fact from audio — inline path or interactive prompt |
| `/search <query>` / `/summarize_session` | Routed through GPT function calling, not called directly |
| `/change_prompt <text\|file>` | Change system prompt / persona |
| `/save_session <name>` / `/load_session <name>` | Persist and restore full conversation memory |
| `/retry` / `/retry_last` | Resend last message |

**Streaming + tools**: OpenAI sends tool calls as fragmented deltas during
streaming (name and JSON arguments arrive in pieces across chunks).
`AgentSession._consume_stream()` accumulates these into the same shape a
non-streaming response has, so the tool-execution logic stays identical
to Task 2 — no duplication.


`assistant/`, `rag/search_session.py`, and `audio/summarization.py` from
earlier tasks are intentionally left unused by Task 5's entrypoint
(`app.py`), kept in case later tasks build on them.