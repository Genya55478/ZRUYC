import ollama
import numpy as np

response = ollama.chat(
    model="llama3.2:3b",
    messages=[{"role": "user", "content": "Say hi in  5 words."}],
)
print("LLM:", response["message"]["content"])


result = ollama.embed(
    model = "nomic-embed-text",
    input=["i love pizza", "pizza is my favourite food", "the stock market fail"],
)

vectors = np.array(result["embeddings"])
print("Shape:", vectors.shape)



def cosine_similarity(a, b):
    return np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b))

print("pizza vs pizza:", cosine_similarity(vectors[0], vectors[1]))
print("pizza vs stocks:", cosine_similarity(vectors[0], vectors[2]))