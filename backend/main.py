from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

try:
    from backend.agents.jarvis_agent import JarvisAgent
    from backend.config import APP_NAME, HISTORY_MAX_MESSAGES
    from backend.conversations.conversation_store import ConversationStore
    from backend.health import build_health_report
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from agents.jarvis_agent import JarvisAgent
    from config import APP_NAME, HISTORY_MAX_MESSAGES
    from conversations.conversation_store import ConversationStore
    from health import build_health_report

app = FastAPI(title=APP_NAME)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://127.0.0.1:5173",
        "http://localhost:5173",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

agent = JarvisAgent(name=APP_NAME)
conversation_store = ConversationStore()


@app.get("/")
def root():
    return {
        "message": agent.greet()
    }


@app.get("/health")
def health():
    return build_health_report(memory=agent.memory)


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    conversation_id: str | None = None

    @field_validator("message")
    @classmethod
    def message_must_have_content(cls, value):
        value = value.strip()

        if not value:
            raise ValueError("message must not be blank")

        return value


@app.post("/conversations")
def create_conversation():
    return conversation_store.create_conversation()


@app.get("/conversations")
def list_conversations():
    return {
        "conversations": conversation_store.list_conversations(),
    }


@app.get("/conversations/{conversation_id}")
def get_conversation(conversation_id: str):
    conversation = conversation_store.get_conversation(conversation_id)

    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {
        **conversation,
        "messages": conversation_store.get_messages(conversation_id),
    }


@app.delete("/conversations/{conversation_id}")
def delete_conversation(conversation_id: str):
    if not conversation_store.delete_conversation(conversation_id):
        raise HTTPException(status_code=404, detail="Conversation not found")

    return {"deleted": True}


@app.post("/chat")
def chat(request: ChatRequest):
    if request.conversation_id:
        conversation = conversation_store.get_conversation(request.conversation_id)

        if not conversation:
            raise HTTPException(status_code=404, detail="Conversation not found")
    else:
        conversation = conversation_store.create_conversation()

    conversation_id = conversation["id"]
    history = conversation_store.get_messages(
        conversation_id,
        limit=HISTORY_MAX_MESSAGES,
    )
    conversation_store.add_message(conversation_id, "user", request.message)
    response = agent.chat(request.message, history=history)
    conversation_store.add_message(conversation_id, "assistant", response)

    return {
        "user_message": request.message,
        "jarvis_response": response,
        "conversation_id": conversation_id,
    }
