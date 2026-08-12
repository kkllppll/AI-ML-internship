import json
from datetime import datetime
from openai import OpenAI
from config.constants import (
    DEFAULT_MODEL,
    RAG_SYSTEM_PROMPT,
    TOP_N_MATCHES,
    STORAGE_DIR,
    FAISS_INDEX,
    METADATA_FILE,
    MANIFEST_FILE,
)
from rag.corpus import chunk_text, load_documents, corpus_signature
from rag.embeddings import get_embedding, get_embeddings_batch
from rag.vector_store import VectorStore, SearchResult
from utils.logging_utils import save_search_log
from pathlib import Path


class SearchSession:
    def __init__(self, client: OpenAI, corpus_path: str, study_mode: bool = False):
        self.client = client
        self.study_mode = study_mode
        self.log_entries = []

        Path(STORAGE_DIR).mkdir(exist_ok=True)

        current_signature = corpus_signature(corpus_path)

        if self._index_is_fresh(current_signature):
            self.store = VectorStore.load(FAISS_INDEX, METADATA_FILE)
        else:
            self._index_corpus(corpus_path)
            self.store.save(FAISS_INDEX, METADATA_FILE)
            self._save_manifest(current_signature)

    def _index_is_fresh(self, current_signature: dict[str, float]) -> bool:
        if not Path(FAISS_INDEX).exists() or not Path(MANIFEST_FILE).exists():
            return False

        with open(MANIFEST_FILE, encoding="utf-8") as f:
            saved_signature = json.load(f)

        return saved_signature == current_signature

    def _save_manifest(self, signature: dict[str, float]) -> None:
        with open(MANIFEST_FILE, "w", encoding="utf-8") as f:
            json.dump(signature, f, indent=2)

    def _index_corpus(self, path: str) -> None:
        passages = load_documents(path)
        if not passages:
            raise ValueError(
                f"No supported documents found in '{path}'. "
                "Add .md or .txt files to the corpus directory."
            )

        texts = [p.text for p in passages]
        embeddings = get_embeddings_batch(texts, self.client)

        self.store = VectorStore(dim=len(embeddings[0]))
        items = [
            (p.id, p.title, p.text, emb) for p, emb in zip(passages, embeddings)
        ]
        self.store.add_many(items)

    def query(
        self, question: str, top_n: int = TOP_N_MATCHES
    ) -> tuple[list[SearchResult], str, str | None]:
        query_embedding = get_embedding(question, self.client)
        matches = self.store.search(query_embedding, top_n=top_n)
        answer = self._generate_answer(question, matches)

        follow_up = None
        if self.study_mode:
            follow_up = self._generate_study_question(matches)

        self.log_entries.append(
            {
                "timestamp": datetime.now().isoformat(),
                "query": question,
                "matches": [
                    {"title": m.title, "score": round(m.score, 3)} for m in matches
                ],
                "answer": answer,
                "follow_up_question": follow_up,
            }
        )
        return matches, answer, follow_up

    def _generate_answer(self, question: str, matches: list[SearchResult]) -> str:
        context = self._build_context(matches)
        prompt = (
            f"Context:\n{context}\n\n"
            f"Question: {question}\n\n"
            "Answer using only the context above. If relevant, mention which "
            'source number(s) you used, e.g. "According to [1]...".'
        )
        return self._call_llm(prompt)

    def _generate_study_question(self, matches: list[SearchResult]) -> str:
        context = self._build_context(matches)
        prompt = (
            f"Context:\n{context}\n\n"
            "Write ONE short follow-up quiz question (no answer) that tests "
            "understanding of the material above."
        )
        return self._call_llm(prompt)

    @staticmethod
    def _build_context(matches: list[SearchResult]) -> str:
        return "\n".join(f"[{i + 1}] {m.text}" for i, m in enumerate(matches))

    def _call_llm(self, user_prompt: str) -> str:
        response = self.client.chat.completions.create(
            model=DEFAULT_MODEL,
            messages=[
                {"role": "system", "content": RAG_SYSTEM_PROMPT},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content

    def index_transcript(self, transcript: str, source_label: str) -> None:
        if self._is_already_indexed(source_label):
            return

        chunks = chunk_text(transcript)
        if not chunks:
            return

        embeddings = get_embeddings_batch(chunks, self.client)

        next_id = len(self.store)
        items = [
            (next_id + i, f"{source_label} (chunk {i + 1})", chunk, emb)
            for i, (chunk, emb) in enumerate(zip(chunks, embeddings))
        ]
        self.store.add_many(items)
        self.store.save(FAISS_INDEX, METADATA_FILE)

    def _is_already_indexed(self, source_label: str) -> bool:
            return self.store.has_title_prefix(f"{source_label} (chunk")

    def save_log(self, fmt: str = "md") -> str:
        return save_search_log(self.log_entries, fmt)
