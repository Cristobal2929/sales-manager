# -*- coding: utf-8 -*-
import os
import sqlite3
import datetime
from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, RedirectResponse

app = FastAPI()

DB_PATH = os.getenv("SQLITE_DB", "sales.db")


def init_db():
    """Create the SQLite database and the sales table if they do not exist."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            product TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            price REAL NOT NULL,
            date TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


def get_today_sales():
    """Return a list of (product, quantity, price) tuples for the current day."""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    today = datetime.date.today().isoformat()
    cur.execute(
        "SELECT product, quantity, price FROM sales WHERE date = ?", (today,)
    )
    rows = cur.fetchall()
    conn.close()
    return rows


@app.on_event("startup")
def startup_event():
    init_db()


@app.get("/", response_class=HTMLResponse)
def read_root():
    rows = get_today_sales()
    total = sum(q * p for _, q, p in rows)

    # Build table rows
    rows_html = "\n".join(
        f"<tr><td>{product}</td><td>{quantity}</td>"
        f"<td>{price:.2f}</td><td>{quantity * price:.2f}</td></tr>"
        for product, quantity, price in rows
    )

    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <title>Daily Sales Manager</title>
        <style>
            body {{font-family: Arial, sans-serif; margin: 20px; background:#f5f5f5;}}
            .container {{max-width: 800px; margin: auto; background:#fff; padding:20px;
                         border-radius:8px; box-shadow:0 2px 4px rgba(0,0,0,0.1);}}
            h1 {{text-align:center;}}
            form {{display:flex; flex-wrap:wrap; gap:10px; margin-bottom:20px;}}
            input[type=text], input[type=number] {{flex:1; padding:8px; border:1px solid #ccc;
                                                    border-radius:4px;}}
            button {{padding:10px 20px; background:#28a745; color:#fff; border:none;
                     border-radius:4px; cursor:pointer;}}
            button:hover {{background:#218838;}}
            table {{width:100%; border-collapse:collapse; margin-top:10px;}}
            th, td {{border:1px solid #ddd; padding:8px; text-align:left;}}
            th {{background:#f2f2f2;}}
            @media (max-width:600px) {{form {{flex-direction:column;}}}}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>Daily Sales Manager</h1>
            <form method="post" action="/add">
                <input type="text" name="product" placeholder="Product" required>
                <input type="number" name="quantity" placeholder="Quantity" min="1" required>
                <input type="number" step="0.01" name="price" placeholder="Price" min="0" required>
                <button type="submit">Add Sale</button>
            </form>
            <table>
                <thead>
                    <tr>
                        <th>Product</th>
                        <th>Quantity</th>
                        <th>Price</th>
                        <th>Subtotal</th>
                    </tr>
                </thead>
                <tbody>
                    {rows_html if rows_html else "<tr><td colspan='4' style='text-align:center;'>No sales yet.</td></tr>"}
                </tbody>
            </table>
            <h2>Total: ${total:.2f}</h2>
        </div>
    </body>
    </html>
    """
    return HTMLResponse(content=html_content)


@app.post("/add")
def add_sale(
    product: str = Form(...),
    quantity: int = Form(...),
    price: float = Form(...)
):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    today = datetime.date.today().isoformat()
    cur.execute(
        "INSERT INTO sales (product, quantity, price, date) VALUES (?,?,?,?)",
        (product, quantity, price, today)
    )
    conn.commit()
    conn.close()
    return RedirectResponse(url="/", status_code=303)


if __name__ == "__main__":
    import os, uvicorn
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))))