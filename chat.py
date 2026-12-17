from build_index import load_index
from generate import answer
from workspace import load_config

BOT_ID = "brightway-bakery"

def main():
    chunks, vectors = load_index(BOT_ID)
    company = load_config(BOT_ID)["name"]
    print(f"{company} assistant. Type 'quit' to exit.")
    history = []
    while True:
        question = input("\nYou: ").strip()
        if not question:
            continue
        if question.lower() in ("quit", "exit"):
            break
        reply, sources = answer(question, chunks, vectors, company, history=history)
        print("Bot:", reply)
        print("Sources:", ", ".join(sources))
        history.append({"role": "user", "content": question})
        history.append({"role": "assistant", "content": reply})
        history = history[-6:]


if __name__ == "__main__":
    main()
