from __future__ import annotations

import hashlib
import math
import re
from typing import Iterable


class EmbeddingService:
    def __init__(self, model_name: str, dimensions: int = 384) -> None:
        self.model_name = model_name
        self.dimensions = dimensions
        self._model = None

    def _load_model(self):
        if self._model is None:
            try:
                from sentence_transformers import SentenceTransformer

                self._model = SentenceTransformer(self.model_name.replace("sentence-transformers/", ""))
            except Exception:
                self._model = False
        return self._model

    def embed(self, texts: Iterable[str]) -> list[list[float]]:
        items = list(texts)
        model = self._load_model()
        if model:
            return [list(map(float, vector)) for vector in model.encode(items, normalize_embeddings=True)]
        return [self._hash_embedding(text) for text in items]

    def _hash_embedding(self, text: str) -> list[float]:
        vector = [0.0] * self.dimensions
        tokens = re.findall(r"[a-z0-9_/-]+", text.lower())
        for token in tokens:
            digest = hashlib.sha256(token.encode("utf-8")).digest()
            index = int.from_bytes(digest[:4], "big") % self.dimensions
            sign = 1 if digest[4] % 2 == 0 else -1
            vector[index] += sign
        norm = math.sqrt(sum(value * value for value in vector)) or 1.0
        return [value / norm for value in vector]

