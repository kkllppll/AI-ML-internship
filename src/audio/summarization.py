from openai import OpenAI
from config.constants import DEFAULT_MODEL, SUMMARY_SYSTEM_PROMPT

_MODE_INSTRUCTIONS = {
    "summary": (
        "Summarize the following transcript in 2-4 sentences, "
        "capturing the main ideas."
    ),
    "extract_keywords": (
        "Extract 5-10 key terms or short phrases from the following "
        "transcript, as a comma-separated list."
    ),
    "generate_title": (
        "Suggest one short, descriptive title (under 10 words) for the "
        "following transcript."
    ),
    "qna": (
        "Generate 3 question-and-answer pairs based on the key points in "
        "the following transcript, formatted as 'Q: ... A: ...'."
    ),
}


def summarize_transcript(transcript: str, client: OpenAI, mode: str = "summary") -> str:
    if mode not in _MODE_INSTRUCTIONS:
        raise ValueError(
            f"Unknown summary mode '{mode}'. Expected one of {sorted(_MODE_INSTRUCTIONS)}."
        )
    instruction = _MODE_INSTRUCTIONS[mode]
    prompt = f"{instruction}\n\nTranscript:\n{transcript}"

    response = client.chat.completions.create(
        model=DEFAULT_MODEL,
        messages=[
            {"role": "system", "content": SUMMARY_SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
    )
    return response.choices[0].message.content
