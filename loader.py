from pathlib import Path
from workspace import bot_dir

def load_documents(folder):
    documents = []
    for path in sorted(Path(folder).glob("*.txt")):
        text = path.read_text(encoding="utf-8")
        documents.append({"source": path.name, "text": text})
    return documents



if __name__ == "__main__":
    docs = load_documents(bot_dir("brightway-bakery") / "files")
    for doc in docs:
        print(doc["source"], "-", len(doc["text"]), "characters")