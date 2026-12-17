# ZRUYC

**Your documents, answering your customers.**

ZRUYC is a small, self-hosted chatbot platform. A business signs up and uploads its documents: opening hours, prices, FAQ and so on. It then gets a chat bubble for its own website, which answers visitors' questions from those documents and shows which documents it used.

Everything runs on your own computer with free, local AI models through [Ollama](https://ollama.com). It needs no paid APIs, and no data leaves your machine.

![The ZRUYC chat bubble on a demo pet clinic website, answering a question with its sources](docs/screenshots/widget-sunny-paws.png)

## What it does

**For the business owner (dashboard)**
- Sign up, create a chatbot and upload `.txt` documents
- Set a greeting, a color, extra instructions and suggested questions
- Copy one `<script>` line to put the chat bubble on any website
- See every conversation, the questions the bot couldn't answer, stats, and visitors' 👍 / 👎 feedback

**For website visitors**
- A chat bubble in the business's own color, with no login needed
- Answers based only on the business's documents, with the sources listed
- "I don't know" instead of a guess when the documents don't say

![The owner dashboard: stats, unanswered questions, feedback and documents](docs/screenshots/dashboard.png)

## How it works

ZRUYC uses retrieval-augmented generation (RAG), built from scratch without frameworks like LangChain:

1. Uploaded documents are split into overlapping 60-word chunks.
2. Each chunk is turned into a vector with the `nomic-embed-text` model.
3. A visitor's question becomes a vector too. The closest chunks are found with cosine similarity in NumPy.
4. Those chunks and the question go to `llama3.2:3b`, which is told to answer only from them.

| Part | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, SQLite |
| Frontend | React + TypeScript (Vite) |
| AI | Ollama: `llama3.2:3b` for chat, `nomic-embed-text` for embeddings |
| Packaging | Docker + Docker Compose |

## Run it with Docker

### What you need

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) on Mac or Windows, or Docker Engine with Compose on Linux
- [Ollama](https://ollama.com/download)
- About 8 GB of RAM and 3 GB of free disk space for the models

Ollama runs directly on your computer, not inside Docker. That way it can use your graphics chip, and answers take only a few seconds.

### 1. Download the AI models (once)

```bash
ollama pull llama3.2:3b
ollama pull nomic-embed-text
```

Ollama has to be running whenever you use ZRUYC. On Mac and Windows, that means the Ollama app is open. You can check with `ollama list`.

### 2. Start ZRUYC

```bash
git clone https://github.com/Genya55478/ZRUYC.git
cd ZRUYC
docker compose up -d
```

The first start builds the image, which takes 1–2 minutes. Then open **http://localhost:8000**.

If you don't have git, click **Code → Download ZIP** on this page, unzip it, open a terminal in that folder and run `docker compose up -d`.

### Stop, update, and where your data lives

| To | Run |
|---|---|
| Stop ZRUYC | `docker compose down` |
| Watch the server log | `docker compose logs -f` |
| Update to the latest version | `git pull`, then `docker compose up -d --build` |

Accounts, chatbots and uploaded documents are saved in the `data/` folder next to `compose.yaml`. They're kept when you stop, restart or update ZRUYC. To start from scratch, stop ZRUYC and delete that folder.

### On Linux

On Linux, Ollama only accepts connections from the computer itself by default, so ZRUYC in Docker can't reach it. To allow it once, run `sudo systemctl edit ollama` and add:

```ini
[Service]
Environment="OLLAMA_HOST=0.0.0.0"
```

Then run `sudo systemctl restart ollama`. This also makes Ollama reachable from your local network, so use a firewall if that matters to you.

## Try the demo websites

The `demo-site/` folder has two made-up company websites, a bakery and a pet clinic, with the ZRUYC chat bubble already on them. The `sample-docs/` folder has the documents for each company. To bring them to life:

**Brightway Bakery**

1. Open http://localhost:8000. **Sign up** with any email, for example `bakery@example.com`. It's only stored on your computer. Then **log in**.
2. Create a chatbot named exactly **Brightway Bakery**.
3. Upload all files from `sample-docs/brightway-bakery/`.
4. Open `demo-site/bakery.html` in your browser by double-clicking it. Click the chat bubble in the bottom-right corner and try the questions listed on the page.

**Sunny Paws Pet Clinic**

Each account has one chatbot, so **log out** and sign up again with a second email, for example `clinic@example.com`.

1. Create a chatbot named exactly **Sunny Paws Pet Clinic**.
2. Upload all files from `sample-docs/sunny-paws-pet-clinic/`.
3. Optional: in **Settings**, set the color to `#0f766e`, and the bubble on the clinic's website turns teal.
4. Open `demo-site/sunny-paws.html` and click the chat bubble.

Back in the dashboard you'll see the conversations, the questions the bot couldn't answer, and the 👍 / 👎 feedback.

**Why "exactly"?** The chatbot's name becomes its id (`Brightway Bakery` → `brightway-bakery`), and each demo page asks for the chatbot with that id:

```html
<script src="http://localhost:8000/widget.js" data-bot="brightway-bakery"></script>
```

That's the same line the dashboard gives you for your own website.

![The chat bubble on the demo bakery website](docs/screenshots/widget-bakery.png)

## Development without Docker

You need Python 3.11, Node 22 and Ollama.

```bash
python3.11 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn server:app --port 8000 --reload   # backend on :8000
```

In a second terminal:

```bash
cd frontend
npm install
npm run dev                               # frontend on :5173, forwards /api to :8000
```

Then open http://localhost:5173. Your data goes to `app.db` and `workspaces/` in the project folder.

- The demo websites load the widget from port 8000. In development, run `npm run build` in `frontend/` once before you start the backend, so the backend on port 8000 can serve it too.
- `python e2e_test.py` tests the whole API against the running backend.

## Project layout

```
server.py            FastAPI app: the API, and serves the built frontend
auth.py              sign up, log in and sessions (scrypt-hashed passwords)
db.py                the SQLite database and its tables
workspace.py         chatbots and their files
loader.py            reads the .txt documents
chunker.py           splits them into overlapping chunks
embed.py             turns text into vectors with Ollama
build_index.py       builds and loads each chatbot's search index
retrieve.py          finds the chunks closest to a question
generate.py          writes the answer with the LLM
conversations.py     chat history, unanswered questions, stats and feedback
frontend/            React app: landing page, sign-up, dashboard, chat page, widget.js
demo-site/           two example company websites with the chat bubble
sample-docs/         documents for the two demo companies
Dockerfile           builds the frontend, then the Python image that runs it all
compose.yaml         starts ZRUYC with one command
```

## Limits

ZRUYC is a learning project, made to run on your own computer.

- **The local model is small.** `llama3.2:3b` answers in seconds on a laptop, but now and then it gets an answer wrong, especially when a visitor changes topic in the middle of a chat.
- **Documents must be `.txt` files.**
- **It isn't ready for the public internet yet.** It has no HTTPS, no rate limiting and no password reset.
