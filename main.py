from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from typing import Dict, List, Optional
from datetime import datetime
import urllib.request
import json
import sqlite3
import sys

app = FastAPI(title="VANIGAM Marketplace & USSD Platform API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

class MonitorWSManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)

    async def broadcast(self, event_type: str, payload: dict):
        message = json.dumps({
            "event": event_type,
            "timestamp": datetime.now().isoformat(),
            "data": payload
        }, ensure_ascii=False)
        for conn in list(self.active_connections):
            try:
                await conn.send_text(message)
            except Exception:
                self.disconnect(conn)

ws_manager = MonitorWSManager()


FARMER_CONSENT: Dict[str, bool] = {}
SESSIONS: Dict[str, dict] = {}
CHECKPOINTS: Dict[str, dict] = {}

FARMERS_DB: List[dict] = [
    {
        "id": "FRM-101", "name": "Anand", "phone": "+919842100101",
        "village": "Melur", "district": "Madurai", "land": "2.5 Acres",
        "crops": "Tomato, Onion", "qty": "500 kg", "expected_price": "₹20/kg",
        "reg_date": "2026-11-12", "status": "Verified"
    },
    {
        "id": "FRM-102", "name": "Bala", "phone": "+919842100102",
        "village": "Perundurai", "district": "Erode", "land": "4.0 Acres",
        "crops": "Onion, Turmeric", "qty": "300 kg", "expected_price": "₹25/kg",
        "reg_date": "2026-11-20", "status": "Verified"
    },
    {
        "id": "FRM-103", "name": " Ravi", "phone": "+919842100103",
        "village": "Orathanadu", "district": "Thanjavur", "land": "6.0 Acres",
        "crops": "Paddy", "qty": "1 tonne", "expected_price": "₹2,400/quintal",
        "reg_date": "2026-12-01", "status": "Pending"
    },
]

BUYERS_DB: List[dict] = [
    {
        "id": "BUY-201", "company": "Kaveri Fresh Mart", "phone": "+919000011111",
        "location": "Trichy", "products": "Onion, Tomato, Potato", "req_qty": "2,000 kg",
        "price_kg": 48, "status": "Verified",
        "history": ["2026-12-05: 400kg Onion @ ₹46/kg", "2026-12-01: 300kg Tomato @ ₹34/kg"]
    },
    {
        "id": "BUY-202", "company": "Kongu Wholesale", "phone": "+919000022222",
        "location": "Erode", "products": "Onion, Tomato, Maize", "req_qty": "1,500 kg",
        "price_kg": 44, "status": "Verified",
        "history": ["2026-12-03: 600kg Onion @ ₹43/kg"]
    },
    {
        "id": "BUY-203", "company": "Cauvery Paddy Mill", "phone": "+919000055555",
        "location": "Thanjavur", "products": "Paddy, Maize, Millet", "req_qty": "5,000 kg",
        "price_kg": 28, "status": "Verified",
        "history": ["2026-12-06: 2,000kg Paddy @ ₹27/kg"]
    },
    {
        "id": "BUY-204", "company": "Madurai Agri Mart", "phone": "+919000033333",
        "location": "Madurai", "products": "Tomato, Onion, Banana, Mango", "req_qty": "1,800 kg",
        "price_kg": 42, "status": "Verified",
        "history": ["2026-12-04: 500kg Tomato @ ₹40/kg"]
    },
    {
        "id": "BUY-205", "company": "Salem Farmers Hub", "phone": "+919000044444",
        "location": "Salem", "products": "Tomato, Potato, Mango, Papaya", "req_qty": "1,200 kg",
        "price_kg": 39, "status": "Verified",
        "history": ["2026-12-02: 350kg Potato @ ₹36/kg"]
    },
    {
        "id": "BUY-206", "company": "Coimbatore Greens", "phone": "+919000066666",
        "location": "Coimbatore", "products": "Onion, Potato, Banana, Papaya", "req_qty": "2,200 kg",
        "price_kg": 41, "status": "Verified",
        "history": ["2026-12-05: 450kg Banana @ ₹39/kg"]
    },
    {
        "id": "BUY-207", "company": "Delta Grain Traders", "phone": "+919000077777",
        "location": "Tiruvarur", "products": "Paddy, Millet, Maize", "req_qty": "4,000 kg",
        "price_kg": 26, "status": "Verified",
        "history": ["2026-12-01: 1,500kg Paddy @ ₹25/kg"]
    },
    {
        "id": "BUY-208", "company": "Kumbakonam Agro Exports", "phone": "+919000088888",
        "location": "Kumbakonam", "products": "Paddy, Banana, Mango, Millet", "req_qty": "3,000 kg",
        "price_kg": 30, "status": "Verified",
        "history": ["2026-12-04: 800kg Mango @ ₹45/kg"]
    },
]

LISTINGS_DB: List[dict] = [
    {
        "id": "LST-301", "farmer": "Anand", "phone": "+919842100101",
        "category": "Vegetables", "product": "Tomato", "qty": "500 kg",
        "price": "₹20/kg", "harvest_date": "2026-12-08", "expiry": "2026-12-15", "status": "Available"
    },
    {
        "id": "LST-302", "farmer": "Bala", "phone": "+919842100102",
        "category": "Vegetables", "product": "Onion", "qty": "300 kg",
        "price": "₹25/kg", "harvest_date": "2026-12-09", "expiry": "2026-12-20", "status": "Available"
    },
    {
        "id": "LST-303", "farmer": "Ravi", "phone": "+919842100103",
        "category": "Grains", "product": "Paddy", "qty": "1 tonne",
        "price": "₹2,400/quintal", "harvest_date": "2026-12-07", "expiry": "2027-01-10", "status": "Available"
    },
]

STATS = {
    "pending_orders": 14,
    "successful_matches": 128,
    "total_transactions": 116,
    "revenue_inr": 48500,
}


DB_PATH = "vanigam.db"

def init_and_load_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS farmers (id TEXT PRIMARY KEY, data TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS buyers (id TEXT PRIMARY KEY, data TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS listings (id TEXT PRIMARY KEY, data TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS stats (key TEXT PRIMARY KEY, value INTEGER)")
    cur.execute("CREATE TABLE IF NOT EXISTS sms_logs (id INTEGER PRIMARY KEY AUTOINCREMENT, phone TEXT, sms_text TEXT, created_at TEXT)")

    if cur.execute("SELECT COUNT(*) FROM farmers").fetchone()[0] == 0:
        for f in FARMERS_DB:
            cur.execute("INSERT INTO farmers VALUES (?, ?)", (f["id"], json.dumps(f, ensure_ascii=False)))
    if cur.execute("SELECT COUNT(*) FROM buyers").fetchone()[0] == 0:
        for b in BUYERS_DB:
            cur.execute("INSERT INTO buyers VALUES (?, ?)", (b["id"], json.dumps(b, ensure_ascii=False)))
    if cur.execute("SELECT COUNT(*) FROM listings").fetchone()[0] == 0:
        for l in LISTINGS_DB:
            cur.execute("INSERT INTO listings VALUES (?, ?)", (l["id"], json.dumps(l, ensure_ascii=False)))
    if cur.execute("SELECT COUNT(*) FROM stats").fetchone()[0] == 0:
        for k, v in STATS.items():
            cur.execute("INSERT INTO stats VALUES (?, ?)", (k, v))
    conn.commit()

    FARMERS_DB[:] = [json.loads(r[0]) for r in cur.execute("SELECT data FROM farmers").fetchall()]
    BUYERS_DB[:] = [json.loads(r[0]) for r in cur.execute("SELECT data FROM buyers").fetchall()]
    LISTINGS_DB[:] = [json.loads(r[0]) for r in cur.execute("SELECT data FROM listings").fetchall()]
    for k, v in cur.execute("SELECT key, value FROM stats").fetchall():
        STATS[k] = v
    conn.close()

def save_to_db():
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("DELETE FROM farmers")
    cur.execute("DELETE FROM buyers")
    for b in BUYERS_DB:
        cur.execute("INSERT INTO buyers VALUES (?, ?)", (b["id"], json.dumps(b, ensure_ascii=False)))
    for f in FARMERS_DB:
        cur.execute("INSERT INTO farmers VALUES (?, ?)", (f["id"], json.dumps(f, ensure_ascii=False)))
    cur.execute("DELETE FROM listings")
    for l in LISTINGS_DB:
        cur.execute("INSERT INTO listings VALUES (?, ?)", (l["id"], json.dumps(l, ensure_ascii=False)))
    for k, v in STATS.items():
        cur.execute("INSERT OR REPLACE INTO stats VALUES (?, ?)", (k, v))
    conn.commit()
    conn.close()

def save_sms_to_db(phone: str, sms_text: str):
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "INSERT INTO sms_logs (phone, sms_text, created_at) VALUES (?, ?, ?)",
        (phone, sms_text, datetime.now().isoformat())
    )
    conn.commit()
    conn.close()

init_and_load_db()

async def run_mcp_rag_pipeline(session_id: str, prod_key: str, qty: float, exp_price: float, address: str, farmer_phone: str):
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    server_params = StdioServerParameters(command=sys.executable, args=["mcp_server.py"])
    async with stdio_client(server_params) as (read, write):
        async with ClientSession(read, write) as mcp_session:
            await mcp_session.initialize()
            rag_res = await mcp_session.call_tool("query_mandi_rag", {"product": prod_key, "district": address})
            mandi_ref = rag_res.content[0].text

            buyers_res = await mcp_session.call_tool("match_buyers", {"product": prod_key, "qty_kg": qty, "expected_price": exp_price})
            matched_buyers = json.loads(buyers_res.content[0].text)

            ai_reasoning = f"MCP + RAG matched {len(matched_buyers)} buyers against {mandi_ref}."
            try:
                prompt = (
                    f"Farmer sells {qty}kg {prod_key} in {address} expecting Rs.{exp_price}/kg. "
                    f"Mandi RAG: {mandi_ref}. Top buyer: {matched_buyers[0]['company'] if matched_buyers else 'None'}. "
                    "Reply in 1 short sentence explaining why this is a fair match."
                )
                req_ollama = urllib.request.Request(
                    "http://localhost:11434/api/generate",
                    data=json.dumps({"model": "llama3.2", "prompt": prompt, "stream": False}).encode(),
                    headers={"Content-Type": "application/json"},
                )
                with urllib.request.urlopen(req_ollama, timeout=15) as resp:
                    ai_reasoning = json.loads(resp.read().decode()).get("response", ai_reasoning).strip()
            except Exception:
                pass

            top_name = matched_buyers[0]["company"] if matched_buyers else "NEEDS_HUMAN_REVIEW"
            await mcp_session.call_tool("log_match_decision", {
                "session_id": session_id,
                "farmer_phone": farmer_phone,
                "top_buyer": top_name,
                "reasoning": ai_reasoning,
            })
            return mandi_ref, matched_buyers, ai_reasoning

MARKET_PRICES = {
    "Onion": {"en": "Onion: Rs.40-48/kg", "ta": "வெங்காயம்: Rs.40-48/kg"},
    "Tomato": {"en": "Tomato: Rs.30-36/kg", "ta": "தக்காளி: Rs.30-36/kg"},
    "Potato": {"en": "Potato: Rs.28-34/kg", "ta": "உருளை: Rs.28-34/kg"},
    "Paddy": {"en": "Paddy: Rs.25-28/kg", "ta": "நெல்: Rs.25-28/kg"},
}

CATEGORIES = {"1": {"en": "Vegetables", "ta": "காய்கறிகள்"}, "2": {"en": "Fruits", "ta": "பழங்கள்"}, "3": {"en": "Grains", "ta": "தானியங்கள்"}}
PRODUCTS = {
    "1": {
        "1": {"key": "Tomato", "en": "Tomato", "ta": "தக்காளி"},
        "2": {"key": "Onion", "en": "Onion", "ta": "வெங்காயம்"},
        "3": {"key": "Potato", "en": "Potato", "ta": "உருளைக்கிழங்கு"},
    },
    "2": {
        "1": {"key": "Banana", "en": "Banana", "ta": "வாழை"},
        "2": {"key": "Mango", "en": "Mango", "ta": "மாம்பழம்"},
        "3": {"key": "Papaya", "en": "Papaya", "ta": "பப்பாளி"},
    },
    "3": {
        "1": {"key": "Paddy", "en": "Paddy", "ta": "நெல்"},
        "2": {"key": "Maize", "en": "Maize", "ta": "மக்காச்சோளம்"},
        "3": {"key": "Millet", "en": "Millet", "ta": "சிறுதானியம்"},
    },
}

class UssdRequest(BaseModel):
    sessionId: str
    phoneNumber: str
    serviceCode: str = "*432#"
    text: str = ""

class ListingInput(BaseModel):
    farmer: str
    category: str
    product: str
    qty: str
    price: str
    harvest_date: str = "2026-12-10"
    expiry: str = "2026-12-20"
    status: str = "Available"

def build_dashboard_snapshot():
    active_ussd = sum(1 for s in SESSIONS.values() if s.get("status") == "ACTIVE")
    return {
        "kpis": {
            "total_farmers": len(FARMERS_DB),
            "total_buyers": len(BUYERS_DB),
            "active_listings": sum(1 for l in LISTINGS_DB if l["status"] == "Available"),
            "pending_orders": STATS["pending_orders"],
            "successful_matches": STATS["successful_matches"],
            "total_transactions": STATS["total_transactions"],
            "active_ussd_sessions": active_ussd,
            "revenue_inr": STATS["revenue_inr"],
        },
        "farmers": FARMERS_DB,
        "buyers": BUYERS_DB,
        "listings": LISTINGS_DB,
    }

@app.get("/api/dashboard")
async def get_dashboard():
    return build_dashboard_snapshot()

@app.post("/api/farmers/{farmer_id}/status")
async def update_farmer_status(farmer_id: str, status: str):
    for f in FARMERS_DB:
        if f["id"] == farmer_id:
            f["status"] = status
            save_to_db()
            await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
            return {"updated": f}
    return {"error": "Farmer not found"}

@app.post("/api/listings")
async def add_listing(item: ListingInput):
    new_item = {
        "id": f"LST-{300 + len(LISTINGS_DB) + 1}",
        "farmer": item.farmer,
        "phone": "+919800000000",
        "category": item.category,
        "product": item.product,
        "qty": item.qty,
        "price": item.price,
        "harvest_date": item.harvest_date,
        "expiry": item.expiry,
        "status": item.status,
    }
    LISTINGS_DB.insert(0, new_item)
    save_to_db()
    await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
    return new_item

@app.delete("/api/listings/{listing_id}")
async def delete_listing(listing_id: str):
    global LISTINGS_DB
    LISTINGS_DB = [l for l in LISTINGS_DB if l["id"] != listing_id]
    save_to_db()
    await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
    return {"deleted": listing_id}

@app.websocket("/ws/monitor")
async def websocket_monitor(websocket: WebSocket):
    await ws_manager.connect(websocket)
    try:
        await websocket.send_text(json.dumps({
            "event": "DASHBOARD_SYNC",
            "timestamp": datetime.now().isoformat(),
            "data": build_dashboard_snapshot()
        }, ensure_ascii=False))
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)

@app.post("/api/simulate-drop/{phone_number}")
async def simulate_network_drop(phone_number: str):
    active = next((s for s in SESSIONS.values() if s["phone"] == phone_number and s["status"] == "ACTIVE"), None)
    if not active:
        return {"status": "no_active_session"}
    active["status"] = "INTERRUPTED"
    CHECKPOINTS[phone_number] = active.copy()
    await ws_manager.broadcast("FAILURE_NETWORK_DROP", active)
    await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
    return {"status": "dropped_and_checkpointed", "session": active}

@app.post("/api/operator/approve/{session_id}")
async def operator_approve_match(session_id: str, buyer_name: str):
    session = SESSIONS.get(session_id)
    if not session:
        return {"error": "Session not found"}
    session["status"] = "OPERATOR_APPROVED"
    session["matched_buyer"] = buyer_name
    STATS["successful_matches"] += 1
    STATS["total_transactions"] += 1
    STATS["revenue_inr"] += 250
    save_to_db()
    await ws_manager.broadcast("HUMAN_APPROVED", session)
    await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
    return {"status": "approved", "session": session}

def _is_pos_num(val: str) -> bool:
    try:
        return float(val.strip()) > 0
    except ValueError:
        return False

@app.post("/ussd", response_class=PlainTextResponse)
async def ussd_webhook(req: UssdRequest):
    phone = req.phoneNumber
    text = req.text.strip()
    parts = [p for p in text.split("*") if p != ""]

    if req.serviceCode not in ("*432#", "*432*0#"):
        return "END Invalid USSD code. Please dial *432# for VANIGAM."

    if req.serviceCode == "*432*0#":
        FARMER_CONSENT[phone] = False
        CHECKPOINTS.pop(phone, None)
        await ws_manager.broadcast("CONSENT_WITHDRAWN", {"phone": phone})
        return "END Consent withdrawn / உங்கள் சம்மதம் திரும்பப் பெறப்பட்டது."

    if phone in CHECKPOINTS and len(parts) == 0:
        cp = CHECKPOINTS[phone]
        await ws_manager.broadcast("CHECKPOINT_PROMPTED", cp)
        return "CON Previous session dropped.\n1. Resume\n2. Start New"

    if phone in CHECKPOINTS and len(parts) >= 1 and parts[0] in ("1", "2"):
        if parts[0] == "1":
            cp = CHECKPOINTS.pop(phone)
            parts = cp["parts"] + parts[1:]
        else:
            CHECKPOINTS.pop(phone)
            parts = parts[1:]

    if len(parts) == 0:
        SESSIONS[req.sessionId] = {"sessionId": req.sessionId, "phone": phone, "parts": parts, "status": "ACTIVE"}
        await ws_manager.broadcast("SESSION_STARTED", {"sessionId": req.sessionId, "phone": phone})
        await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
        return "CON Select Preferred Language:\n1. English\n2. தமிழ் (Tamil)"

    while parts and parts[0] not in ("1", "2"):
        parts.pop(0)
        if not parts:
            return "CON Invalid option. Select Preferred Language:\n1. English\n2. தமிழ் (Tamil)"
    lang = "en" if parts[0] == "1" else "ta"
    session_data = {"sessionId": req.sessionId, "phone": phone, "lang": lang, "parts": parts, "status": "ACTIVE"}
    SESSIONS[req.sessionId] = session_data

    if len(parts) == 1:
        FARMER_CONSENT[phone] = True
        await ws_manager.broadcast("SESSION_UPDATE", session_data)
        if lang == "en":
            return "CON Welcome to VANIGAM\n1. Sell Product\n2. Buy Product\n3. Check Market Price\n4. My Listing"
        return "CON வணிகம்-க்கு வரவேற்கிறோம்\n1. பொருள் விற்க (Sell)\n2. பொருள் வாங்க (Buy)\n3. சந்தை விலை (Market Price)\n4. என் பட்டியல் (My Listing)"

    while len(parts) > 1 and parts[1] not in ("1", "2", "3", "4"):
        parts.pop(1)
        if len(parts) == 1:
            if lang == "en":
                return "CON Invalid option. Welcome to VANIGAM\n1. Sell Product\n2. Buy Product\n3. Check Market Price\n4. My Listing"
            return "CON தவறான தேர்வு. வணிகம்-க்கு வரவேற்கிறோம்\n1. பொருள் விற்க (Sell)\n2. பொருள் வாங்க (Buy)\n3. சந்தை விலை (Market Price)\n4. என் பட்டியல் (My Listing)"
    action = parts[1]

    if action == "3":
        SESSIONS[req.sessionId]["status"] = "COMPLETED"
        await ws_manager.broadcast("MARKET_PRICE_CHECKED", session_data)
        await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
        lines = [v[lang] for v in MARKET_PRICES.values()]
        return ("END Today's Market Prices:\n" if lang == "en" else "END இன்றைய சந்தை விலை:\n") + "\n".join(lines)

    if action == "4":
        SESSIONS[req.sessionId]["status"] = "COMPLETED"
        mine = [l for l in LISTINGS_DB if l["phone"] == phone]
        await ws_manager.broadcast("MY_LISTINGS_VIEWED", {"phone": phone, "count": len(mine)})
        if not mine:
            return "END No listings registered yet." if lang == "en" else "END இதுவரை பதிவுகள் இல்லை."
        summary = "\n".join([f"- {l['product']} {l['qty']} @ {l['price']}" for l in mine[:3]])
        return ("END Your Listings:\n" if lang == "en" else "END உங்கள் பதிவுகள்:\n") + summary

    if action == "2":
        if len(parts) == 2:
            await ws_manager.broadcast("BUY_MENU_OPENED", session_data)
            return "CON Select Category to Buy:\n1. Vegetables\n2. Fruits\n3. Grains" if lang == "en" else "CON வாங்க வேண்டிய வகை:\n1. காய்கறிகள்\n2. பழங்கள்\n3. தானியங்கள்"

        while len(parts) > 2 and parts[2] not in ("1", "2", "3"):
            parts.pop(2)
            if len(parts) == 2:
                return "CON Invalid category.\n1. Vegetables\n2. Fruits\n3. Grains" if lang == "en" else "CON தவறான வகை.\n1. காய்கறிகள்\n2. பழங்கள்\n3. தானியங்கள்"

        cat_id = parts[2]
        cat_items = PRODUCTS.get(cat_id, PRODUCTS["1"])

        if len(parts) == 3:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            opts = "\n".join([f"{k}. {v[lang]}" for k, v in cat_items.items()])
            return ("CON Select Product:\n" if lang == "en" else "CON பொருளைத் தேர்ந்தெடுக்கவும்:\n") + opts

        while len(parts) > 3 and parts[3] not in cat_items:
            parts.pop(3)
            if len(parts) == 3:
                opts = "\n".join([f"{k}. {v[lang]}" for k, v in cat_items.items()])
                return ("CON Invalid product. Select Product:\n" if lang == "en" else "CON தவறான பொருள். தேர்ந்தெடுக்கவும்:\n") + opts

        prod_obj = cat_items.get(parts[3], cat_items["2"])
        prod_key = prod_obj["key"]
        prod_label = prod_obj[lang]

        if len(parts) == 4:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return f"CON Enter required {prod_label} quantity (kg):" if lang == "en" else f"CON தேவையான {prod_label} அளவு (கிலோவில்) உள்ளிடவும்:"

        while len(parts) > 4 and not _is_pos_num(parts[4]):
            parts.pop(4)
            if len(parts) == 4:
                return f"CON Invalid quantity. Enter {prod_label} quantity (kg):" if lang == "en" else f"CON தவறான அளவு. {prod_label} அளவு (கிலோவில்) உள்ளிடவும்:"

        if len(parts) == 5:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return "CON Enter your offer price (Rs/kg):" if lang == "en" else "CON உங்கள் வாங்கும் விலை (Rs/kg) உள்ளிடவும்:"

        while len(parts) > 5 and not _is_pos_num(parts[5]):
            parts.pop(5)
            if len(parts) == 5:
                return "CON Invalid price. Enter price (Rs/kg):" if lang == "en" else "CON தவறான விலை. விலை (Rs/kg) உள்ளிடவும்:"

        if len(parts) == 6:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return "CON Enter your address / location:" if lang == "en" else "CON உங்கள் முகவரி / இடம் உள்ளிடவும்:"

        if len(parts) == 7:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return "CON Enter your phone number:" if lang == "en" else "CON உங்கள் தொலைபேசி எண்ணை உள்ளிடவும்:"

        while len(parts) > 7 and not (len(parts[7].strip()) == 10 and parts[7].strip().isdigit()):
            parts.pop(7)
            if len(parts) == 7:
                return "CON Invalid phone number. Enter exact 10-digit phone number:" if lang == "en" else "CON தவறான எண். 10 இலக்க தொலைபேசி எண்ணை உள்ளிடவும்:"

        if len(parts) >= 8:
            req_qty = float(parts[4])
            offer_price = float(parts[5])
            address = parts[6]
            buyer_phone = parts[7]
            SESSIONS[req.sessionId]["status"] = "COMPLETED"

            new_buyer = {
                "id": f"BUY-{200 + len(BUYERS_DB) + 1}",
                "company": f"Buyer ({buyer_phone[-4:]})",
                "phone": buyer_phone,
                "location": address,
                "products": prod_key,
                "req_qty": f"{int(req_qty)} kg",
                "price_kg": int(offer_price),
                "status": "Verified",
                "history": [f"{datetime.now().strftime('%Y-%m-%d')}: Requested {int(req_qty)}kg {prod_key} @ ₹{int(offer_price)}/kg"],
            }
            BUYERS_DB.insert(0, new_buyer)

            def _num_price(p_str: str) -> float:
                digits = "".join(ch for ch in str(p_str) if ch.isdigit() or ch == ".")
                return float(digits) if digits else 9999.0

            matched_sellers = sorted(
                [l for l in LISTINGS_DB if prod_key.lower() in l["product"].lower() and l["status"] == "Available"],
                key=lambda x: _num_price(x["price"]),
            )

            if matched_sellers:
                STATS["successful_matches"] += 1
                STATS["total_transactions"] += 1
                STATS["revenue_inr"] += 250
                seller_lines = [
                    f"{idx+1}. {s['farmer']} ({s['phone']}) - {s['qty']} @ {s['price']}" + (" [Best Price]" if idx == 0 else "")
                    for idx, s in enumerate(matched_sellers)
                ]
                sms_body = (
                    f"VANIGAM SMS to Buyer {buyer_phone}:\n"
                    f"Sellers for {int(req_qty)}kg {prod_key} (Price Comparison - Lowest First):\n" + "\n".join(seller_lines)
                )
            else:
                STATS["pending_orders"] += 1
                sms_body = (
                    f"VANIGAM SMS to Buyer {buyer_phone}:\n"
                    f"Your request for {int(req_qty)}kg {prod_key} @ Rs.{int(offer_price)}/kg in {address} is registered. We will SMS you when a seller lists it."
                )

            save_to_db()
            save_sms_to_db(buyer_phone, sms_body)
            await ws_manager.broadcast("BUYER_INTEREST_LOGGED", {"buyer": new_buyer, "sellers_found": len(matched_sellers)})
            await ws_manager.broadcast("SMS_SENT_TO_FARMER", {"to": buyer_phone, "sms_text": sms_body})
            await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())

            return (
                "END Your buy request is registered. You will receive an SMS with seller price comparison."
                if lang == "en"
                else "END உங்கள் வாங்கும் கோரிக்கை பதிவு செய்யப்பட்டது. விற்பனையாளர் விலை ஒப்பீடு SMS மூலம் வரும்."
            )

    if action == "1":
        if len(parts) == 2:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return "CON Select Category:\n1. Vegetables\n2. Fruits\n3. Grains" if lang == "en" else "CON வகையைத் தேர்ந்தெடுக்கவும்:\n1. காய்கறிகள்\n2. பழங்கள்\n3. தானியங்கள்"

        while len(parts) > 2 and parts[2] not in ("1", "2", "3"):
            parts.pop(2)
            if len(parts) == 2:
                return "CON Invalid category.\n1. Vegetables\n2. Fruits\n3. Grains" if lang == "en" else "CON தவறான வகை.\n1. காய்கறிகள்\n2. பழங்கள்\n3. தானியங்கள்"

        cat_id = parts[2]
        cat_label = CATEGORIES.get(cat_id, CATEGORIES["1"])["en"]
        cat_items = PRODUCTS.get(cat_id, PRODUCTS["1"])

        if len(parts) == 3:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            opts = "\n".join([f"{k}. {v[lang]}" for k, v in cat_items.items()])
            return ("CON Select Product:\n" if lang == "en" else "CON பொருளைத் தேர்ந்தெடுக்கவும்:\n") + opts

        while len(parts) > 3 and parts[3] not in cat_items:
            parts.pop(3)
            if len(parts) == 3:
                opts = "\n".join([f"{k}. {v[lang]}" for k, v in cat_items.items()])
                return ("CON Invalid product. Select Product:\n" if lang == "en" else "CON தவறான பொருள். தேர்ந்தெடுக்கவும்:\n") + opts

        prod_obj = cat_items.get(parts[3], cat_items["2"])
        prod_key = prod_obj["key"]
        prod_label = prod_obj[lang]

        if len(parts) == 4:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return f"CON Enter {prod_label} quantity (kg):" if lang == "en" else f"CON {prod_label} அளவு (கிலோவில்) உள்ளிடவும்:"

        while len(parts) > 4 and not _is_pos_num(parts[4]):
            parts.pop(4)
            if len(parts) == 4:
                return f"CON Invalid quantity. Enter {prod_label} quantity (kg):" if lang == "en" else f"CON தவறான அளவு. {prod_label} அளவு (கிலோவில்) உள்ளிடவும்:"

        if len(parts) == 5:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return "CON Enter expected price (Rs/kg):" if lang == "en" else "CON எதிர்பார்க்கும் விலை (Rs/kg) உள்ளிடவும்:"

        while len(parts) > 5 and not _is_pos_num(parts[5]):
            parts.pop(5)
            if len(parts) == 5:
                return "CON Invalid price. Enter expected price (Rs/kg):" if lang == "en" else "CON தவறான விலை. விலை (Rs/kg) உள்ளிடவும்:"

        if len(parts) == 6:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return "CON Enter your address / district:" if lang == "en" else "CON உங்கள் முகவரி / மாவட்டம் உள்ளிடவும்:"

        if len(parts) == 7:
            await ws_manager.broadcast("SESSION_UPDATE", session_data)
            return "CON Enter your phone number:" if lang == "en" else "CON உங்கள் தொலைபேசி எண்ணை உள்ளிடவும்:"

        while len(parts) > 7 and not (len(parts[7].strip()) == 10 and parts[7].strip().isdigit()):
            parts.pop(7)
            if len(parts) == 7:
                return "CON Invalid phone number. Enter exact 10-digit phone number:" if lang == "en" else "CON தவறான எண். 10 இலக்க தொலைபேசி எண்ணை உள்ளிடவும்:"

        if len(parts) >= 8:
            qty = float(parts[4])
            exp_price = float(parts[5])
            address = parts[6]
            farmer_phone = parts[7]
            SESSIONS[req.sessionId]["status"] = "COMPLETED"

            if not any(f["phone"] == farmer_phone for f in FARMERS_DB):
                FARMERS_DB.insert(0, {
                    "id": f"FRM-{100 + len(FARMERS_DB) + 1}",
                    "name": f"Farmer ({farmer_phone[-4:]})",
                    "phone": farmer_phone,
                    "village": address,
                    "district": address,
                    "land": "USSD Verified",
                    "crops": prod_key,
                    "qty": f"{int(qty)} kg",
                    "expected_price": f"₹{int(exp_price)}/kg",
                    "reg_date": datetime.now().strftime("%Y-%m-%d"),
                    "status": "Pending",
                })

            new_listing = {
                "id": f"LST-{300 + len(LISTINGS_DB) + 1}",
                "farmer": f"Farmer ({farmer_phone[-4:]})",
                "phone": farmer_phone,
                "category": cat_label,
                "product": prod_key,
                "qty": f"{int(qty)} kg",
                "price": f"₹{int(exp_price)}/kg",
                "harvest_date": datetime.now().strftime("%Y-%m-%d"),
                "expiry": "2026-12-25",
                "status": "Available",
            }
            LISTINGS_DB.insert(0, new_listing)

            try:
                mandi_ref, matched_buyers, ai_reasoning = await run_mcp_rag_pipeline(
                    req.sessionId, prod_key, qty, exp_price, address, farmer_phone
                )
            except Exception:
                mandi_ref = MARKET_PRICES.get(prod_key, {}).get("en", f"{prod_key}: Rs.35-45/kg")
                matched_buyers = sorted(
                    [b for b in BUYERS_DB if prod_key.lower() in b["products"].lower()],
                    key=lambda x: x["price_kg"],
                    reverse=True,
                )
                ai_reasoning = f"Fallback matched {len(matched_buyers)} buyers against {mandi_ref}."

            await ws_manager.broadcast("AI_AGENT_TRACE", {
                "model": "Local Ollama (llama3.2)",
                "mcp_tools_called": ["query_mandi_rag", "match_buyers", "log_match_decision"],
                "rag_benchmark": mandi_ref,
                "reasoning": ai_reasoning,
            })

            if not matched_buyers or matched_buyers[0]["price_kg"] < exp_price:
                STATS["pending_orders"] += 1
                save_to_db()
                await ws_manager.broadcast("FAILURE_HUMAN_HANDOVER", {
                    "sessionId": req.sessionId,
                    "product": prod_key,
                    "qty_kg": qty,
                    "expected_price": exp_price,
                    "address": address,
                })
                await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())
                return (
                    "END Your listing has registered. No exact price match—FPO officer will call you shortly."
                    if lang == "en"
                    else "END உங்கள் பதிவு சேர்க்கப்பட்டது. FPO அதிகாரி விரைவில் உங்களை அழைப்பார்."
                )

            STATS["successful_matches"] += 1
            STATS["total_transactions"] += 1
            STATS["revenue_inr"] += 250
            save_to_db()

            buyer_lines = [
                f"{idx+1}. {b['company']} ({b['location']}) - Rs.{b['price_kg']}/kg (Total: Rs.{int(b['price_kg']*qty)})"
                for idx, b in enumerate(matched_buyers)
            ]
            sms_body = (
                f"VANIGAM SMS to {farmer_phone}:\n"
                f"Profitable Buyers for {int(qty)}kg {prod_key} (Highest First):\n" + "\n".join(buyer_lines)
            )
            save_sms_to_db(farmer_phone, sms_body)
            await ws_manager.broadcast("SMS_SENT_TO_FARMER", {"to": farmer_phone, "sms_text": sms_body})
            await ws_manager.broadcast("DASHBOARD_SYNC", build_dashboard_snapshot())

            return (
                "END Your listing has registered. You will receive an SMS when buyer is found."
                if lang == "en"
                else "END உங்கள் பதிவு வெற்றிகரமாக சேர்க்கப்பட்டது. பையர் கிடைத்தவுடன் உங்களுக்கு SMS வரும்."
            )

    return "END Invalid option."