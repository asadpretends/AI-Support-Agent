from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from contextlib import asynccontextmanager
from sse_starlette.sse import EventSourceResponse
from pydantic import BaseModel
import sqlite3
import os

from langchain_community.document_loaders import TextLoader
from langchain_community.vectorstores import FAISS
from langchain_community.embeddings import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_community.chat_message_histories import ChatMessageHistory

from app.agent import get_agent_executor, DB_PATH

store = {}

def get_session_history(session_id: str):
    if session_id not in store:
        store[session_id] = ChatMessageHistory()
    return store[session_id]

app_state = {}

def init_db():
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("CREATE TABLE IF NOT EXISTS orders (order_id TEXT PRIMARY KEY, status TEXT)")
    cursor.execute("SELECT COUNT(*) FROM orders")
    if cursor.fetchone()[0] == 0:
        cursor.executemany("INSERT INTO orders VALUES (?, ?)", [
            ("123", "Shipped"),
            ("456", "Processing"),
            ("789", "Delivered"),
            ("999", "Cancelled"),
        ])
        conn.commit()
    conn.close()

def init_vectorstore():
    faq_path = os.path.join(os.path.dirname(__file__), "..", "data", "faq.txt")
    docs = TextLoader(faq_path).load()
    splits = RecursiveCharacterTextSplitter(chunk_size=500, chunk_overlap=50).split_documents(docs)
    embeddings = HuggingFaceEmbeddings(model_name="all-MiniLM-L6-v2")
    return FAISS.from_documents(documents=splits, embedding=embeddings)

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    vectorstore = init_vectorstore()
    agent_executor = get_agent_executor(vectorstore)
    agent_with_history = RunnableWithMessageHistory(
        agent_executor,
        get_session_history,
        input_messages_key="input",
        history_messages_key="chat_history",
    )
    app_state["agent"] = agent_with_history
    yield

app = FastAPI(lifespan=lifespan)

base_dir = os.path.dirname(__file__)
static_dir = os.path.join(base_dir, "static")
os.makedirs(static_dir, exist_ok=True)

app.mount("/static", StaticFiles(directory=static_dir), name="static")

class ChatRequest(BaseModel):
    message: str
    session_id: str

@app.post("/api/chat")
async def chat_endpoint(req: ChatRequest):
    agent = app_state["agent"]

    async def event_generator():
        try:
            async for event in agent.astream_events(
                {"input": req.message},
                config={"configurable": {"session_id": req.session_id}},
                version="v2"
            ):
                if event["event"] == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if not chunk.tool_call_chunks and chunk.content:
                        yield chunk.content
        except Exception as e:
            yield f"\n\n[Error: {str(e)}]"

    return EventSourceResponse(event_generator())

@app.get("/")
async def root():
    with open(os.path.join(static_dir, "index.html"), "r", encoding="utf-8") as f:
        return HTMLResponse(content=f.read())
