# Multi-Turn CLI Chat with Streaming, Token Counting & Logging

A multi-turn CLI chat assistant using GPT-4o-mini. The model can respond
directly in plain text, or decide on its own to call one of several
registered Python tools (math solver, topic explainer, quiz generator,
Wikipedia lookup, and a simulated reference lookup) — the assistant chooses
this automatically per message, no manual mode switch required.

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

## Usage

Run with the default system prompt ("You are a personal tutor."):
```bash
python src/main.py
```

Run with a custom system prompt:
```bash
python src/main.py -prompt "You are a math tutor. Explain concepts, ask follow-up questions, and check understanding."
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



## Error handling

The app handles the following failure cases gracefully, without crashing:
- Missing `OPENAI_API_KEY` (checked at startup)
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
│ ├── app.py             # CLI application logic
│ ├── chat_session.py    # ChatSession class
│ ├──main.py            # Application entry point
│ ├──logging_utils.py    # Log persistence (md / json)
│ └──tools.py            # Tool functions and their schemas for the model
├── logs/                # Generated conversation logs (.md / .json)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```