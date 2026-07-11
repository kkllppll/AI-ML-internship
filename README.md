# Multi-Turn CLI Chat with Streaming, Token Counting & Logging

A multi-turn СLI chat interface using GPT-4o mini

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

## Example prompts to try

- **Explain**: "Explain overfitting in simple terms."
- **Quiz me**: "Ask me questions to test my Python knowledge."
- **Compare**: "Compare supervised and unsupervised learning."
- **Summarize**: "Summarize this paragraph: ..."

## Token counting method

Token counts are computed locally with `tiktoken`.

## Error handling

The app handles the following failure cases gracefully, without crashing:
- Missing `OPENAI_API_KEY` (checked at startup)
- Rate limiting (`429`)
- Request timeouts
- Connection failures

## Project structure

```
.
├── src/
│ ├── app.py             # CLI application logic
│ ├── chat_session.py    # ChatSession class
│ └── main.py            # Application entry point
├── logs/                # Generated conversation logs (.md / .json)
├── requirements.txt
├── .env.example
├── .gitignore
└── README.md
```