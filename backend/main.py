from fastapi import FastAPI
from agents.jarvis_agent import JarvisAgent
from config import APP_NAME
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
    return {
        "user_message": request.message,
        "jarvis_response": f"You said: {request.message}"
    }