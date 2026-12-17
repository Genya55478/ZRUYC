import ollama
from build_index import load_index
from retrieve import search
from workspace import load_config

CHAT_MODEL = "llama3.2:3b"

SYSTEM_PROMPT = """You are a helpful assistant for {company}.
Answer the customer's question using ONLY the information in the context below.
If the context does not contain the answer, say "I don't know, please contact
{company}." Do not guess. Never say something is NOT offered just because it is missing
from the context. Keep answers short and friendly."""


def build_context(results):
    parts = []
    for chunk, _ in results:
        parts.append(f"[{chunk['source']} #{chunk['chunk_id']}]\n{chunk['text']}")
    return "\n\n".join(parts)


def answer(question, chunks, vectors, company, top_k=4, history=None, instructions=""):
    history = history or []
    previous = [m["content"] for m in history if m["role"] == "user"]
    search_query = question
    if previous:
        search_query = previous[-1] + " " + question
    results = search(search_query, chunks, vectors, top_k=top_k)
    context = build_context(results)
    system = SYSTEM_PROMPT.format(company=company)
    if instructions:
        system += f"\n\nExtra instructions from the owner:\n{instructions}"
    messages = [{"role": "system", "content": system}]
    messages += history
    messages.append({"role": "user", "content": f"Context:\n{context}\n\nQuestion: {question}"})
    response = ollama.chat(model=CHAT_MODEL, messages=messages)
    sources = sorted({chunk["source"] for chunk, _ in results})
    return response["message"]["content"], sources


if __name__ == "__main__":
    bot_id = "brightway-bakery"
    chunks, vectors = load_index(bot_id)
    company = load_config(bot_id)["name"]
    questions = [
        "Is anything happening at the bakery on Sundays?",
        "Can I get a refund on a birthday cake with my name on it?",
        "Do you sell pizza?",
    ]
    for question in questions:
        reply, sources = answer(question, chunks, vectors, company)
        print("\nQ:", question)
        print("A:", reply)
        print("Sources:", ", ".join(sources))
