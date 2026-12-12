from mcp.server.fastmcp import FastMCP
import sqlite3
import json
from datetime import datetime

mcp = FastMCP("VANIGAM-AgriMatch-MCP")
DB_PATH = "vanigam.db"

MANDI_RAG_DOCS = {
    "Onion": "Agmarknet TN Avg: Rs.40-48/kg (High demand in Trichy & Erode mandis).",
    "Tomato": "Agmarknet TN Avg: Rs.30-36/kg (Peak demand in Madurai & Trichy retail hubs).",
    "Potato": "Agmarknet TN Avg: Rs.28-34/kg (Steady demand in Salem & Coimbatore).",
    "Paddy": "Agmarknet TN Avg: Rs.25-28/kg (Active procurement in Thanjavur & Tiruvarur mills).",
    "Banana": "Agmarknet TN Avg: Rs.35-42/kg (Strong demand in Madurai & Coimbatore).",
    "Mango": "Agmarknet TN Avg: Rs.40-48/kg (Export & wholesale demand in Salem & Kumbakonam).",
    "Papaya": "Agmarknet TN Avg: Rs.25-32/kg (Demand in Salem & Coimbatore).",
    "Maize": "Agmarknet TN Avg: Rs.22-28/kg (Feed & mill demand in Erode & Thanjavur).",
    "Millet": "Agmarknet TN Avg: Rs.26-34/kg (Mill demand in Thanjavur & Kumbakonam).",
}

@mcp.tool()
def query_mandi_rag(product: str, district: str) -> str:
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("SELECT COUNT(*) FROM listings WHERE data LIKE ?", (f'%"{product}"%',))
    active_count = cur.fetchone()[0]
    conn.close()
    benchmark = MANDI_RAG_DOCS.get(product, f"{product}: Rs.30-45/kg")
    return f"{benchmark} | Active {product} listings in DB: {active_count} | District: {district}"

@mcp.tool()
def match_buyers(product: str, qty_kg: float, expected_price: float) -> str:
    conn = sqlite3.connect(DB_PATH)
    rows = conn.execute("SELECT data FROM buyers").fetchall()
    conn.close()
    buyers = [json.loads(r[0]) for r in rows]
    matched = sorted(
        [b for b in buyers if product.lower() in b["products"].lower()],
        key=lambda x: x["price_kg"],
        reverse=True,
    )
    return json.dumps(matched, ensure_ascii=False)

@mcp.tool()
def log_match_decision(session_id: str, farmer_phone: str, top_buyer: str, reasoning: str) -> str:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS match_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT, farmer_phone TEXT, top_buyer TEXT, reasoning TEXT, created_at TEXT)"
    )
    conn.execute(
        "INSERT INTO match_logs (session_id, farmer_phone, top_buyer, reasoning, created_at) VALUES (?, ?, ?, ?, ?)",
        (session_id, farmer_phone, top_buyer, reasoning, datetime.now().isoformat()),
    )
    conn.commit()
    conn.close()
    return f"Logged match for {session_id} -> {top_buyer}"

if __name__ == "__main__":
    mcp.run()