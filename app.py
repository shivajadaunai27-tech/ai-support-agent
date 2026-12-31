import secrets

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

import agent
import db

app = FastAPI()
db.setup()
sessions = {}  # token -> user aur chat history


class Message(BaseModel):
    token: str
    text: str


class Login(BaseModel):
    username: str
    pin: str


@app.post("/login")
def login(data: Login):
    name = data.username.strip().lower()
    if not db.check_login(name, data.pin):
        raise HTTPException(401, "Galat username ya PIN")
    token = secrets.token_urlsafe(24)
    sessions[token] = {"user": name,
                       "history": [{"role": "system", "content": agent.SYSTEM}]}
    return {"token": token}


@app.get("/")
def home():
    return FileResponse("index.html")


@app.post("/chat")
def chat(message: Message):
    session = sessions.get(message.token)
    if not session:
        raise HTTPException(401, "Pehle login karo")
    messages = session["history"] + [{"role": "user", "content": message.text}]
    try:
        reply = agent.chat(messages, session["user"])
    except Exception as e:
        print("Error:", e)
        return {"reply": "Kuch gadbad ho gayi, dobara try karo."}
    session["history"] = messages
    return {"reply": reply}
