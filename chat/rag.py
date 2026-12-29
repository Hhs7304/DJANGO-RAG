"""Load, split, embed and retrieve."""
import re
from functools import lru_cache

import chromadb
import numpy as np
from django.conf import settings
from docx import Document as DocxDocument
from pypdf import PdfReader
from sentence_transformers import CrossEncoder, SentenceTransformer

TOP_K = 4


@lru_cache(maxsize=1)
def embedder():
    """Load the local embedding model once."""
    return SentenceTransformer("all-MiniLM-L6-v2")


@lru_cache(maxsize=1)
def reranker():
    """Load the cross-encoder once."""
    return CrossEncoder("cross-encoder/ms-marco-MiniLM-L-6-v2")


@lru_cache(maxsize=1)
def database():
    """Open the persistent Chroma store once."""
    return chromadb.PersistentClient(path=settings.CHROMA_DIR)


def embed(texts):
    """Turn texts into unit-length vectors."""
    return embedder().encode(texts, normalize_embeddings=True)


def split(text, size, overlap):
    """Cut text into overlapping chunks."""
    return [text[i:i + size] for i in range(0, max(len(text) - overlap, 1), size - overlap)]


def build_chunks(pages):
    """Return (search_text, metadata) pairs for each retrieval method."""
    chunks = {"basic": [], "sentence": [], "merge": []}
    for number, page in enumerate(pages):
        text = " ".join(page.split())
        if not text:
            continue
        for piece in split(text, 800, 150):
            chunks["basic"].append((piece, {"context": piece}))
        sentences = re.split(r"(?<=[.!?])\s+", text)
        for i, sentence in enumerate(sentences):
            window = " ".join(sentences[max(i - 2, 0):i + 3])
            chunks["sentence"].append((sentence, {"context": window}))
        for index, parent in enumerate(split(text, 1600, 200)):
            children = split(parent, 400, 50)
            meta = {"context": parent, "parent": f"{number}-{index}", "total": len(children)}
            chunks["merge"].extend((child, meta) for child in children)
    return chunks


def index_document(document_id, uploaded_file):
    """Read a PDF or DOCX file and store its chunks in Chroma."""
    if uploaded_file.name.lower().endswith(".docx"):
        pages = [p.text for p in DocxDocument(uploaded_file).paragraphs if p.text.strip()]
    else:
        pages = [page.extract_text() or "" for page in PdfReader(uploaded_file).pages]
    chunks = build_chunks(pages)
    if not chunks["basic"]:
        raise ValueError("No readable text found in the document.")
    for method, items in chunks.items():
        collection = database().get_or_create_collection(
            f"doc-{document_id}-{method}", metadata={"hnsw:space": "cosine"})
        for start in range(0, len(items), 1000):
            batch = items[start:start + 1000]
            texts = [text for text, _ in batch]
            collection.add(ids=[str(start + i) for i in range(len(batch))],
                           documents=texts, embeddings=embed(texts).tolist(),
                           metadatas=[meta for _, meta in batch])


def mmr_select(query_vector, vectors, count, balance=0.6):
    """Pick results that are relevant but not near-duplicates."""
    chosen, rest = [], list(range(len(vectors)))
    relevance = vectors @ query_vector
    while rest and len(chosen) < count:
        scores = [balance * relevance[i] - (1 - balance) *
                  max((vectors[i] @ vectors[j] for j in chosen), default=0) for i in rest]
        chosen.append(rest.pop(int(np.argmax(scores))))
    return chosen


def train_adapter(examples):
    """Learn a query adjustment matrix from (query, sources, feedback) examples."""
    if not examples:
        return None
    queries = embed([query for query, _, _ in examples])
    targets = np.array([
        query + 0.5 * rating * (embed(sources).mean(axis=0) - query)
        for query, (_, sources, rating) in zip(queries, examples)])
    identity = np.eye(queries.shape[1])
    # Ridge regression that stays close to "no change" when feedback is scarce.
    return np.linalg.solve(queries.T @ queries + identity, queries.T @ targets + identity)


def merge_parents(metadatas):
    """Use the whole parent when at least half of its children matched."""
    matched = {}
    for _, text, meta in metadatas:
        matched.setdefault(meta["parent"], []).append((text, meta))
    contexts = []
    for hits in matched.values():
        meta = hits[0][1]
        if len(hits) * 2 >= meta["total"]:
            contexts.append(meta["context"])
        else:
            contexts.extend(text for text, _ in hits)
    return contexts


def retrieve(document_id, queries, options, adapter=None):
    """Return the context passages for the given queries."""
    collection = database().get_collection(f"doc-{document_id}-{options['method']}")
    found = {}
    for vector in embed(queries):
        if adapter is not None:
            vector = vector @ adapter
            vector = vector / np.linalg.norm(vector)
        result = collection.query(
            query_embeddings=[vector.tolist()], n_results=min(20, collection.count()),
            include=["documents", "metadatas", "embeddings"])
        ids, texts = result["ids"][0], result["documents"][0]
        metas, vectors = result["metadatas"][0], np.array(result["embeddings"][0])
        count = TOP_K * 2
        order = (mmr_select(vector, vectors, count) if options["mmr"]
                 else range(min(count, len(ids))))
        for i in order:
            found.setdefault(ids[i], (ids[i], texts[i], metas[i]))
    hits = list(found.values())
    if options["rerank"]:
        scores = reranker().predict([(queries[0], text) for _, text, _ in hits])
        hits = [hits[i] for i in np.argsort(scores)[::-1]]
    elif len(queries) > 1:
        scores = embed([text for _, text, _ in hits]) @ embed(queries[:1])[0]
        hits = [hits[i] for i in np.argsort(scores)[::-1]]
    if options["method"] == "merge":
        return merge_parents(hits[:TOP_K * 2])
    return list(dict.fromkeys(meta["context"] for _, _, meta in hits))[:TOP_K]
