import datetime as dt, db, auth, finance as F

db.init()
if auth.register("demo", "demo12345"):
    raise SystemExit("Demo user already irukku. Login: demo / demo12345")
uid = auth.login("demo", "demo12345")
db.run("UPDATE users SET salary=30000, opening=10000 WHERE id=?", (uid,))

today = dt.date.today()
for back in (3, 2, 1, 0):
    y, m = divmod(today.year * 12 + today.month - 1 - back, 12)
    rows = [(1, "Salary", 30000, "income", "Other", "Bank"),
            (2, "Room rent", 8000, "expense", "Rent", "Bank"),
            (5, "Groceries", 3200 + back * 150, "expense", "Food", "GPay/UPI"),
            (8, "Bus pass", 900, "expense", "Travel", "Cash"),
            (12, "Hotel food", 1400 + back * 100, "expense", "Food", "GPay/UPI"),
            (15, "Electricity", 1100, "expense", "Bills", "GPay/UPI"),
            (18, "Clothes", 2500 - back * 200, "expense", "Shopping", "Card")]
    for day, desc, amt, typ, cat, method in rows:
        date = dt.date(y, m + 1, day)
        if date <= today:
            F.add(uid, date, desc, amt, typ, cat, method)

for name, amt, days in [("Internet", 699, 3), ("Mobile recharge", 349, -2), ("College fee", 5000, 25)]:
    db.run("INSERT INTO bills(uid,name,amount,due) VALUES(?,?,?,?)", (uid, name, amt, str(today + dt.timedelta(days=days))))
db.run("INSERT INTO goals(uid,name,target,saved,deadline) VALUES(?,?,?,?,?)", (uid, "Laptop", 50000, 15000, str(today + dt.timedelta(days=180))))
for cat, amt in [("Food", 6000), ("Shopping", 3000), ("Travel", 1500)]:
    db.run("INSERT INTO budgets VALUES(?,?,?)", (uid, cat, amt))
print("Demo data ready. Login: demo / demo12345")
