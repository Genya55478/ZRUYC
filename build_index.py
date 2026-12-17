import json
import numpy as np

from loader import load_documents
from chunker import chunk_documents
from embed import embed_texts, DOC_PREFIX
from workspace import bot_dir


def build_index(bot_id):
    folder = bot_dir(bot_id)
    chunks = chunk_documents(load_documents(folder/"files"))
    texts = [c["text"] for c in chunks]
    vectors = embed_texts(texts, prefix=DOC_PREFIX)
    index_dir = folder/"index"
    index_dir.mkdir(exist_ok=True)
    np.save(index_dir/"vectors.npy", vectors)
    with open(index_dir / "chunks.json", "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=2)
    return len(chunks)


def load_index(bot_id):
    index_dir = bot_dir(bot_id) / "index"
    vectors = np.load(index_dir/"vectors.npy")
    with open(index_dir/"chunks.json", "r", encoding="utf-8") as f:
        chunks = json.load(f)
        return chunks, vectors


if __name__ == "__main__":
    bot_id = "brightway-bakery"
    count = build_index(bot_id)
    print(f"Saved {count} chunks for {bot_id}")
    chunks, vectors = load_index(bot_id)
    print("Loaded back:", len(chunks), "chunks,", vectors.shape, "vectors")