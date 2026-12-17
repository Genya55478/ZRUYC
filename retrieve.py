import numpy as np

from build_index import load_index
from embed import embed_texts, QUERY_PREFIX


def search(question, chunks, vectors, top_k=3):
    query_vector = embed_texts([question], prefix=QUERY_PREFIX)[0]
    scores = vectors @ query_vector / (
        np.linalg.norm(vectors, axis=1) * np.linalg.norm(query_vector)
    )
    best = np.argsort(scores)[::-1][:top_k]
    return [(chunks[i], float(scores[i])) for i in best]


if __name__ == "__main__":
    chunks, vectors = load_index("brightway-bakery")
    questions = [
        "Where can I leave my car?",
        "Can I get a refund on a birthday cake with my name on it?",
        "Is anything happening at the bakery on Sundays?",
    ]
    for question in questions:
        print("\nQ:", question)
        for chunk, score in search(question, chunks, vectors):
            print(f"  {score:.3f}  {chunk['source']} #{chunk['chunk_id']}: {chunk['text'][:70]}...")
