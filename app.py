from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel

import agent
import db

app = FastAPI()
db.setup()
sessions = {}  # har browser tab ki alag chat history


class Message(BaseModel):
    session_id: str
    text: str


@app.get("/")
def home():
    return FileResponse("index.html")


@app.post("/chat")
def chat(message: Message):
    history = sessions.get(message.session_id,
                           [{"role": "system", "content": agent.SYSTEM}])
    messages = history + [{"role": "user", "content": message.text}]
    try:
        reply = agent.chat(messages)
    except Exception as e:
        print("Error:", e)
        return {"reply": "Kuch gadbad ho gayi, dobara try karo."}
    sessions[message.session_id] = messages
    return {"reply": reply}
