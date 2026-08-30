# Skylark Drones — Monday.com Business Intelligence AI Agent

An executive-grade, conversational Business Intelligence (BI) agent built specifically for founders and executives to ask natural-language business questions about data stored in **monday.com** (Deals Funnel & Work Orders).

The application dynamically connects to monday.com using its GraphQL API, cleans and normalizes messy real-world data, runs deterministic analytics to guarantee zero mathematical hallucinations, and delivers structured, executive-ready insights with actionable caveats.

---

## 🏗️ Architecture Overview

```
                      ┌──────────────────────────────────────────────────┐
                      │    Executive React UI (Vite + TypeScript)        │
                      │   - Conversational Chat & Refinement Pills       │
                      │   - Live Monday.com Board Status & Health Drawer │
                      │   - 1-Click Executive Leadership Briefing Modal  │
                      │   - Client-side Credential & Setting Overrides   │
                      └─────────────────────────┬────────────────────────┘
                                                │ REST API (JSON)
                                                ▼
                      ┌──────────────────────────────────────────────────┐
                      │             FastAPI Backend Services             │
                      │  - POST /api/chat                                │
                      │  - GET  /api/leadership-update                   │
                      │  - GET  /api/data-status                         │
                      │  - GET  /health                                  │
                      └────────┬────────────────────────────────┬────────┘
                               │                                │
                               ▼                                ▼
            ┌────────────────────────────────────┐   ┌─────────────────────────────────────┐
            │       AI Agent & Tool Router       │   │    Deterministic Analytics Engine   │
            │  - Intent & Parameter Classifier   │◄─►│  - Pipeline & Probability Weigher   │
            │  - Clarification & Assumption Logic│   │  - Sector Breakdown & Concentration │
            │  - Modular LLM (OpenAI / Fallback) │   │  - Revenue, Billed & Collections    │
            └────────────────────────────────────┘   │  - Work Order Status & Delay Radar  │
                                                     │  - Cross-Board Client Linker        │
                                                     └──────────────────┬──────────────────┘
                                                                        │
                                                                        ▼
                                                     ┌─────────────────────────────────────┐
                                                     │     Data Resilience & Cleaning      │
                                                     │  - Dynamic Column Mapping Layer     │
                                                     │  - Robust Currency & Date Parsers   │
                                                     │  - Sector Canonical Normalizer      │
                                                     │  - Data Quality & Audit Reporter    │
                                                     └──────────────────┬──────────────────┘
                                                                        │
                                                                        ▼
                                                     ┌─────────────────────────────────────┐
                                                     │     Monday.com GraphQL API Client   │
                                                     │  - Cursor-based Dynamic Pagination  │
                                                     │  - Column Schema Reflection         │
                                                     │  - Offline Seed Dataset Fallback    │
                                                     └──────────────────┬──────────────────┘
                                                                        │ GraphQL HTTPS
                                                                        ▼
                                                     ┌─────────────────────────────────────┐
                                                     │       Monday.com Workspaces         │
                                                     │  [Deals Board]   [Work Orders Board]│
                                                     └─────────────────────────────────────┘
```

---

## 🚀 Key Features

1. **Live Monday.com Dynamic Integration**:
   - Queries board items and columns via Monday.com GraphQL API (`https://api.monday.com/v2`).
   - Supports cursor pagination for boards of any size.
   - Never hardcodes static records in the final pipeline.
   - Includes seamless mock fallback if no credentials are configured so the entire UI and agent can be evaluated out-of-the-box.

2. **Data Resilience & Messy Data Cleaning**:
   - **Dynamic Column Mapping**: Resolves variations like `"Sector/service"`, `"Masked Deal value"`, `"Amount in Rupees (Excl of GST)"` to canonical entities using fuzzy/alias matching.
   - **Currency Cleaning**: Robustly parses symbols (`₹`, `$`, `Rs.`), commas, spaces, `#VALUE!` formula errors, and negative adjustments.
   - **Unit Number Extraction**: Handles values with mixed units (`5360 HA`, `40MW`, `45days`, `304 RKM`, `98000 Acres`).
   - **Sector Normalization**: Normalizes varied terms (`Renewables`, `Solar`, `Wind`, `Mining`, `Powerline`, `Railways`, `Construction`, `DSP`, `Tender`).
   - **Data Quality Audit**: Identifies and reports records with missing sectors, missing deal values, unparseable dates, and formula errors directly in the chat and in the Data Health drawer.

3. **Zero-Hallucination Deterministic Analytics**:
   - All financial sums, sector distributions, probability-weighted calculations (High: 80%, Medium: 50%, Low: 20%), and delay counters are computed in Python.
   - LLMs are strictly provided computed mathematical facts.

4. **Executive Leadership Updates**:
   - Dedicated 1-click briefing combining Sales Pipeline, Operations Execution, Financial Recognition & Collections, Strategic Key Insights, Identified Business Risks, and Data Audit notes.

5. **Clarifying Questions & Smart Assumptions**:
   - For ambiguous queries like *"How is our pipeline?"*, offers refinement pills while providing a clear stated assumption (*"Showing overall active funnel..."*).

---

## 📦 Setup & Installation Instructions

### 1. Prerequisites
- Python 3.10+
- Node.js 18+ & npm

### 2. Configure Monday.com Boards
1. Log in to your [monday.com](https://monday.com) account.
2. Create two boards:
   - **Deals** (import `Deal funnel Data.xlsx` or CSV)
   - **Work Orders** (import `Work_Order_Tracker Data.xlsx` or CSV)
3. Obtain your **Personal API Token**:
   - In Monday.com, click your profile avatar at the bottom left.
   - Go to **Developers** -> **Developer** -> **My Access Tokens** (or **API**).
   - Copy the API Token.
4. Obtain your **Board IDs**:
   - Navigate to each board in your browser.
   - The URL has the format `https://your-workspace.monday.com/boards/<BOARD_ID>`. Copy the numeric Board IDs.

### 3. Clone and Configure Environment Variables

```bash
# Clone the repository
git clone https://github.com/your-repo/skylark-bi-agent.git
cd skylark-bi-agent

# Configure Backend .env
cp backend/.env.example backend/.env
```

Edit `backend/.env`:
```env
MONDAY_API_TOKEN=your_monday_api_token_here
DEALS_BOARD_ID=your_deals_board_id_here
WORK_ORDERS_BOARD_ID=your_work_orders_board_id_here

# Optional: OpenAI API Key (if omitted, high-quality deterministic narrative generator is used)
OPENAI_API_KEY=sk-...
OPENAI_MODEL=gpt-4o-mini

CORS_ORIGINS=*
PORT=8000
HOST=0.0.0.0
```

### 4. Start the Backend API

```bash
# Navigate to backend and install dependencies
cd backend
pip install -r requirements.txt

# Run FastAPI backend
uvicorn app.main:app --reload --port 8000
```
Backend API will be running at `http://localhost:8000`. Test health: `http://localhost:8000/health`.

### 5. Start the Frontend Application

```bash
# In a new terminal, navigate to frontend
cd frontend
npm install
npm run dev
```
Open `http://localhost:3000` in your browser.

---

## 💬 Example Questions for the Agent

| Category | Example Question |
| :--- | :--- |
| **Pipeline** | *How is our pipeline looking this quarter?* |
| **Pipeline** | *How is our Renewables sector pipeline looking this quarter?* |
| **Pipeline** | *Which sector has the largest pipeline?* |
| **Pipeline** | *What is our total pipeline value?* |
| **Pipeline** | *Which deals are most likely to close?* |
| **Revenue** | *How much revenue have we generated?* |
| **Revenue** | *Which sector generates the most revenue?* |
| **Revenue** | *What are the largest completed work orders?* |
| **Operations** | *Are there delayed work orders?* |
| **Operations** | *Which projects are at risk?* |
| **Operations** | *What is the status of our work orders?* |
| **Operations** | *Which customers have the most active work?* |
| **Cross-Board** | *Give me a leadership update.* |
| **Search** | *Find all deals for customer COMPANY089* |

---

## 🛡️ Assumptions & Data Interpretation Rules

1. **Deterministic Financial Math**: Probability weighting is modeled as High = 80%, Medium = 50%, Low = 20%. Won deals represent 100% closed contract value.
2. **Delay Detection Logic**: A work order is classified as delayed if its execution status is not marked as `Completed` and its `Probable End Date` or `Data Delivery Date` is prior to the reference analysis date. If dates are missing, the system notes: *"X work order(s) lack expected completion dates and could not be evaluated for delays."*
3. **Currency & GST**: Financials are reported distinctly as *Excl. of GST* (recognized revenue) and *Incl. of GST* (collections and receivables).
4. **Timeframes**: "This quarter" defaults to the current calendar quarter (e.g. Q1 Jan–Mar 2026).
5. **No Data Invention**: Missing sectors or missing values are never guessed. They are categorized as `"Unclassified"` and explicitly declared in the data quality audit notes.

---

## 🧪 Testing

Run backend unit and integration tests:

```bash
cd backend
pytest tests -v
```

Tests validate:
- Currency parsing (`₹`, `$`, `Rs.`, `#VALUE!`, negative values)
- Unit numbers extraction (`HA`, `MW`, `days`, `km`)
- Date format normalization
- Sector normalization
- Pipeline calculations & weighted values
- Delay detection logic
- Agent intent routing and clarification notes
