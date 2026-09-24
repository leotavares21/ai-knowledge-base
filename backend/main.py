import os
import tempfile
import json
from pathlib import Path

from fastapi import FastAPI, File, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from langchain_classic.chains import create_history_aware_retriever
from langchain_openai import ChatOpenAI
from langchain_core.chat_history import BaseChatMessageHistory
from langchain_core.messages import AIMessage, HumanMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain_core.runnables.history import RunnableWithMessageHistory
from pydantic import BaseModel, SecretStr
from sse_starlette.sse import EventSourceResponse

from config import settings
from rag_pipeline import get_retriever, ingest_document
from langchain_classic.chains.combine_documents import create_stuff_documents_chain
from langchain_classic.chains.retrieval import create_retrieval_chain

app = FastAPI()

# Permissão global de CORS para testes locais
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], 
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

llm = ChatOpenAI(
    base_url="https://api.groq.com/openai/v1",
    api_key=SecretStr(settings.OPENAI_API_KEY),
    model="openai/gpt-oss-120b"
)

CONTEXTUALIZE_SYSTEM_PROMPT = """Given a chat history and the latest user question \
which might reference context in the chat history, formulate a standalone question \
which can be understood without the chat history. Do NOT answer the question, \
just reformulate it if needed and otherwise return it as is."""

contextualize_q_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", CONTEXTUALIZE_SYSTEM_PROMPT),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)

QA_SYSTEM_PROMPT = """You are an assistant for question-answering tasks. \
Use the following pieces of retrieved context to answer the question. \
If you don't know the answer, just say that you don't know. \
Use three sentences maximum and keep the answer concise.

Context:
{context}"""

qa_prompt = ChatPromptTemplate.from_messages(
    [
        ("system", QA_SYSTEM_PROMPT),
        MessagesPlaceholder("chat_history"),
        ("human", "{input}"),
    ]
)

history_aware_retriever = create_history_aware_retriever(
    llm, get_retriever(), contextualize_q_prompt
)

retrieval_chain = create_retrieval_chain(
    history_aware_retriever,
    create_stuff_documents_chain(llm, qa_prompt),
)

HISTORY_FILE = "chat_history.json"

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            return json.load(f)
    return {}

def save_history(history):
    with open(HISTORY_FILE, "w") as f:
        json.dump(history, f)

history_store = load_history()

def get_session_history(session_id: str) -> BaseChatMessageHistory:
    return SessionHistory(history_store.setdefault(session_id, []))

class SessionHistory(BaseChatMessageHistory):
    def __init__(self, messages: list) -> None:
        self.messages = messages

    def add_user_message(self, message: HumanMessage | str) -> None:
        self.messages.append(
            message if isinstance(message, HumanMessage) else HumanMessage(content=message)
        )
        save_history(history_store)

    def add_ai_message(self, message: AIMessage | str) -> None:
        self.messages.append(
            message if isinstance(message, AIMessage) else AIMessage(content=message)
        )
        save_history(history_store)

    def clear(self) -> None:
        self.messages.clear()
        save_history(history_store)

conversational_rag_chain = RunnableWithMessageHistory(
    retrieval_chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="chat_history",
    output_messages_key="answer",
)

@app.post("/api/upload")
async def upload_pdf(file: UploadFile = File(...)) -> dict:
    content = await file.read()
    suffix = Path(file.filename or "").suffix
    with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        ingest_document(tmp_path)
    finally:
        os.unlink(tmp_path)

    return {"message": "Document ingested successfully."}

class ChatRequest(BaseModel):
    message: str
    session_id: str = "default"

@app.post("/api/chat")
async def chat(chat_request: ChatRequest) -> EventSourceResponse:
    async def event_generator():
        for chunk in conversational_rag_chain.stream(
            {"input": chat_request.message},
            config={"configurable": {"session_id": chat_request.session_id}},
        ):
            if "answer" in chunk:
                yield {"event": "message", "data": chunk["answer"]}
        yield {"event": "end", "data": ""}

    return EventSourceResponse(event_generator())