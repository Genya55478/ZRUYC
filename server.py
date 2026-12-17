from typing import Literal
from fastapi import FastAPI, HTTPException, UploadFile, Response, Cookie
from fastapi.responses import PlainTextResponse, FileResponse
from pydantic import BaseModel, Field
from build_index import build_index, load_index
from generate import answer
from workspace import bot_dir, load_config, create_bot, delete_bot, update_settings
from pathlib import Path
from workspace import AlreadyHasBot, find_bot_for_account, list_files, delete_file
from auth import create_account, EmailTaken, BadLogin, login, account_for_token, logout
from conversations import (start_conversation, add_message, conversation_bot, list_conversations, get_messages,
unanswered_questions, bot_stats, save_feedback, list_feedback)
from db import init_db



ALLOWED_TYPES = {".txt"}




app = FastAPI()
init_db()

class UploadResponse(BaseModel):
    saved:list[str]
    chunks: int

class Message(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class ChatRequest(BaseModel):
    question:str
    history: list[Message] = []
    conversation_id: str | None = None


class ChatResponse(BaseModel):
    reply: str
    sources: list[str]
    conversation_id: str
    message_id: int

class CreateBotRequest(BaseModel):
    name:str



class CreateBotResponse(BaseModel):
    bot_id:str
    name:str


class BotInfo(BaseModel):
    bot_id: str
    name: str
    greeting:str
    color: str
    suggestions: list[str]


class MyBotInfo(BotInfo):
    instructions: str


class SignUpRequest(BaseModel):
    email:str
    password:str

class SignUpResponse(BaseModel):
    id:int
    email:str



class LoginRequest(BaseModel):
    email:str
    password:str


class AccountInfo(BaseModel):
    id: int
    email:str


class BotSettings(BaseModel):
    greeting: str = Field(max_length=300)
    instructions: str = Field(max_length=1000)
    color: str = Field(pattern=r"^#[0-9a-fA-F]{6}$")
    suggestions: list[str] = Field(default=[], max_length=3)


class ConversationSummary(BaseModel):
    id:str
    created_at:str
    message_count:int
    first_question: str | None

class SavedMessage(Message):
    created_at: str



class UnansweredQuestion(BaseModel):
    question: str
    answer: str
    created_at: str
    conversation_id: str



class BotStats(BaseModel):
    conversations: int
    last_7_days: int
    questions: int
    unanswered: int


class FeedbackRequest(BaseModel):
    conversation_id: str
    rating: Literal[-1,1]
    comment: str = Field(default="", max_length=1000)



class FeedbackItem(BaseModel):
    rating: int
    comment: str
    created_at: str
    question: str | None
    answer: str
    conversation_id: str




def require_bot(bot_id):
    config = load_config(bot_id)
    if config is None:
        raise HTTPException(status_code=404, detail="Bot not found")
    return config


def require_account(session):
    account = account_for_token(session) if session else None
    if account is None:
        raise HTTPException(status_code=401, detail="Not logged in")
    return account


def require_owner(bot_id, session):
    account = require_account(session)
    bot = require_bot(bot_id)
    if bot["account_id"] != account["id"]:
        raise HTTPException(status_code=403, detail="Not your bot")
    return bot

@app.get("/api/bots/{bot_id}")
def get_bot(bot_id: str) -> BotInfo:
    bot = require_bot(bot_id)
    return BotInfo(bot_id=bot_id, name=bot["name"],
                   greeting=bot["greeting"], color=bot["color"], suggestions=bot["suggestions"])


@app.post("/api/bots", status_code=201)
def new_bot(req: CreateBotRequest, session: str | None = Cookie(default=None)) -> CreateBotResponse:
    account = require_account(session)
    try:
        bot_id = create_bot(req.name, account["id"])
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except AlreadyHasBot:
        raise HTTPException(status_code=409, detail="Bot already exists")
    except FileExistsError:
        raise HTTPException(status_code=409, detail="A bot with this name already exists")
    return CreateBotResponse(bot_id=bot_id, name=req.name.strip())




@app.post("/api/bots/{bot_id}/chat")
def chat(bot_id: str, req: ChatRequest) -> ChatResponse:
    bot = require_bot(bot_id)
    if not (bot_dir(bot_id) / "index" / "vectors.npy").exists():
        raise HTTPException(status_code=409, detail="This bot has no documents yet")
    chunks, vectors = load_index(bot_id)
    history = [m.model_dump() for m in req.history[-6:]]
    reply,sources = answer(req.question, chunks, vectors, bot["name"], history=history, instructions=bot["instructions"])
    conversation_id = req.conversation_id
    if conversation_id is None or conversation_bot(conversation_id) != bot_id:
        conversation_id = start_conversation(bot_id)
    add_message(conversation_id, "user", req.question)
    message_id = add_message(conversation_id, "assistant", reply)

    return ChatResponse(reply=reply, sources=sources, conversation_id=conversation_id, message_id=message_id)


@app.post("/api/bots/{bot_id}/files")
def upload_files(bot_id: str, files: list[UploadFile], session: str | None = Cookie(default=None)) -> UploadResponse:
    require_owner(bot_id, session)
    folder = bot_dir(bot_id)
    names = [Path(f.filename).name for f in files]
    for name in names:
        if Path(name).suffix.lower() not in ALLOWED_TYPES:
            raise HTTPException(status_code=400, detail=f"File type not allowed: {name}")
    for file, name in zip(files, names):
        (folder / "files" / name).write_bytes(file.file.read())
    count = build_index(bot_id)
    return UploadResponse(saved=names, chunks=count)


class IndexResponse(BaseModel):
    chunks: int

@app.post("/api/bots/{bot_id}/index")
def index_bot(bot_id: str, session: str | None = Cookie(default=None)) -> IndexResponse:
    require_owner(bot_id, session)
    folder = bot_dir(bot_id)
    if not any((folder / "files").glob("*.txt")):
        raise HTTPException(status_code=400, detail="No files uploaded yet")
    count = build_index(bot_id)
    return IndexResponse(chunks=count)


@app.delete("/api/bots/{bot_id}", status_code=204)
def remove_bot(bot_id: str, session: str | None = Cookie(default=None)) -> None:
    require_owner(bot_id, session)
    try:
        delete_bot(bot_id)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="Bot not found")





@app.post("/api/signup", status_code=201)
def signup(req: SignUpRequest) -> SignUpResponse:
    try:
        account_id = create_account(req.email, req.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except EmailTaken:
        raise HTTPException(status_code=409, detail="Email already taken")
    return SignUpResponse(id=account_id, email=req.email.strip().lower())



@app.post("/api/login", status_code=204)
def log_in(req: LoginRequest, response: Response) -> None:
    try:
        token = login(req.email, req.password)
    except BadLogin:
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    response.set_cookie(
        "session", token,
        httponly=True,
        samesite="Lax",
        max_age=60 * 60 * 24 * 30,
    )

@app.get("/api/me")
def me(session: str | None = Cookie(default=None)) -> AccountInfo:
    account = require_account(session)
    return AccountInfo(id=account["id"], email=account["email"])


@app.get("/api/my-bot")
def my_bot(session: str | None = Cookie(default=None)) -> MyBotInfo | None:
    account = require_account(session)
    bot = find_bot_for_account(account["id"])
    if bot is None:
        return None
    return MyBotInfo(bot_id=bot["bot_id"], name=bot["name"], greeting=bot["greeting"],
                     instructions=bot["instructions"], color=bot["color"], suggestions=bot["suggestions"])

@app.post("/api/logout", status_code=204)
def log_out(response: Response, session: str | None = Cookie(default=None)) -> None:
    if session:
        logout(session)
    response.delete_cookie("session")


@app.put("/api/bots/{bot_id}/settings")
def save_settings(bot_id: str, req: BotSettings, session: str | None = Cookie(default=None)) -> BotSettings:
    require_owner(bot_id, session)
    # drop empty fields and extra spaces: ["Opening hours?", "  "] -> ["Opening hours?"]
    req.suggestions = [s.strip() for s in req.suggestions if s.strip()]
    if any(len(s) > 100 for s in req.suggestions):
        raise HTTPException(status_code=400, detail="Each question can be at most 100 characters")
    update_settings(bot_id, req.greeting, req.instructions, req.color, req.suggestions)
    return req


@app.get("/api/bots/{bot_id}/conversations")
def get_conversations(bot_id: str, session: str | None = Cookie(default=None)) -> list[ConversationSummary]:
    require_owner(bot_id, session)
    return list_conversations(bot_id)


@app.get("/api/bots/{bot_id}/conversations/{conversation_id}")
def get_conversation(bot_id: str, conversation_id: str, session: str | None = Cookie(default=None)) -> list[SavedMessage]:
    require_owner(bot_id, session)
    if conversation_bot(conversation_id) != bot_id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    return get_messages(conversation_id)


@app.get("/api/bots/{bot_id}/unanswered")
def get_unanswered(bot_id: str, session: str | None = Cookie(default=None)) -> list[UnansweredQuestion]:
    require_owner(bot_id, session)
    return unanswered_questions(bot_id)


@app.get("/api/bots/{bot_id}/files")
def get_files(bot_id: str, session: str | None = Cookie(default=None)) -> list[str]:
    require_owner(bot_id, session)
    return list_files(bot_id)


@app.get("/api/bots/{bot_id}/files/{name}")
def get_file(bot_id: str, name: str, session: str | None = Cookie(default=None)) -> PlainTextResponse:
    require_owner(bot_id, session)
    # .name keeps only the file name, so "../../app.db" can't leave the files folder
    path = bot_dir(bot_id) / "files" / Path(name).name
    if not path.is_file():
        raise HTTPException(status_code=404, detail="File not found")
    return PlainTextResponse(path.read_text(encoding="utf-8", errors="replace"))


@app.delete("/api/bots/{bot_id}/files/{name}", status_code=204)
def remove_file(bot_id: str, name: str, session: str | None = Cookie(default=None)) -> None:
    require_owner(bot_id, session)

    try:
        delete_file(bot_id, name)
    except FileNotFoundError:
        raise HTTPException(status_code=404, detail="File not found")
    if list_files(bot_id):
        build_index(bot_id)



@app.get("/api/bots/{bot_id}/stats")
def get_stats(bot_id: str, session: str | None = Cookie(default=None)) ->BotStats:
    require_owner(bot_id, session)
    return bot_stats(bot_id)


@app.post("/api/bots/{bot_id}/messages/{message_id}/feedback", status_code=204)
def give_feedback(bot_id: str, message_id: int, req: FeedbackRequest) -> None:
    if conversation_bot(req.conversation_id) != bot_id:
        raise HTTPException(status_code=404, detail="Conversation not found")
    if not save_feedback(req.conversation_id, message_id, req.rating, req.comment.strip()):
        raise HTTPException(status_code=404, detail="Message not found")


@app.get("/api/bots/{bot_id}/feedback")
def get_feedback(bot_id: str, session: str | None = Cookie(default=None)) -> list[FeedbackItem]:
    require_owner(bot_id, session)
    return list_feedback(bot_id)


# ---- The built React pages (frontend/dist), served by FastAPI itself ----
# Keep this at the END of the file: FastAPI tries routes in order,
# so every /api route above gets its chance first.
DIST = Path("frontend/dist").resolve()

if DIST.exists():
    @app.get("/{path:path}", include_in_schema=False)  # hidden from /docs
    def frontend(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(status_code=404, detail="Not Found")
        file = (DIST / path).resolve()
        if file.is_file() and file.is_relative_to(DIST):
            return FileResponse(file)     # widget.js, assets/..., favicon.svg
        return FileResponse(DIST / "index.html")  # every page: /, /login, /chat/<bot>
