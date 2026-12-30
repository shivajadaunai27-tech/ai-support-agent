import db

db.setup()
pending, _ = db.run("SELECT * FROM refunds WHERE status = 'Pending'")
if not pending:
    print("Koi pending refund nahi hai.")

for r in pending:
    print(f"\n#{r['id']} | {r['order_id']} | {r['reason']}")
    choice = input("Approve? (y/n, skip ke liye Enter): ").strip().lower()
    if choice in ("y", "n"):
        status = "Approved" if choice == "y" else "Rejected"
        db.run("UPDATE refunds SET status = ? WHERE id = ?", (status, r["id"]))
        print(status)
