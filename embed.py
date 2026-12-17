import ollama
import numpy as np
from workspace import bot_dir

from loader import load_documents
from chunker import chunk_documents

EMBED_MODEL = "nomic-embed-text"
DOC_PREFIX = "search_document: "
QUERY_PREFIX = "search_query: "


def embed_texts(texts, prefix):
    inputs = [prefix + text for text in texts]
    result = ollama.embed(model=EMBED_MODEL, input=inputs)
    return np.array(result["embeddings"])


if __name__ == "__main__":
    chunks = chunk_documents(load_documents(bot_dir("brightway-bakery") / "files"))
    texts = [c["text"] for c in chunks]
    vectors = embed_texts(texts, prefix=DOC_PREFIX)
    print("Vectors shape:", vectors.shape)
    print("First chunk:", chunks[0]["source"], "#", chunks[0]["chunk_id"])
    print("First 5 numbers:", vectors[0][:5])

