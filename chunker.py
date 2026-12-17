from importlib.metadata import files

from loader import load_documents
from workspace import bot_dir

def chunk_text(text, chunk_size=60, overlap=15):
    words = text.split()
    chunks = []
    step = chunk_size - overlap
    for start in range(0, len(words), step):
        chunk_words = words[start:start + chunk_size]
        chunks.append(" ".join(chunk_words))
        if start + chunk_size >= len(words):
            break
    return chunks


def chunk_documents(documents, chunk_size=60, overlap=15):
    all_chunks = []
    for doc in documents:
        for i, chunk in enumerate(chunk_text(doc["text"], chunk_size, overlap)):
            all_chunks.append({"source": doc["source"], "chunk_id": i, "text": chunk})
    return all_chunks


if __name__ == "__main__":
    docs = load_documents(bot_dir("brightway-bakery") / "files")
    chunks = chunk_documents(docs)
    print(len(chunks), "chunks in total\n")
    for c in chunks:
        print(f"--- {c['source']} #{c['chunk_id']} ({len(c['text'].split())} words)")
        print(c["text"])
        print()
