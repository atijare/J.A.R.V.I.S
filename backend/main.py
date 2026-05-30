from fastapi import FastAPI
from backend.agents.jarvis_agent import JarvisAgent
from backend.config import APP_NAME
from pydantic import BaseModel

app = FastAPI(title=APP_NAME)

agent = JarvisAgent(name=APP_NAME)


@app.get("/")
def root():
    return {
        "message": agent.greet()
    }


class ChatRequest(BaseModel):
    message: str


@app.post("/chat")
def chat(request: ChatRequest):
    response = agent.chat(request.message)

    return {
        "user_message": request.message,
        "jarvis_response": response
    }
