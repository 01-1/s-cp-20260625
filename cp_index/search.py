from __future__ import annotations

import math
import re
from collections import Counter

from .storage import Entry


TOKEN_RE = re.compile(r"[a-z0-9_+.-]+")


def search_index(entries: list[Entry], query: str, limit: int = 10) -> list[tuple[float, Entry]]:
    query_terms = tokenize(query)
    if not query_terms:
        return []

    documents = [tokenize(entry.search_text()) for entry in entries]
    doc_freq = Counter(term for doc in documents for term in set(doc))
    total_docs = max(len(documents), 1)

    scored: list[tuple[float, Entry]] = []
    for entry, doc in zip(entries, documents):
        counts = Counter(doc)
        score = 0.0
        for term in query_terms:
            if counts[term] == 0:
                continue
            idf = math.log((1 + total_docs) / (1 + doc_freq[term])) + 1
            score += (1 + math.log(counts[term])) * idf
        if score > 0:
            scored.append((score, entry))

    return sorted(scored, key=lambda item: item[0], reverse=True)[:limit]


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.lower())
