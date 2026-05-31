from fastapi import FastAPI, Request
from fastapi.templating import Jinja2Templates
from fastapi.staticfiles import StaticFiles
import sqlite3

app = FastAPI()

templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")

DB = "Database/finance.db"


def get_db():
    return sqlite3.connect(DB)


@app.get("/")
def home(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# ---------------- WALLETS ----------------
@app.get("/wallets")
def wallets():
    conn = get_db()
    cur = conn.cursor()

    data = cur.execute("SELECT id, name, balance FROM wallets").fetchall()

    conn.close()
    return data


# ---------------- INCOME ----------------
@app.post("/income")
def add_income(wallet_id: int, source: str = "Salary", amount: float = 0, date: str = ""):

    conn = get_db()
    cur = conn.cursor()

    if not source or source.strip() == "":
        source = "Salary"

    cur.execute(
        "INSERT INTO income (wallet_id, source, amount, date) VALUES (?, ?, ?, ?)",
        (wallet_id, source, amount, date)
    )

    cur.execute(
        "UPDATE wallets SET balance = balance + ? WHERE id=?",
        (amount, wallet_id)
    )

    conn.commit()
    conn.close()

    return {"msg": "Income added"}


# ---------------- EXPENSE ----------------
@app.post("/expense")
def add_expense(wallet_id: int, category: str, amount: float, date: str):
    conn = get_db()
    cur = conn.cursor()

    bal = cur.execute("SELECT balance FROM wallets WHERE id=?", (wallet_id,)).fetchone()

    if not bal:
        conn.close()
        return {"error": "Wallet not found"}

    if bal[0] < amount:
        conn.close()
        return {"error": "Not enough balance"}

    cur.execute(
        "INSERT INTO expenses (wallet_id, category, amount, date) VALUES (?, ?, ?, ?)",
        (wallet_id, category, amount, date)
    )

    cur.execute(
        "UPDATE wallets SET balance = balance - ? WHERE id=?",
        (amount, wallet_id)
    )

    conn.commit()
    conn.close()

    return {"msg": "Expense added"}


# ---------------- SUMMARY ----------------
@app.get("/summary/balance")
def balance():
    conn = get_db()
    cur = conn.cursor()

    total = cur.execute("SELECT SUM(balance) FROM wallets").fetchone()[0]

    conn.close()
    return {"balance": total or 0}


@app.get("/summary/income")
def income(start: str = None, end: str = None):
    conn = get_db()
    cur = conn.cursor()

    query = "SELECT SUM(amount) FROM income"
    params = []

    if start and end:
        query += " WHERE date BETWEEN ? AND ?"
        params = [start, end]

    total = cur.execute(query, params).fetchone()[0]

    conn.close()
    return {"income": total or 0}


@app.get("/summary/expense")
def expense(start: str = None, end: str = None):
    conn = get_db()
    cur = conn.cursor()

    query = "SELECT SUM(amount) FROM expenses"
    params = []

    if start and end:
        query += " WHERE date BETWEEN ? AND ?"
        params = [start, end]

    total = cur.execute(query, params).fetchone()[0]

    conn.close()
    return {"expense": total or 0}


# -------- EXPENSE CATEGORY --------
@app.get("/summary/category")
def category(start: str = None, end: str = None):
    conn = get_db()
    cur = conn.cursor()
    
    query = "SELECT category, SUM(amount) FROM expenses"
    params = []

    if start and end:
        query += " WHERE date BETWEEN ? AND ?"
        params = [start, end]

    query += " GROUP BY category"

    data = cur.execute(query, params).fetchall()
    conn.close()

    return [{"category": d[0], "total": d[1]} for d in data]


# -------- INCOME SOURCE --------
@app.get("/summary/income-by-source")
def income_by_source(start: str = None, end: str = None):
    conn = get_db()
    cur = conn.cursor()

    query = "SELECT source, SUM(amount) FROM income"
    params = []

    if start and end:
        query += " WHERE date BETWEEN ? AND ?"
        params = [start, end]

    query += " GROUP BY source"

    data = cur.execute(query, params).fetchall()
    conn.close()

    return [{"source": d[0] or "Unknown", "total": d[1]} for d in data]


# -------- INCOME BY WALLET --------
@app.get("/summary/income-by-wallet")
def income_by_wallet(start: str = None, end: str = None):
    conn = get_db()
    cur = conn.cursor()

    query = """
        SELECT wallets.name, SUM(income.amount)
        FROM income
        JOIN wallets ON income.wallet_id = wallets.id
    """

    params = []

    if start and end:
        query += " WHERE income.date BETWEEN ? AND ?"
        params = [start, end]

    query += " GROUP BY wallets.name"

    data = cur.execute(query, params).fetchall()
    conn.close()

    return [{"wallet": d[0], "total": d[1]} for d in data]


# ---------------- ASSETS ----------------

@app.post("/asset")
def add_asset(name: str, value: float):
    conn = get_db()
    cur = conn.cursor()

    if not name:
        name = "Other"

    cur.execute(
        "INSERT INTO assets (name, value) VALUES (?, ?)",
        (name, value)
    )

    conn.commit()
    conn.close()

    return {"msg": "Asset added"}


# TOTAL ASSETS
@app.get("/summary/assets")
def assets():
    conn = get_db()
    cur = conn.cursor()
    # Use 'or 0' to ensure we always return a number, never None
    result = cur.execute("SELECT SUM(value) FROM assets").fetchone()[0]
    conn.close()
    return {"assets": result if result is not None else 0}

# CATEGORY WISE ASSETS
@app.get("/assets")
def asset_list():
    conn = get_db()
    cur = conn.cursor()
    data = cur.execute("SELECT name, SUM(value) FROM assets GROUP BY name").fetchall()
    conn.close()
    # Ensure keys match what JavaScript is looking for
    return [{"name": d[0], "value": d[1]} for d in data]

@app.get("/summary/savings")
def savings(start: str = None, end: str = None):
    conn = get_db()
    cur = conn.cursor()

    query1 = "SELECT SUM(amount) FROM income"
    query2 = "SELECT SUM(amount) FROM expenses"

    params = []

    if start and end:
        query1 += " WHERE date BETWEEN ? AND ?"
        query2 += " WHERE date BETWEEN ? AND ?"
        params = [start, end]

    inc = cur.execute(query1, params).fetchone()[0] or 0
    exp = cur.execute(query2, params).fetchone()[0] or 0

    conn.close()

    return {"savings": inc - exp}

@app.get("/transactions")
def transactions(page:int=1, limit:int=10):

    offset = (page-1)*limit

    conn = get_db()
    cur = conn.cursor()

    data = cur.execute("""
    SELECT date,'Expense',category,wallets.name,amount
    FROM expenses
    JOIN wallets ON expenses.wallet_id = wallets.id

    UNION ALL

    SELECT date,'Income',source,wallets.name,amount
    FROM income
    JOIN wallets ON income.wallet_id = wallets.id

    ORDER BY date DESC
    LIMIT ? OFFSET ?
    """,(limit,offset)).fetchall()

    conn.close()

    return [{
        "date":d[0],
        "type":d[1],
        "category":d[2],
        "wallet":d[3],
        "amount":d[4]
    } for d in data]

@app.delete("/transaction/delete")
def delete_transaction(id:int):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("DELETE FROM transactions WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return {"message":"Deleted"}

@app.put("/transaction/edit")
def edit_transaction(id:int, amount:float):
    conn = get_db()
    cur = conn.cursor()

    cur.execute("UPDATE transactions SET amount=? WHERE id=?", (amount,id))
    conn.commit()
    conn.close()

    return {"message":"Updated"}
# ---------------- AI ----------------
@app.get("/ai/ask")
def ask(question: str):
    conn = get_db()
    cur = conn.cursor()

    q = question.lower()

    # 1. Where did I spend most
    if "spend most" in q:
        data = cur.execute("""
            SELECT category, SUM(amount)
            FROM expenses
            GROUP BY category
            ORDER BY SUM(amount) DESC
            LIMIT 1
        """).fetchone()

        conn.close()

        if data:
            return {"answer": f"You spent most on {data[0]} ₹{data[1]}"}


    # 2. Total expense
    elif "total expense" in q or "how much did i spend" in q:
        total = cur.execute("SELECT SUM(amount) FROM expenses").fetchone()[0] or 0
        conn.close()
        return {"answer": f"Your total expense is ₹{total}"}


    # 3. Total income
    elif "total income" in q or "income" in q:
        total = cur.execute("SELECT SUM(amount) FROM income").fetchone()[0] or 0
        conn.close()
        return {"answer": f"Your total income is ₹{total}"}


    # 4. Savings
    elif "save" in q or "savings" in q:
        income = cur.execute("SELECT SUM(amount) FROM income").fetchone()[0] or 0
        expense = cur.execute("SELECT SUM(amount) FROM expenses").fetchone()[0] or 0

        conn.close()

        return {"answer": f"Your savings is ₹{income-expense}"}


    # 5. Wallet used most
    elif "wallet used most" in q or "which wallet" in q:
        data = cur.execute("""
        SELECT wallets.name, SUM(expenses.amount)
        FROM expenses
        JOIN wallets ON expenses.wallet_id = wallets.id
        GROUP BY wallets.name
        ORDER BY SUM(expenses.amount) DESC
        LIMIT 1
        """).fetchone()

        conn.close()

        if data:
            return {"answer": f"You used {data[0]} wallet most ₹{data[1]}"}


    # 6. Highest income source
    elif "income source" in q or "earn most" in q:
        data = cur.execute("""
        SELECT source, SUM(amount)
        FROM income
        GROUP BY source
        ORDER BY SUM(amount) DESC
        LIMIT 1
        """).fetchone()

        conn.close()

        if data:
            return {"answer": f"You earn most from {data[0]} ₹{data[1]}"}


    # 7. Total assets
    elif "assets" in q:
        total = cur.execute("SELECT SUM(value) FROM assets").fetchone()[0] or 0
        conn.close()
        return {"answer": f"Your total assets is ₹{total}"}


    # 8. Highest asset
    elif "highest asset" in q:
        data = cur.execute("""
        SELECT name, value
        FROM assets
        ORDER BY value DESC
        LIMIT 1
        """).fetchone()

        conn.close()

        if data:
            return {"answer": f"Your highest asset is {data[0]} ₹{data[1]}"}


    # 9. Expense today
    elif "today" in q:
        data = cur.execute("""
        SELECT SUM(amount)
        FROM expenses
        WHERE date = DATE('now')
        """).fetchone()[0] or 0

        conn.close()

        return {"answer": f"You spent ₹{data} today"}


    # 10. Expense this month
    elif "this month" in q:
        data = cur.execute("""
        SELECT SUM(amount)
        FROM expenses
        WHERE strftime('%m', date) = strftime('%m', 'now')
        """).fetchone()[0] or 0

        conn.close()

        return {"answer": f"You spent ₹{data} this month"}


    conn.close()

    return {"answer": "Try asking about spending, income, savings, wallet, assets"}