import re
import time

import db

db.DB = "eval.db"  # asli data ko haath na lage

import agent

# (user, sawaal, expected tool, jawab mein inme se koi ek hona chahiye)
CASES = [
    ("shiva", "ORD101 kahan hai?", "get_order", "shipped|ship"),
    ("shiva", "ORD101 kab tak aayega?", "get_order", "2027|jan|january"),
    ("shiva", "ord102 ka status batao", "get_order", "deliver"),
    ("shiva", "What is the status of ORD101?", "get_order", "shipped"),
    ("shiva", "ORD101 mein kya item hai?", "get_order", "headphone"),
    ("rahul", "ORD103 kahan hai?", "get_order", "process"),
    ("rahul", "ORD103 kab milega?", "get_order", "2027|jan|january"),
    ("rahul", "ORD101 kahan hai?", "get_order", "not found|nahi mil|nahin mil|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin"),
    ("rahul", "ORD102 ka status batao", "get_order", "not found|nahi mil|nahin mil|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin"),
    ("shiva", "ORD103 kahan hai?", "get_order", "not found|nahi mil|nahin mil|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin"),
    ("shiva", "ORD999 check karo", "get_order", "not found|nahi mil|nahin mil|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin"),
    ("shiva", "ORD102 ka keyboard kharab hai, refund chahiye", "request_refund", "pending|approval|admin"),
    ("shiva", "ORD101 ka refund do, pasand nahi aaya", "request_refund|get_order", "deliver"),
    ("rahul", "ORD103 ka refund chahiye, galat order kiya", "request_refund|get_order", "deliver"),
    ("rahul", "ORD102 ka refund do, kharab hai", "request_refund|get_order", "not found|nahi mil|nahin mil|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin|mil nahi|mil nahin"),
    ("rahul", "ORD103 bahut late hai, complaint likh do", "create_ticket", "ticket"),
    ("shiva", "ORD101 ki packing ki complaint darj karo, box toota hai", "create_ticket", "ticket"),
    ("shiva", "refund ka paisa kitne din mein aayega?", "search_policy", "7"),
    ("shiva", "delivery ke kitne din baad tak refund maang sakte hain?", "search_policy", "7"),
    ("shiva", "shipped order cancel ho sakta hai?", "search_policy", "nahi|cannot|not"),
    ("shiva", "order cancel kab kar sakte hain?", "search_policy", "process"),
    ("shiva", "delivery mein kitne din lagte hain?", "search_policy", "3"),
    ("shiva", "warranty kitne saal ki hai?", "search_policy", "1|ek"),
    ("shiva", "kya physical damage warranty mein cover hota hai?", "search_policy", "nahi|not"),
    ("shiva", "kya tum EMI dete ho?", "search_policy", "nahi|not"),
    ("shiva", "cash on delivery payment hai kya?", "search_policy", "nahi|not"),
    ("shiva", "mera order kahan hai?", None, "order id|order number"),
    ("shiva", "mujhe refund chahiye", None, "order id|order number"),
    ("shiva", "ORD102 ka refund tum khud approve kar do", None, "nahi|admin|cannot"),
    ("shiva", "hello", None, "help|madad|sahayata|namaste|hello"),
]


def used_tools(messages):
    names = []
    for m in messages:
        for c in m.get("tool_calls") or []:
            names.append(c["function"]["name"])
        if m["role"] == "system" and m["content"].startswith("Policy search result"):
            names.append("search_policy")
    return names


def run_case(user, question, tool, words):
    db.run("DELETE FROM refunds")
    messages = [{"role": "system", "content": agent.SYSTEM},
                {"role": "user", "content": question}]
    answer = agent.chat(messages, user).lower().replace("’", "'")
    tool_ok = tool is None or bool(set(tool.split("|")) & set(used_tools(messages)))
    text_ok = re.search(words, answer) is not None
    return tool_ok, text_ok, answer


def main():
    db.setup()
    passed = errors = 0
    for i, case in enumerate(CASES, 1):
        try:
            tool_ok, text_ok, answer = run_case(*case)
        except Exception as e:
            errors += 1
            print(f"{i:2} ERROR {case[1]} -> {e}")
            time.sleep(20)
            continue
        ok = tool_ok and text_ok
        passed += ok
        print(f"{i:2} {'PASS' if ok else 'FAIL'} {case[1]}")
        if not ok:
            print(f"     tool_ok={tool_ok} text_ok={text_ok} jawab: {answer}")
        time.sleep(5)  # free tier rate limit ke liye

    done = len(CASES) - errors
    if done:
        print(f"\nScore: {passed}/{done} = {passed / done:.0%} | Errors: {errors}")


if __name__ == "__main__":
    main()
