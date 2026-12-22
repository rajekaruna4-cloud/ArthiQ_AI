
import datetime as dt
import pandas as pd
import db


# Default categories
CATS = [
    "Food", "Travel", "Rent", "Bills",
    "Shopping", "Health", "Education", "Other"
]

METHODS = [
    "Cash", "GPay/UPI", "Bank", "Card"
]


# Add transaction
def add(uid, date, desc, amt, typ, cat, method, ikey=None):

    return db.run(
        """
        INSERT OR IGNORE INTO tx
        (uid, date, description, amount, type, category, method, ikey)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            uid,
            str(date),
            str(desc),
            float(amt),
            str(typ),
            str(cat),
            str(method),
            ikey
        )
    )


# Get user transactions
def frame(uid):

    cols = [
        "id", "date", "description",
        "amount", "type", "category", "method"
    ]

    data = db.run(
        """
        SELECT id, date, description, amount,
               type, category, method
        FROM tx
        WHERE uid=?
        ORDER BY date DESC, id DESC
        """,
        (uid,)
    )

    return pd.DataFrame(data, columns=cols)


# Import CSV file
def import_csv(uid, f, categories=None):

    d = pd.read_csv(f)

    d.columns = [str(c).strip().lower() for c in d.columns]

    required = {"date", "description", "amount", "type"}
    missing = required - set(d.columns)

    if missing:
        raise ValueError(
            f"CSV-la indha columns illa: {', '.join(sorted(missing))}"
        )

    allowed_categories = categories or CATS

    rows = []
    seen = {}

    for r in d.fillna("").to_dict("records"):

        try:
            day = pd.to_datetime(r["date"]).date()
            amount = float(r["amount"])

        except (ValueError, TypeError):
            raise ValueError("CSV-la date or amount format correct-ah illa.")

        typ = str(r["type"]).strip().lower()

        if amount <= 0:
            raise ValueError("Amount must be greater than zero.")

        if typ not in ("income", "expense"):
            raise ValueError("Type must be income or expense.")

        description = str(r["description"]).strip()

        category = str(r.get("category", "")).strip()

        if category not in allowed_categories:
            category = "Other" if "Other" in allowed_categories else allowed_categories[-1]

        method = str(r.get("method", "")).strip()

        if method not in METHODS:
            method = "Bank"

        base = f"{day}|{description}|{amount}|{typ}"

        seen[base] = seen.get(base, 0) + 1

        unique_key = f"{base}|{seen[base]}"

        rows.append(
            (
                day,
                description,
                amount,
                typ,
                category,
                method,
                unique_key
            )
        )

    return sum(
        bool(add(uid, *row))
        for row in rows
    )


# Pay bill
def pay_bill(uid, bid, categories=None):

    result = db.run(
        """
        SELECT name, amount
        FROM bills
        WHERE id=? AND uid=? AND paid=0
        """,
        (bid, uid)
    )

    if not result:
        return False

    name, amount = result[0]

    allowed_categories = categories or CATS

    if "Bills" in allowed_categories:
        category = "Bills"
    elif "Utilities" in allowed_categories:
        category = "Utilities"
    else:
        category = "Other"

    transaction = add(
        uid,
        dt.date.today(),
        "Bill: " + name,
        amount,
        "expense",
        category,
        "GPay/UPI",
        f"bill-{bid}"
    )

    if transaction:
        db.run(
            """
            UPDATE bills
            SET paid=1
            WHERE id=? AND uid=?
            """,
            (bid, uid)
        )
        return True

    return False


# Calculate savings requirement
def need(target, saved, deadline, today=None):

    today = today or dt.date.today()

    deadline_date = dt.date.fromisoformat(str(deadline))

    remaining = max(float(target) - float(saved), 0)

    days = max((deadline_date - today).days, 1)

    daily = remaining / days

    weekly = min(daily * 7, remaining)

    monthly = min(daily * 30, remaining)

    return daily, weekly, monthly


# Predict upcoming expenses
def predict(df, today=None):

    if df.empty:
        return None

    expenses = df[
        df["type"].astype(str).str.lower() == "expense"
    ].copy()

    if expenses.empty:
        return None

    expenses["date"] = pd.to_datetime(
        expenses["date"],
        errors="coerce"
    )

    expenses = expenses.dropna(subset=["date"])

    if expenses.empty:
        return None

    current_month = pd.Timestamp(
        today or dt.date.today()
    ).strftime("%Y-%m")

    expenses["month"] = expenses["date"].dt.strftime("%Y-%m")

    # Exclude current month
    expenses = expenses[
        expenses["month"] < current_month
    ]

    if expenses.empty:
        return None

    monthly = expenses.pivot_table(
        index="month",
        columns="category",
        values="amount",
        aggfunc="sum",
        fill_value=0
    )

    if len(monthly) < 2:
        return None

    return monthly.tail(3).mean()
