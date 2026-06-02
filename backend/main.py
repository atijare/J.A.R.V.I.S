from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

try:
    from backend.agents.jarvis_agent import JarvisAgent
    from backend.config import APP_NAME
    from backend.health import build_health_report
except ModuleNotFoundError as exc:
    if exc.name != "backend":
        raise
    from agents.jarvis_agent import JarvisAgent
    from config import APP_NAME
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


@app.get("/")
def root():
    return {
        "message": agent.greet()
    }


@app.get("/health")
def health():
    return build_health_report(memory=agent.memory)


class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(request: ChatRequest):
    response = agent.chat(request.message)

    return {
        "user_message": request.message,
        "jarvis_response": response
    }
