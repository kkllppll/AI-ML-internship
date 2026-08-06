import re
from dataclasses import dataclass
from pathlib import Path
from config.constants import SUPPORTED_EXTENSIONS


@dataclass
class Passage:
    id: int
    title: str
    text: str


def chunk_text(text: str, max_words: int = 250) -> list[str]:

    text = text.strip()
    if not text:
        return []

    sentences = re.split(r"(?<=[.!?])\s+", text)

    chunks: list[str] = []
    current_chunk: list[str] = []
    current_word_count = 0

    for sentence in sentences:
        sentence_words = len(sentence.split())
        if current_word_count + sentence_words > max_words and current_chunk:
            chunks.append(" ".join(current_chunk))
            current_chunk = []
            current_word_count = 0
        current_chunk.append(sentence)
        current_word_count += sentence_words

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks


def load_documents(
    directory: str,
    max_words: int = 250,
) -> list[Passage]:
    passages: list[Passage] = []
    passage_id = 0

    for file in sorted(Path(directory).iterdir()):
        if file.suffix.lower() not in SUPPORTED_EXTENSIONS:
            continue

        text = file.read_text(encoding="utf-8")
        source = file.stem

        chunks = chunk_text(text, max_words)

        for i, chunk_text_content in enumerate(chunks):
            passages.append(
                Passage(
                    id=passage_id,
                    title=f"{source} (chunk {i + 1})",
                    text=chunk_text_content,
                )
            )
            passage_id += 1

    return passages


def corpus_signature(directory: str) -> dict[str, float]:
    return {
        file.name: file.stat().st_mtime
        for file in Path(directory).iterdir()
        if file.suffix.lower() in SUPPORTED_EXTENSIONS
    }
