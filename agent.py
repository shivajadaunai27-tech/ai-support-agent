import json
import os
import re

from dotenv import load_dotenv
from groq import Groq

import db
import rag

load_dotenv()
client = Groq(api_key=os.getenv("GROQ_API_KEY"))
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")


def tool(name, description, *params):
    return {"type": "function", "function": {
        "name": name,
        "description": description,
        "parameters": {"type": "object",
                       "properties": {p: {"type": "string"} for p in params},
                       "required": list(params)},
    }}


TOOLS = [
    tool("get_order", "Order ka status, date aur refund status laata hai", "order_id"),
    tool("create_ticket", "Problem solve na ho to support ticket banata hai", "order_id", "issue"),
    tool("request_refund", "Refund request admin approval ke liye bhejta hai", "order_id", "reason"),
    tool("search_policy", "Refund, cancel, delivery, warranty policy dhundta hai. Query English mein do", "query"),
]

FUNCTIONS = {"get_order": db.get_order,
             "create_ticket": db.create_ticket,
             "request_refund": db.request_refund,
             "search_policy": rag.search_policy}

SYSTEM = """You are a customer support agent.
- Reply in the same language AND script as the user. Hinglish gets Hinglish in Roman script.
- Use tools for order details. Never invent them.
- For any question about rules or timelines, call search_policy first.
- Never invent policies, timelines, emails or steps. Say only what tool results show.
- Ask for the order ID or the reason if missing.
- You cannot approve refunds. You can only send a request to the admin.
- Do not ask for photos or documents. This system cannot receive them.
- Do not promise updates or notifications. Tell the user to ask again for the status.
- Keep replies under 4 lines."""


POLICY_WORDS = {"refund": "refund", "cancel": "cancellation", "delivery": "delivery",
                "warranty": "warranty", "emi": "EMI payment", "payment": "payment"}


def policy_note(text):
    """Order ID ke bina policy ka sawaal ho to code khud policy dhundta hai."""
    low = text.lower()
    if re.search(r"ord\d+", low):
        return None
    topics = [v for k, v in POLICY_WORDS.items() if re.search(rf"\b{k}", low)]
    if not topics:
        return None
    query = " ".join(topics)
    print(f"  [rag] search_policy {query!r}")
    result = rag.search_policy(query)
    return ("Policy search result: " + json.dumps(result) +
            " If this is a general question, answer from it without asking for an order ID."
            " If it does not cover the question, say the policy does not mention it."
            " Use the user's script.")


HINDI = re.compile(r"[\u0900-\u097F]")


def to_roman(text):
    """Jawab Devanagari mein aaye to Roman Hinglish mein dobara likhwata hai."""
    reply = client.chat.completions.create(model=MODEL, messages=[
        {"role": "system", "content": "Rewrite the text in Hinglish using only Roman letters. "
                                      "Keep the meaning and numbers. Return only the text."},
        {"role": "user", "content": text},
    ]).choices[0].message.content
    return reply or text


def run_tool(name, args, user):
    # Ownership code check karta hai, LLM par bharosa nahi
    if "order_id" in args and not db.owns(user, args["order_id"]):
        return {"error": "Order not found",
                "tell_user": "Say clearly that this order ID was not found in your account."}
    return FUNCTIONS[name](**args)


def chat(messages, user):
    user_text = messages[-1]["content"]
    note = policy_note(messages[-1]["content"])
    if note:
        messages.append({"role": "system", "content": note})
    for _ in range(5):
        msg = client.chat.completions.create(
            model=MODEL, messages=messages, tools=TOOLS
        ).choices[0].message

        if not msg.tool_calls:
            answer = msg.content or ""
            if HINDI.search(answer) and not HINDI.search(user_text):
                answer = to_roman(answer)
            messages.append({"role": "assistant", "content": answer})
            return answer

        messages.append({"role": "assistant", "content": msg.content or "",
                         "tool_calls": [c.model_dump() for c in msg.tool_calls]})
        for call in msg.tool_calls:
            name = call.function.name
            try:
                args = json.loads(call.function.arguments)
                print(f"  [tool] {name} {args}")
                result = run_tool(name, args, user)
            except (KeyError, TypeError, ValueError, AttributeError) as e:
                result = {"error": f"Galat tool call: {e}"}
            messages.append({"role": "tool", "tool_call_id": call.id,
                             "content": json.dumps(result)})
    return "Sorry, main ise solve nahi kar paaya."


if __name__ == "__main__":
    db.setup()
    history = [{"role": "system", "content": SYSTEM}]
    print("Support Agent ready. Band karne ke liye 'exit' likho.")
    while True:
        text = input("You: ").strip()
        if text.lower() == "exit":
            break
        if text:
            history.append({"role": "user", "content": text})
            print("Agent:", chat(history, "shiva"))
