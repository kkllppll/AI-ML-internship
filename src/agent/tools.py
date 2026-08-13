from rag.embeddings import get_embedding


def semantic_search(query: str, session) -> str:
    if len(session.kb) == 0:
        return "The knowledge base is currently empty."

    query_embedding = get_embedding(query, session.client)
    results = session.kb.search(query_embedding, top_n=3)

    if not results:
        return "No relevant information found in the knowledge base."

    return "\n".join(
        f"[{r.score:.3f}] ({r.title}) {r.text}" for r in results
    )


def summarize_session(session) -> str:
    turns = [
        f"{m['role']}: {m['content']}"
        for m in session.messages
        if m.get("role") in ("user", "assistant") and m.get("content")
    ]
    if not turns:
        return "There is nothing to summarize yet."

    conversation_text = "\n".join(turns)
    response = session.client.chat.completions.create(
        model=session.model,
        messages=[
            {
                "role": "system",
                "content": "Summarize the following conversation as clear, "
                "concise bullet points covering the key facts discussed "
                "and questions asked.",
            },
            {"role": "user", "content": conversation_text},
        ],
    )
    return response.choices[0].message.content


TOOLS_SCHEMA = [
    {
        "type": "function",
        "function": {
            "name": "semantic_search",
            "description": (
                "Searches the user's vector knowledge base and returns "
                "the most relevant snippet(s). Use this whenever the "
                "user asks about something they may have told you or "
                "added to their knowledge base earlier."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "The search question",
                    }
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "summarize_session",
            "description": "Summarizes the current chat session",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]

AVAILABLE_FUNCTIONS = {
    "semantic_search": semantic_search,
    "summarize_session": summarize_session,
}

_SESSION_AWARE_FUNCTIONS = {"semantic_search", "summarize_session"}