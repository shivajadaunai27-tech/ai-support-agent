import re

from rank_bm25 import BM25Okapi


def words(text):
    return re.findall(r"[a-z0-9]+", text.lower())


# Har paragraph ek chunk hai
with open("policy.txt", encoding="utf-8") as f:
    CHUNKS = [p.strip() for p in f.read().split("\n\n") if p.strip()]

index = BM25Okapi([words(c) for c in CHUNKS])


def search_policy(query):
    scores = index.get_scores(words(query))
    best = sorted(range(len(CHUNKS)), key=lambda i: scores[i], reverse=True)[:2]
    found = [CHUNKS[i] for i in best if scores[i] > 0]
    return {"policy": found} if found else {"error": "Policy mein nahi mila"}
