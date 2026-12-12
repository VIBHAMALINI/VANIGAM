# VANIGAM (AgriMatch USSD) - Team NEXRISE
**Code Relay 5.0 | IIT Bhubaneshwar - Web2 Track : AI for Bharat( Sub-Track 02: Rural Livelihood)**
* NANDHE ENGINEERING COLLEGE - TEAM : VIBHAMALINI , V SURYA PRAKASH , JEEVAN*
## OVERVIEW 
** VANIGAM** is an offline- first agricultural marketplace connecting 2G feature- phone farmer and buyers via **'*432#' USSD and SMS**, backed by real-time FPO Web operations dashboard.
## KEY FEATURES
- ** Two way USSD ('*432#'): ** Farmer('1.Sell product ') and ('2. Buy product') enter crop, quantity ,price ,location and phone number with zero internet.
- ** Profitable- First SMS alert : ** Farmer receive ranked buyer offers (highest price first); buyer receive seller price comparisons ( lowest price first).
- ** Resilience & Failure Handling:**
   -**2G Drop Recovery:** Checkpoint interrupted sessions and prompts '1.Resume' on redial.
   -**Human-in-the-Loop:**Escalates unmatched prices('FAILURE_HUMAN_HANDOVER') to FPO officers on the Live Monitor.
   -**Input Guardrails & privacy:** Rejects invalid codes ('*2345#') , non-10-digit phone number and supports instant consent withdrawal('*432*0#').
## Teck stack
- ** Frontend and 2G Simulator: **Next.js+Tailwind CSS ('frontend/app/page.tsx')
- ** Backend and Websocket Monitor: ** Python FastAPI ('main.py')
- ** AI and tools: **FastMCP ('mcp_server.py') + local Ollama ('llama 3.2') + Mandi RAG
- ** Database: ** Local SQLite ('vanigam.db')in prototype; PostgreSQL + 'pgvector' for district rollout

## HOW TO RUN LOCALLY
# 1.Start Backend (Port 8000)
python -m pip install fastapi uvicorn pydantic websockets mcp
python -m uvicorn main:app --reload --port 8000

# 2.Start Frontend(Port 3000)
cd frontend
npm install
npm run dev
