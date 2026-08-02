
import os
import re
import warnings
from typing import List, Optional

# Suppress ChromaDB telemetry noise (harmless but ugly)
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")
warnings.filterwarnings("ignore", message=".*capture().*")

import chromadb
from chromadb.config import Settings
from sentence_transformers import SentenceTransformer

from config import CHROMA_DIR, CORPUS, EMBED_MODEL, CHUNK_SIZE, CHUNK_OVERLAP, TOP_K


class MahabharataRAG:
    def __init__(self):
        self._model: Optional[SentenceTransformer] = None
        self._col = None

    @property
    def model(self) -> SentenceTransformer:
        if not self._model:
            print("[RAG] Loading embedding model (~80MB, one-time download)...")
            self._model = SentenceTransformer(EMBED_MODEL)
        return self._model

    @property
    def col(self):
        if not self._col:
            CHROMA_DIR.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(
                path=str(CHROMA_DIR),
                settings=Settings(anonymized_telemetry=False),
            )
            self._col = client.get_or_create_collection(
                "mahabharata", metadata={"hnsw:space": "cosine"}
            )
        return self._col

    def is_populated(self) -> bool:
        try:
            return self.col.count() > 0
        except Exception:
            return False

    def ingest(self, force: bool = False) -> int:
        if self.is_populated() and not force:
            return self.col.count()
        if not CORPUS.exists():
            raise FileNotFoundError(f"Corpus not found: {CORPUS}")
        text   = CORPUS.read_text("utf-8")
        chunks = self._chunk(text)
        print(f"[RAG] Embedding {len(chunks)} chunks... (CPU, takes ~20s first time)")
        embs   = self.model.encode(chunks, show_progress_bar=True).tolist()
        self.col.add(
            documents=chunks,
            embeddings=embs,
            ids=[f"c{i}" for i in range(len(chunks))],
        )
        print(f"[RAG] ✓ {self.col.count()} chunks stored in ChromaDB")
        return self.col.count()

    def _chunk(self, text: str) -> List[str]:
        paras  = [p.strip() for p in re.split(r"\n\n+", text) if p.strip()]
        chunks, cur = [], ""
        for p in paras:
            if len(cur) + len(p) + 2 <= CHUNK_SIZE:
                cur = (cur + "\n\n" + p).strip()
            else:
                if cur:
                    chunks.append(cur)
                overlap = cur[-CHUNK_OVERLAP:] if cur else ""
                cur = (overlap + "\n\n" + p).strip() if overlap else p
        if cur:
            chunks.append(cur)
        return chunks

    def retrieve(self, query: str, k: int = TOP_K) -> str:
        if not self.is_populated():
            self.ingest()
        emb  = self.model.encode([query]).tolist()
        res  = self.col.query(query_embeddings=emb, n_results=min(k, self.col.count()))
        docs = res.get("documents", [[]])[0]
        return "\n\n---\n\n".join(docs) if docs else ""


_rag: Optional[MahabharataRAG] = None


def get_rag() -> MahabharataRAG:
    global _rag
    if not _rag:
        _rag = MahabharataRAG()
    return _rag
