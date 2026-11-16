"""Fixed retriever (C1): bge-small-en-v1.5, per-question haystack, cosine top-k."""
import numpy as np
from sentence_transformers import SentenceTransformer

MODEL_NAME = "BAAI/bge-small-en-v1.5"
QUERY_PREFIX = "Represent this sentence for searching relevant passages: "

_model = None


def get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME, device="cpu")
        _model.max_seq_length = 512
    return _model


def rank(question, texts, batch_size=64):
    """Return memory indices sorted by descending similarity, plus the scores."""
    m = get_model()
    q = m.encode([QUERY_PREFIX + question], normalize_embeddings=True)
    d = m.encode(texts, normalize_embeddings=True, batch_size=batch_size)
    s = (d @ q.T).ravel()
    order = np.argsort(-s, kind="stable")
    return order.tolist(), s[order].tolist()
