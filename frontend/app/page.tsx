"use client";

import React, { useEffect, useState } from "react";

const API_BASE = "http://localhost:8000";
const WS_URL = "ws://localhost:8000/ws/monitor";

const KEYPAD_4X4 = [
  ["1", "2", "3", "CALL"],
  ["4", "5", "6", "DEL"],
  ["7", "8", "9", "CLR"],
  ["*", "0", "#", "END"],
];

type TabType = "overview" | "live" | "farmers" | "buyers" | "inventory";

export default function VanigamDashboardPage() {
  const [activeTab, setActiveTab] = useState<TabType>("overview");
  const [wsConnected, setWsConnected] = useState(false);

  
  const [phone, setPhone] = useState("+919876543210");
  const [sessionId, setSessionId] = useState("sess_initial");
  const [ussdText, setUssdText] = useState("");
  const [screen, setScreen] = useState(" WELCOME TO VANIGAM \n\nDial *432# and press CALL\n");
  const [sessionActive, setSessionActive] = useState(false);
  const [dialBuffer, setDialBuffer] = useState("");

  
  const [kpis, setKpis] = useState({
    total_farmers: 3,
    total_buyers: 3,
    active_listings: 3,
    pending_orders: 14,
    successful_matches: 128,
    total_transactions: 116,
    active_ussd_sessions: 0,
    revenue_inr: 48500,
  });
  const [farmers, setFarmers] = useState<any[]>([]);
  const [buyers, setBuyers] = useState<any[]>([]);
  const [listings, setListings] = useState<any[]>([]);
  const [events, setEvents] = useState<any[]>([]);
  const [smsInbox, setSmsInbox] = useState<{ time: string; body: string }[]>([]);
  const [selectedFarmer, setSelectedFarmer] = useState<any>(null);
  const [selectedBuyer, setSelectedBuyer] = useState<any>(null);
  const [manualBuyer, setManualBuyer] = useState("Kaveri Fresh Mart (Manual FPO)");
  const [activeKpiModal, setActiveKpiModal] = useState<string | null>(null);
  const [hoveredRegBar, setHoveredRegBar] = useState<number | null>(null);
  const [hoveredTxBar, setHoveredTxBar] = useState<number | null>(null);

  
  const [newFarmer, setNewFarmer] = useState("");
  const [newCategory, setNewCategory] = useState("Vegetables");
  const [newProduct, setNewProduct] = useState("");
  const [newQty, setNewQty] = useState("");
  const [newPrice, setNewPrice] = useState("");

  useEffect(() => {
    fetch(`${API_BASE}/api/dashboard`)
      .then((r) => r.json())
      .then((d) => {
        if (d.kpis) setKpis(d.kpis);
        if (d.farmers) setFarmers(d.farmers);
        if (d.buyers) setBuyers(d.buyers);
        if (d.listings) setListings(d.listings);
      })
      .catch(() => {});

    const ws = new WebSocket(WS_URL);
    ws.onopen = () => setWsConnected(true);
    ws.onclose = () => setWsConnected(false);
    ws.onmessage = (msg) => {
      try {
        const parsed = JSON.parse(msg.data);
        if (parsed.event === "DASHBOARD_SYNC") {
          setKpis(parsed.data.kpis);
          setFarmers(parsed.data.farmers);
          setBuyers(parsed.data.buyers);
          setListings(parsed.data.listings);
          return;
        }
        setEvents((prev) => [parsed, ...prev]);
        if (parsed.event === "SMS_SENT_TO_FARMER" && parsed.data?.sms_text) {
          setSmsInbox((prev) => [
            { time: new Date(parsed.timestamp).toLocaleTimeString(), body: parsed.data.sms_text },
            ...prev,
          ]);
        }
      } catch (e) {
        console.error(e);
      }
    };
    return () => ws.close();
  }, []);

  async function callUssd(serviceCode: string, nextText: string, sid = sessionId) {
    try {
      const res = await fetch(`${API_BASE}/ussd`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ sessionId: sid, phoneNumber: phone, serviceCode, text: nextText }),
      });
      const reply = await res.text();
      if (reply.startsWith("CON ")) {
        setScreen(reply.slice(4));
        setSessionActive(true);
      } else if (reply.startsWith("END ")) {
        setScreen(reply.slice(4));
        setSessionActive(false);
      } else {
        setScreen(reply);
      }
    } catch {
      setScreen("Network Error:\nCannot reach FastAPI on localhost:8000");
      setSessionActive(false);
    }
  }

  function startUssdSession(code: string) {
    const newSid = `sess_${Date.now()}`;
    setSessionId(newSid);
    setUssdText("");
    setDialBuffer("");
    callUssd(code, "", newSid);
  }

  function submitDialBuffer() {
    const input = dialBuffer.trim();
    if (!input) return;
    if (!sessionActive) {
      if (input.startsWith("*") && input.endsWith("#")) startUssdSession(input);
      else setScreen("Invalid USSD code.\nPlease dial *432# or *432*0#");
      return;
    }
    const nextText = ussdText ? `${ussdText}*${input}` : input;
    setUssdText(nextText);
    setDialBuffer("");
    callUssd("*432#", nextText);
  }

  function handleKeypadPress(key: string) {
    if (key === "DEL") return setDialBuffer((p) => p.slice(0, -1));
    if (key === "CLR") return setDialBuffer("");
    if (key === "END") {
      setSessionActive(false);
      setDialBuffer("");
      setUssdText("");
      return setScreen("Session Cancelled.\n\nDial *432# to start again.");
    }
    if (key === "CALL") return submitDialBuffer();
    setDialBuffer((p) => p + key);
  }

  async function handleSimulateDrop() {
    await fetch(`${API_BASE}/api/simulate-drop/${encodeURIComponent(phone)}`, { method: "POST" });
    setScreen("Signal Lost (2G Drop).\n\nDial *432# to Resume.");
    setSessionActive(false);
    setDialBuffer("");
  }

  async function handleFarmerStatus(id: string, status: string) {
    await fetch(`${API_BASE}/api/farmers/${id}/status?status=${status}`, { method: "POST" });
  }

  async function handleAddListing(e: React.FormEvent) {
    e.preventDefault();
    if (!newFarmer || !newProduct) return;
    await fetch(`${API_BASE}/api/listings`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        farmer: newFarmer,
        category: newCategory,
        product: newProduct,
        qty: newQty || "100 kg",
        price: newPrice || "₹30/kg",
      }),
    });
    setNewFarmer("");
    setNewProduct("");
    setNewQty("");
    setNewPrice("");
  }

  async function handleDeleteListing(id: string) {
    await fetch(`${API_BASE}/api/listings/${id}`, { method: "DELETE" });
  }

  async function handleOperatorApprove(sid: string) {
    await fetch(
      `${API_BASE}/api/operator/approve/${encodeURIComponent(sid)}?buyer_name=${encodeURIComponent(manualBuyer)}`,
      { method: "POST" }
    );
  }

  function keyStyle(key: string) {
    if (key === "CALL") return "bg-emerald-600 hover:bg-emerald-500 text-white font-bold";
    if (key === "END") return "bg-rose-600 hover:bg-rose-500 text-white font-bold";
    if (key === "DEL" || key === "CLR") return "bg-amber-600 hover:bg-amber-500 text-white font-semibold text-xs";
    return "bg-slate-700 hover:bg-slate-600 text-white font-bold text-base";
  }

  return (
    <main className="min-h-screen bg-slate-100 p-4 text-slate-900">
      <div className="mx-auto max-w-7xl space-y-4">
        {/* Top Bar */}
        <header className="flex flex-wrap items-center justify-between gap-3 rounded-xl bg-white px-5 py-3 shadow-sm border border-slate-200">
          <div>
            <h1 className="text-lg font-bold text-slate-900">VANIGAM — AgriMarketplace & USSD Operations</h1>
            <p className="text-xs text-slate-500">Team NEXRISE · Local Ollama + FastMCP + pgvector RAG</p>
          </div>
          <div className="flex items-center gap-2">
            {(["overview", "live", "farmers", "buyers", "inventory"] as TabType[]).map((t) => (
              <button
                key={t}
                onClick={() => setActiveTab(t)}
                className={`rounded-lg px-3 py-1.5 text-xs font-semibold capitalize ${
                  activeTab === t ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                }`}
              >
                {t === "live" ? "Live USSD & AI" : t}
              </button>
            ))}
            <span
              className={`ml-2 inline-flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-semibold ${
                wsConnected ? "bg-emerald-100 text-emerald-800" : "bg-red-100 text-red-800"
              }`}
            >
              <span className={`h-2 w-2 rounded-full ${wsConnected ? "bg-emerald-600" : "bg-red-600"}`} />
              {wsConnected ? "WS LIVE" : "OFFLINE"}
            </span>
          </div>
        </header>

        <div className="grid grid-cols-1 gap-5 lg:grid-cols-12">
          
          <aside className="lg:col-span-4 space-y-4">
            <div className="rounded-[2rem] bg-slate-900 p-4 text-white shadow-xl border-4 border-slate-700">
              <div className="mb-2 flex items-center justify-between text-[11px] text-slate-400">
                <span>2G GSM</span>
                <span>NO INTERNET</span>
              </div>
              <div className="mb-2 flex items-center justify-between rounded bg-slate-800 px-2 py-1 text-xs">
                <span className="text-slate-400">SIM:</span>
                <input
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  className="w-full bg-transparent text-right font-mono text-emerald-300 focus:outline-none"
                />
              </div>
              <div className="mb-2 flex h-40 flex-col justify-between rounded-xl bg-emerald-950 p-3 font-mono text-xs text-emerald-100 border border-emerald-800 overflow-y-auto">
                <div className="whitespace-pre-wrap leading-relaxed">{screen}</div>
                <div className="mt-2 border-t border-emerald-800 pt-1 flex justify-between text-emerald-300">
                  <span>{sessionActive ? "Reply:" : "Dial:"}</span>
                  <span className="font-bold">{dialBuffer || "_"}</span>
                </div>
              </div>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  submitDialBuffer();
                }}
                className="mb-2 flex gap-1.5"
              >
                <input
                  value={dialBuffer}
                  onChange={(e) => setDialBuffer(e.target.value)}
                  placeholder="Type text (e.g. Trichy)"
                  className="flex-1 rounded-lg bg-slate-800 px-2.5 py-1.5 text-xs text-white border border-slate-700"
                />
                <button type="submit" className="rounded-lg bg-emerald-600 px-3 text-xs font-semibold">
                  Send
                </button>
              </form>
              <div className="grid grid-cols-4 gap-1.5">
                {KEYPAD_4X4.flat().map((key) => (
                  <button
                    key={key}
                    type="button"
                    onClick={() => handleKeypadPress(key)}
                    className={`h-10 rounded-lg shadow active:scale-95 ${keyStyle(key)}`}
                  >
                    {key}
                  </button>
                ))}
              </div>
              <div className="mt-3 grid grid-cols-2 gap-2 border-t border-slate-800 pt-2.5">
                <button onClick={() => startUssdSession("*432#")} className="rounded bg-blue-600 py-1.5 text-xs font-semibold">
                  Quick Dial *432#
                </button>
                <button onClick={() => startUssdSession("*432*0#")} className="rounded bg-slate-700 py-1.5 text-xs font-semibold">
                  Withdraw *432*0#
                </button>
                <button
                  onClick={handleSimulateDrop}
                  disabled={!sessionActive}
                  className="col-span-2 rounded bg-red-600 py-1.5 text-xs font-semibold disabled:opacity-40"
                >
                  Simulate 2G Drop (Failure Path)
                </button>
              </div>
            </div>

            {/* Farmer SMS Inbox */}
            <div className="rounded-xl bg-emerald-50 p-3 border border-emerald-200">
              <div className="mb-2 flex justify-between text-xs font-bold text-emerald-900">
                <span>Farmer SMS Inbox</span>
                <span>{smsInbox.length} SMS</span>
              </div>
              {smsInbox.length === 0 ? (
                <p className="text-xs text-emerald-700/70">Register a crop via USSD to receive buyer SMS alerts.</p>
              ) : (
                <div className="max-h-40 space-y-2 overflow-y-auto">
                  {smsInbox.map((s, i) => (
                    <div key={i} className="rounded bg-white p-2 text-xs border border-emerald-200">
                      <div className="text-[10px] text-emerald-600 font-semibold">{s.time}</div>
                      <pre className="whitespace-pre-wrap font-sans text-slate-800">{s.body}</pre>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </aside>

          
          <section className="lg:col-span-8 space-y-4">
            
            {activeTab === "overview" && (
              <div className="space-y-4">
                <div className="grid grid-cols-2 gap-3 sm:grid-cols-4">
                  {[
                    ["Total Farmers", kpis.total_farmers, "Registered farmers"],
                    ["Total Buyers", kpis.total_buyers, "Verified buyers"],
                    ["Active Listings", kpis.active_listings, "Products available"],
                    ["Pending Orders", kpis.pending_orders, "Awaiting confirmation"],
                    ["Successful Matches", kpis.successful_matches, "Farmer-buyer links"],
                    ["Total Transactions", kpis.total_transactions, "Completed deals"],
                    ["Active USSD Sessions", kpis.active_ussd_sessions, "Live USSD users"],
                    ["Revenue", `₹${kpis.revenue_inr.toLocaleString()}`, "Platform earnings"],
                  ].map(([title, val, sub]) => (
                    <button
                      type="button"
                      key={String(title)}
                      onClick={() => setActiveKpiModal(String(title))}
                      className="text-left rounded-xl bg-white p-3.5 shadow-sm border border-slate-200 hover:border-emerald-500 hover:shadow transition cursor-pointer"
                    >
                      <div className="text-xs font-medium text-slate-500">{title}</div>
                      <div className="mt-1 text-2xl font-bold text-slate-900">{val}</div>
                      <div className="mt-0.5 text-[11px] text-emerald-600">{sub} · Click to view</div>
                    </button>
                  ))}
                </div>

                
                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  
                  <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm">
                    <h3 className="mb-3 text-xs font-bold text-slate-700">Farmer Registration Growth</h3>
                    <div className="flex items-end gap-3 h-28 pt-4">
                      {[35, 52, 68, 84, 96, 120].map((v, i) => {
                        const month = ["Jul", "Aug", "Sep", "Oct", "Nov", "Dec"][i];
                        return (
                          <div
                            key={i}
                            onMouseEnter={() => setHoveredRegBar(i)}
                            onMouseLeave={() => setHoveredRegBar(null)}
                            className="relative flex-1 h-full flex flex-col justify-end items-center gap-1 cursor-pointer"
                          >
                            {hoveredRegBar === i && (
                              <div className="absolute -top-6 z-10 whitespace-nowrap rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-semibold text-white shadow">
                                {month}: {v} farmers
                              </div>
                            )}
                            <div
                              className="w-full rounded-t bg-emerald-500 hover:bg-emerald-600 transition-colors"
                              style={{ height: `${(v / 120) * 100}%` }}
                            />
                            <span className="text-[10px] text-slate-500">{month}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  
                  <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm">
                    <h3 className="mb-3 text-xs font-bold text-slate-700">Daily Transactions (This Week)</h3>
                    <div className="flex items-end gap-3 h-28 pt-4">
                      {[12, 18, 15, 24, 29, 22, 34].map((v, i) => {
                        const shortDay = ["M", "T", "W", "T", "F", "S", "S"][i];
                        const fullDay = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"][i];
                        return (
                          <div
                            key={i}
                            onMouseEnter={() => setHoveredTxBar(i)}
                            onMouseLeave={() => setHoveredTxBar(null)}
                            className="relative flex-1 h-full flex flex-col justify-end items-center gap-1 cursor-pointer"
                          >
                            {hoveredTxBar === i && (
                              <div className="absolute -top-6 z-10 whitespace-nowrap rounded bg-slate-900 px-1.5 py-0.5 text-[10px] font-semibold text-white shadow">
                                {fullDay}: {v} deals
                              </div>
                            )}
                            <div
                              className="w-full rounded-t bg-blue-500 hover:bg-blue-600 transition-colors"
                              style={{ height: `${(v / 35) * 100}%` }}
                            />
                            <span className="text-[10px] text-slate-500">{shortDay}</span>
                          </div>
                        );
                      })}
                    </div>
                  </div>

                  
                  <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm space-y-2">
                    <h3 className="text-xs font-bold text-slate-700">Most Demanded Products</h3>
                    {[
                      ["Onion", 88, "bg-indigo-500"],
                      ["Tomato", 74, "bg-rose-500"],
                      ["Paddy", 65, "bg-amber-500"],
                    ].map(([name, pct, color]) => (
                      <div key={String(name)} title={`${name}: ${pct}% buyer demand`} className="group relative text-xs cursor-pointer">
                        <div className="flex justify-between mb-0.5"><span>{name}</span><span>{pct}%</span></div>
                        <div className="h-2 rounded-full bg-slate-100">
                          <div className={`h-2 rounded-full ${color}`} style={{ width: `${pct}%` }} />
                        </div>
                        <div className="pointer-events-none absolute -top-5 right-0 hidden rounded bg-slate-900 px-1.5 py-0.5 text-[10px] text-white group-hover:block">
                          {name}: {pct}% demand
                        </div>
                      </div>
                    ))}
                  </div>

                  
                  <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm space-y-2">
                    <h3 className="text-xs font-bold text-slate-700">Top-Selling & Regional Activity</h3>
                    {[
                      ["Thanjavur (Paddy)", "42 tonnes", "85%"],
                      ["Trichy (Onion)", "31 tonnes", "72%"],
                      ["Madurai (Tomato/Banana)", "24 tonnes", "58%"],
                    ].map(([reg, vol, w]) => (
                      <div key={String(reg)} title={`${reg}: ${vol}`} className="group relative text-xs cursor-pointer">
                        <div className="flex justify-between mb-0.5"><span>{reg}</span><span className="font-semibold">{vol}</span></div>
                        <div className="h-2 rounded-full bg-slate-100">
                          <div className="h-2 rounded-full bg-teal-500" style={{ width: String(w) }} />
                        </div>
                        <div className="pointer-events-none absolute -top-5 right-0 hidden rounded bg-slate-900 px-1.5 py-0.5 text-[10px] text-white group-hover:block">
                          {reg}: {vol} ({w})
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}

            
            {activeTab === "live" && (
              <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm space-y-3">
                <div className="flex justify-between items-center">
                  <h2 className="text-sm font-bold">Real-Time USSD, FastMCP & Local Ollama Feed</h2>
                  <button onClick={() => setEvents([])} className="text-xs text-slate-500">Clear</button>
                </div>
                {events.length === 0 ? (
                  <p className="py-10 text-center text-xs text-slate-400">Dial *432# on the 2G phone to see live events.</p>
                ) : (
                  <div className="max-h-[540px] space-y-2 overflow-y-auto">
                    {events.map((ev, i) => (
                      <div key={i} className="rounded-lg border p-3 text-xs">
                        <div className="flex justify-between font-bold mb-1">
                          <span className="text-indigo-700">{ev.event}</span>
                          <span className="text-slate-400">{new Date(ev.timestamp).toLocaleTimeString()}</span>
                        </div>
                        <pre className="bg-slate-50 p-2 rounded overflow-x-auto">{JSON.stringify(ev.data, null, 2)}</pre>
                        {ev.event === "FAILURE_HUMAN_HANDOVER" && ev.data?.sessionId && (
                          <div className="mt-2 flex gap-2">
                            <input
                              value={manualBuyer}
                              onChange={(e) => setManualBuyer(e.target.value)}
                              className="flex-1 rounded border px-2 py-1 text-xs"
                            />
                            <button
                              onClick={() => handleOperatorApprove(ev.data.sessionId)}
                              className="rounded bg-amber-600 px-3 py-1 text-xs font-semibold text-white"
                            >
                              Approve & Assign Buyer
                            </button>
                          </div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}

            
            {activeTab === "farmers" && (
              <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm space-y-3">
                <h2 className="text-sm font-bold">Farmer Management ({farmers.length})</h2>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-slate-600 border-b">
                      <tr>
                        <th className="p-2">ID / Name</th>
                        <th className="p-2">Mobile</th>
                        <th className="p-2">Village & District</th>
                        <th className="p-2">Crops / Qty</th>
                        <th className="p-2">Status</th>
                        <th className="p-2">Actions</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {farmers.map((f) => (
                        <tr key={f.id}>
                          <td className="p-2 font-semibold">{f.id}<br /><span className="font-normal">{f.name}</span></td>
                          <td className="p-2">{f.phone}</td>
                          <td className="p-2">{f.village}, {f.district}<br /><span className="text-slate-400">{f.land}</span></td>
                          <td className="p-2">{f.crops} ({f.qty})<br /><span className="text-emerald-700">{f.expected_price}</span></td>
                          <td className="p-2">
                            <span className={`rounded px-2 py-0.5 font-semibold ${
                              f.status === "Verified" ? "bg-emerald-100 text-emerald-800"
                              : f.status === "Blocked" ? "bg-red-100 text-red-800" : "bg-amber-100 text-amber-800"
                            }`}>{f.status}</span>
                          </td>
                          <td className="p-2 space-x-1">
                            <button onClick={() => setSelectedFarmer(f)} className="text-blue-600 underline">View</button>
                            <button onClick={() => handleFarmerStatus(f.id, "Verified")} className="text-emerald-600 underline">Verify</button>
                            <button onClick={() => handleFarmerStatus(f.id, "Blocked")} className="text-red-600 underline">Block</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {selectedFarmer && (
                  <div className="rounded-lg bg-slate-50 p-3 border text-xs flex justify-between">
                    <div>
                      <strong>{selectedFarmer.name} ({selectedFarmer.id})</strong> — Registered: {selectedFarmer.reg_date} · Land: {selectedFarmer.land}
                    </div>
                    <button onClick={() => setSelectedFarmer(null)} className="text-slate-500">Close</button>
                  </div>
                )}
              </div>
            )}

            
            {activeTab === "buyers" && (
              <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm space-y-3">
                <h2 className="text-sm font-bold">Buyer Management ({buyers.length})</h2>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-slate-600 border-b">
                      <tr>
                        <th className="p-2">ID / Company</th>
                        <th className="p-2">Contact & Location</th>
                        <th className="p-2">Required Products</th>
                        <th className="p-2">Offer Price</th>
                        <th className="p-2">Status</th>
                        <th className="p-2">History</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {buyers.map((b) => (
                        <tr key={b.id}>
                          <td className="p-2 font-semibold">{b.id}<br /><span className="font-normal">{b.company}</span></td>
                          <td className="p-2">{b.phone}<br /><span className="text-slate-500">{b.location}</span></td>
                          <td className="p-2">{b.products} ({b.req_qty})</td>
                          <td className="p-2 font-semibold text-emerald-700">₹{b.price_kg}/kg</td>
                          <td className="p-2"><span className="rounded bg-emerald-100 px-2 py-0.5 text-emerald-800 font-semibold">{b.status}</span></td>
                          <td className="p-2">
                            <button onClick={() => setSelectedBuyer(b)} className="text-blue-600 underline">Purchase History</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
                {selectedBuyer && (
                  <div className="rounded-lg bg-slate-50 p-3 border text-xs">
                    <div className="flex justify-between font-bold mb-1">
                      <span>Purchase History — {selectedBuyer.company}</span>
                      <button onClick={() => setSelectedBuyer(null)} className="text-slate-500">Close</button>
                    </div>
                    <ul className="list-disc pl-4 space-y-0.5">
                      {(selectedBuyer.history || []).map((h: string, idx: number) => <li key={idx}>{h}</li>)}
                    </ul>
                  </div>
                )}
              </div>
            )}

            
            {activeTab === "inventory" && (
              <div className="rounded-xl bg-white p-4 border border-slate-200 shadow-sm space-y-4">
                <h2 className="text-sm font-bold">Product & Inventory Management (Live USSD Sync)</h2>

                <form onSubmit={handleAddListing} className="grid grid-cols-2 sm:grid-cols-6 gap-2 text-xs bg-slate-50 p-3 rounded-lg border">
                  <input value={newFarmer} onChange={(e) => setNewFarmer(e.target.value)} placeholder="Farmer Name" className="rounded border p-1.5 bg-white" />
                  <select value={newCategory} onChange={(e) => setNewCategory(e.target.value)} className="rounded border p-1.5 bg-white">
                    <option>Vegetables</option><option>Fruits</option><option>Grains</option>
                  </select>
                  <input value={newProduct} onChange={(e) => setNewProduct(e.target.value)} placeholder="Product" className="rounded border p-1.5 bg-white" />
                  <input value={newQty} onChange={(e) => setNewQty(e.target.value)} placeholder="Qty (500 kg)" className="rounded border p-1.5 bg-white" />
                  <input value={newPrice} onChange={(e) => setNewPrice(e.target.value)} placeholder="Price (₹20/kg)" className="rounded border p-1.5 bg-white" />
                  <button type="submit" className="rounded bg-slate-900 text-white font-semibold py-1.5">+ Add Listing</button>
                </form>

                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead className="bg-slate-50 text-slate-600 border-b">
                      <tr>
                        <th className="p-2">Farmer</th>
                        <th className="p-2">Product (Category)</th>
                        <th className="p-2">Quantity</th>
                        <th className="p-2">Expected Price</th>
                        <th className="p-2">Harvest / Expiry</th>
                        <th className="p-2">Status</th>
                        <th className="p-2">Action</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y">
                      {listings.map((l) => (
                        <tr key={l.id}>
                          <td className="p-2 font-semibold">{l.farmer}</td>
                          <td className="p-2">{l.product} <span className="text-slate-400">({l.category})</span></td>
                          <td className="p-2">{l.qty}</td>
                          <td className="p-2 font-semibold text-emerald-700">{l.price}</td>
                          <td className="p-2 text-slate-500">{l.harvest_date} → {l.expiry}</td>
                          <td className="p-2"><span className="rounded bg-emerald-100 px-2 py-0.5 text-emerald-800 font-semibold">{l.status}</span></td>
                          <td className="p-2">
                            <button onClick={() => handleDeleteListing(l.id)} className="text-red-600 underline">Delete</button>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </section>
        </div>
      </div>

      
      {activeKpiModal && (
        <div
          onClick={() => setActiveKpiModal(null)}
          className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4"
        >
          <div
            onClick={(e) => e.stopPropagation()}
            className="w-full max-w-2xl rounded-2xl bg-white p-5 shadow-2xl border border-slate-200 max-h-[80vh] flex flex-col"
          >
            <div className="flex items-center justify-between border-b pb-3 mb-3">
              <h3 className="text-sm font-bold text-slate-900">{activeKpiModal} — Detailed List</h3>
              <button
                onClick={() => setActiveKpiModal(null)}
                className="rounded-lg bg-slate-100 px-2.5 py-1 text-xs font-semibold text-slate-700 hover:bg-slate-200"
              >
                Close
              </button>
            </div>

            <div className="overflow-y-auto text-xs space-y-2">
              {activeKpiModal === "Total Farmers" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Total Registered Farmers: <strong>{farmers.length}</strong></p>
                  {farmers.map((f) => (
                    <div key={f.id} className="rounded-lg border p-2.5 flex justify-between">
                      <div>
                        <div className="font-bold">{f.id} · {f.name} ({f.phone})</div>
                        <div className="text-slate-500">{f.village}, {f.district} · Crops: {f.crops} ({f.qty} @ {f.expected_price})</div>
                      </div>
                      <span className="self-start rounded bg-emerald-100 px-2 py-0.5 font-semibold text-emerald-800">{f.status}</span>
                    </div>
                  ))}
                </div>
              )}

              {activeKpiModal === "Total Buyers" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Total Verified Buyers: <strong>{buyers.length}</strong></p>
                  {buyers.map((b) => (
                    <div key={b.id} className="rounded-lg border p-2.5 flex justify-between">
                      <div>
                        <div className="font-bold">{b.id} · {b.company} ({b.location})</div>
                        <div className="text-slate-500">Needs: {b.products} ({b.req_qty}) · Phone: {b.phone}</div>
                      </div>
                      <span className="self-start font-bold text-emerald-700">₹{b.price_kg}/kg</span>
                    </div>
                  ))}
                </div>
              )}

              {activeKpiModal === "Active Listings" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Active Available Listings: <strong>{listings.filter((l) => l.status === "Available").length}</strong></p>
                  {listings.filter((l) => l.status === "Available").map((l) => (
                    <div key={l.id} className="rounded-lg border p-2.5 flex justify-between">
                      <div>
                        <div className="font-bold">{l.id} · {l.product} ({l.category})</div>
                        <div className="text-slate-500">Farmer: {l.farmer} · Qty: {l.qty} · Expiry: {l.expiry}</div>
                      </div>
                      <span className="self-start font-bold text-emerald-700">{l.price}</span>
                    </div>
                  ))}
                </div>
              )}

              {activeKpiModal === "Pending Orders" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Pending Orders / Awaiting Confirmation: <strong>{kpis.pending_orders}</strong></p>
                  {farmers.filter((f) => f.status === "Pending").map((f) => (
                    <div key={f.id} className="rounded-lg border p-2.5">
                      <div className="font-bold">{f.name} ({f.id}) — Pending Verification</div>
                      <div className="text-slate-500">{f.crops} · {f.qty} @ {f.expected_price} ({f.district})</div>
                    </div>
                  ))}
                  {events.filter((e) => e.event === "FAILURE_HUMAN_HANDOVER").map((e, idx) => (
                    <div key={idx} className="rounded-lg border border-amber-200 bg-amber-50 p-2.5">
                      <div className="font-bold text-amber-900">Human Review Required · {e.data?.product} ({e.data?.qty_kg} kg)</div>
                      <div className="text-amber-700">Expected: ₹{e.data?.expected_price}/kg · Location: {e.data?.address}</div>
                    </div>
                  ))}
                </div>
              )}

              {activeKpiModal === "Successful Matches" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Total Successful Matches: <strong>{kpis.successful_matches}</strong></p>
                  {smsInbox.map((s, idx) => (
                    <div key={idx} className="rounded-lg border border-emerald-200 bg-emerald-50 p-2.5">
                      <div className="text-[10px] font-semibold text-emerald-700">{s.time}</div>
                      <pre className="whitespace-pre-wrap font-sans text-slate-800">{s.body}</pre>
                    </div>
                  ))}
                  {buyers.map((b) => (
                    <div key={b.id} className="rounded-lg border p-2.5">
                      <div className="font-bold">{b.company} ({b.location})</div>
                      <div className="text-slate-500">Matched Crops: {b.products} @ ₹{b.price_kg}/kg</div>
                    </div>
                  ))}
                </div>
              )}

              {activeKpiModal === "Total Transactions" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Completed Transactions: <strong>{kpis.total_transactions}</strong></p>
                  {buyers.flatMap((b) =>
                    (b.history || []).map((h: string, idx: number) => (
                      <div key={`${b.id}-${idx}`} className="rounded-lg border p-2.5 flex justify-between">
                        <span className="font-semibold">{b.company}</span>
                        <span className="text-slate-600">{h}</span>
                      </div>
                    ))
                  )}
                </div>
              )}

              {activeKpiModal === "Active USSD Sessions" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Active USSD Sessions Right Now: <strong>{kpis.active_ussd_sessions}</strong></p>
                  {sessionActive && (
                    <div className="rounded-lg border border-blue-200 bg-blue-50 p-2.5">
                      <div className="font-bold text-blue-900">Active Phone: {phone}</div>
                      <div className="text-blue-700">Session ID: {sessionId} · Input Path: {ussdText || "(Menu)"}</div>
                    </div>
                  )}
                  {events.filter((e) => e.event === "SESSION_STARTED" || e.event === "SESSION_UPDATE").slice(0, 10).map((e, idx) => (
                    <div key={idx} className="rounded-lg border p-2.5">
                      <div className="font-bold">{e.event} · {e.data?.phone}</div>
                      <div className="text-slate-500">Session: {e.data?.sessionId} · Time: {new Date(e.timestamp).toLocaleTimeString()}</div>
                    </div>
                  ))}
                </div>
              )}

              {activeKpiModal === "Revenue" && (
                <div className="space-y-2">
                  <p className="text-slate-500">Total Platform Revenue: <strong className="text-emerald-700">₹{kpis.revenue_inr.toLocaleString()}</strong> (₹250 per matched deal)</p>
                  {smsInbox.map((s, idx) => (
                    <div key={idx} className="rounded-lg border p-2.5 flex justify-between">
                      <span>USSD Buyer Match Fee ({s.time})</span>
                      <span className="font-bold text-emerald-700">+₹250</span>
                    </div>
                  ))}
                  {events.filter((e) => e.event === "HUMAN_APPROVED").map((e, idx) => (
                    <div key={idx} className="rounded-lg border p-2.5 flex justify-between">
                      <span>Operator Approved Match ({e.data?.sessionId})</span>
                      <span className="font-bold text-emerald-700">+₹250</span>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}
    </main>
  );
}