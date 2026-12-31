import hashlib
import hmac
import sqlite3

DB = "support.db"


def run(sql, args=()):
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    with con:
        cur = con.execute(sql, args)
        rows = [dict(r) for r in cur.fetchall()]
    last_id = cur.lastrowid
    con.close()
    return rows, last_id


def setup():
    run("""CREATE TABLE IF NOT EXISTS orders(
        order_id TEXT PRIMARY KEY, item TEXT, status TEXT, expected_date TEXT)""")
    run("""CREATE TABLE IF NOT EXISTS tickets(
        id INTEGER PRIMARY KEY, order_id TEXT, issue TEXT, status TEXT DEFAULT 'Open')""")
    run("""CREATE TABLE IF NOT EXISTS refunds(
        id INTEGER PRIMARY KEY, order_id TEXT UNIQUE, reason TEXT, status TEXT DEFAULT 'Pending')""")
    for order in [("ORD101", "Headphones", "Shipped", "2027-01-02"),
                  ("ORD102", "Keyboard", "Delivered", "2026-12-27"),
                  ("ORD103", "Backpack", "Processing", "2027-01-05")]:
        run("INSERT OR IGNORE INTO orders VALUES (?,?,?,?)", order)
    setup_users()


# Demo users: username -> (PIN, uske orders)
DEMO_USERS = {"shiva": ("1234", ["ORD101", "ORD102"]), "rahul": ("5678", ["ORD103"])}


def hash_pin(username, pin):
    return hashlib.pbkdf2_hmac("sha256", pin.encode(), username.encode(), 100_000).hex()


def setup_users():
    run("CREATE TABLE IF NOT EXISTS users(username TEXT PRIMARY KEY, pin_hash TEXT)")
    run("CREATE TABLE IF NOT EXISTS owners(order_id TEXT PRIMARY KEY, username TEXT)")
    for name, (pin, orders) in DEMO_USERS.items():
        run("INSERT OR IGNORE INTO users VALUES (?,?)", (name, hash_pin(name, pin)))
        for order_id in orders:
            run("INSERT OR IGNORE INTO owners VALUES (?,?)", (order_id, name))


def check_login(username, pin):
    rows, _ = run("SELECT pin_hash FROM users WHERE username = ?", (username,))
    return bool(rows) and hmac.compare_digest(rows[0]["pin_hash"], hash_pin(username, pin))


def owns(username, order_id):
    rows, _ = run("SELECT 1 FROM owners WHERE order_id = ? AND username = ?",
                  (clean(order_id), username))
    return bool(rows)


def clean(order_id):
    return order_id.strip().upper()


def get_order(order_id):
    rows, _ = run("SELECT * FROM orders WHERE order_id = ?", (clean(order_id),))
    if not rows:
        return {"error": "Order not found"}
    order = rows[0]
    refund, _ = run("SELECT status FROM refunds WHERE order_id = ?", (clean(order_id),))
    order["refund_status"] = refund[0]["status"] if refund else "No request"
    return order


def create_ticket(order_id, issue):
    if "error" in get_order(order_id):
        return {"error": "Order not found"}
    _, ticket_id = run("INSERT INTO tickets(order_id, issue) VALUES (?,?)",
                       (clean(order_id), issue))
    return {"ticket_id": ticket_id, "status": "Open"}


def request_refund(order_id, reason):
    order = get_order(order_id)
    if "error" in order:
        return order
    if order["status"] != "Delivered":
        return {"error": "Refund sirf delivered order par ho sakta hai"}
    if order["refund_status"] != "No request":
        return {"error": "Request pehle se hai", "status": order["refund_status"]}
    run("INSERT INTO refunds(order_id, reason) VALUES (?,?)", (clean(order_id), reason))
    return {"status": "Pending", "note": "Admin approval ke baad hi refund hoga"}
