# AI Customer Support Agent

An LLM agent that answers customer questions by calling real tools: it checks order status, raises support tickets, sends refund requests for admin approval and answers policy questions using retrieval (RAG). Users can chat in English or Hinglish.

![Chat screen](screenshot.png)

## Features

- **Tool calling:** the model chooses a tool and Python code runs it
- **Human-in-the-loop:** the agent can only request a refund; an admin approves it
- **RAG:** policy answers come from `policy.txt`, retrieved with BM25
- **Access control:** each user can see only their own orders, enforced in code
- **Web app:** FastAPI backend with a simple chat page

## How it works

```
Browser -> FastAPI -> Agent (Groq LLM) -> Tools -> SQLite / policy.txt
```

## Tech stack

Python, FastAPI, Groq API (`openai/gpt-oss-120b`), SQLite, rank-bm25, HTML and JavaScript

## Setup (Windows)

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
```

Add your Groq API key to `.env`, then run:

```
python -m uvicorn app:app --reload
```

Open http://127.0.0.1:8000

| Demo user | PIN | Orders |
|---|---|---|
| shiva | 1234 | ORD101, ORD102 |
| rahul | 5678 | ORD103 |

To approve refunds: `python admin.py`

## Evaluation

`python eval.py` runs 30 test questions and checks which tool was used and what the answer says.
First full run with gpt-oss-120b: 25/30 (83%). After making the "order not found" message clearer and fixing strict test matching, the score on gpt-oss-20b was 29/30 (97%). Both the model and the code changed between these two runs, so the improvement cannot be credited to the fixes alone.

This is a small test set on sample data, and LLM answers can vary between runs.

## Limitations

- Demo project with sample data
- Login has no attempt limit or session expiry
- Sessions are kept in memory and reset when the server restarts
- The 7 day refund window is in the policy text but not yet enforced in code
- BM25 is keyword search and suits only a small policy file

## Next steps

- Deploy on AWS
- Enforce the refund window
- Use embeddings for retrieval
