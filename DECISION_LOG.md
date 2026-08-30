# Skylark Drones BI Agent — Architectural Decision Log

**Author:** Senior Full-Stack AI Engineer  
**Project:** Monday.com Business Intelligence AI Agent  
**Context:** 6-Hour Technical Architecture & Prototype Assignment  

---

## 1. Key Assumptions

1. **Board Structure & Schema Variability**:
   - Monday.com users create boards with varying column titles (`Sector`, `Sector/service`, `Industry`, `Masked Deal value`, `Deal Value`). We assumed schemas cannot be hardcoded by fixed column IDs. Therefore, we implemented a dynamic **Column Alias Resolver** that normalizes column headers dynamically on query.
2. **Zero-Hallucination Mandate**:
   - Founders and executives rely on exact financials. We assumed LLMs must **never** perform floating-point arithmetic or aggregation over raw rows directly in prompt text. All sums, averages, counts, weighted probabilities, and overdue durations are computed deterministically in Python before presentation.
3. **Data Integrity & Missing Values**:
   - Real-world business data has null fields, missing sectors, and formula errors (`#VALUE!`). We assumed missing data must **never be fabricated or silently imputed**. If a deal lacks a sector, it is counted under `Unclassified` and an explicit caveat is appended to the answer.
4. **Time Horizon ("This Quarter")**:
   - Queries referencing "this quarter" default to the current calendar quarter (e.g. Q1 Jan 1 – Mar 31), dynamically calculated from system time. The agent explicitly states the assumed date window in its response.
5. **Delay Detection Rules**:
   - A work order is defined as delayed if `Execution Status != "Completed"` **AND** `Probable End Date < Today`. If the end date is null, it is flagged as an audit gap rather than guessing overdue status.

---

## 2. Technology Decisions

| Layer | Chosen Technology | Rationale |
| :--- | :--- | :--- |
| **Frontend** | **React + Vite + TypeScript + Tailwind CSS** | Ultra-fast build times (< 1s HMR), type safety across API schemas, responsive executive dark theme with clean visual hierarchy for tables, badges, and modal drawers. |
| **Backend** | **Python (FastAPI) + Pydantic v2** | High-performance asynchronous API framework with automatic OpenAPI documentation, strict request/response data contracts, and seamless integration with Python's data analysis libraries. |
| **Integration** | **Monday.com GraphQL API v2** | Direct read-only GraphQL client using cursor-based pagination (`items_page`). Enables dynamic extraction of item column values and board schemas without heavy third-party SDK bloat. |
| **Data Engine** | **Deterministic Python Analytics Engine** | Performs exact mathematical aggregations, sector slicing, probability-weighting (High: 80%, Medium: 50%, Low: 20%), and delay detection with 100% precision. |
| **AI Layer** | **Tool-Based Modular Agent Router** | Decouples query intent parsing from deterministic analytics execution. Supports OpenAI (`gpt-4o-mini`/`gpt-4o`) with automatic fallback to structured executive narrative generation if API keys are absent. |

---

## 3. Trade-offs & Engineering Choices

### A. Deterministic Analytics vs. LLM-Native Code Execution
- *Alternative Considered*: Providing an LLM with a Python code execution sandbox (e.g., LangChain PythonREPL).
- *Decision*: We chose **pre-compiled deterministic analytic tools** (`analyze_pipeline`, `analyze_revenue`, `analyze_delays`).
- *Trade-off*: Sandbox code generation can handle arbitrary ad-hoc questions but introduces execution latency, security vulnerabilities, and potential syntax/calculation hallucinations. Deterministic tools guarantee sub-100ms response times, 100% mathematical reproducibility, and zero security risks.

### B. Dynamic Column Mapping vs. Rigid Schema Definitions
- *Alternative Considered*: Requiring the Monday.com boards to have identical, rigid column names.
- *Decision*: We implemented a multi-stage **Alias & Fuzzy Column Resolver**.
- *Trade-off*: Requires maintaining alias dictionaries, but prevents the entire pipeline from failing when users import Excel spreadsheets with slightly different column headers.

### C. Lightweight Modular Agent vs. Heavy Autonomous Agent Frameworks (e.g. CrewAI / AutoGen)
- *Alternative Considered*: Spawning multiple multi-agent autonomous loops.
- *Decision*: We built a direct, tool-routed BI agent.
- *Trade-off*: Autonomous multi-agent loops create excessive token overhead, nondeterministic round-trips, and latency (> 10 seconds). For founder BI queries, executives demand instantaneous, concise answers with high clarity.

---

## 4. Leadership Updates Interpretation

We interpreted the **Leadership Updates** feature as a dynamic, real-time executive dashboard accessible either conversationally (*"Give me a leadership update"*) or via a dedicated 1-click briefing button in the UI.

The update synthesizes five critical dimensions:
1. **Sales Pipeline Health**: Total pipeline value, probability-weighted valuation, active opportunity count, won deals, and leading sector.
2. **Financial Recognition**: Total billed revenue (excl. GST), collections received, and outstanding accounts receivable.
3. **Operational Delivery & Risk Radar**: Total work orders, execution progress (% completed), and an itemized breakdown of delayed/overdue projects requiring immediate executive intervention.
4. **Strategic Insights**: 3–5 high-level qualitative takeaways generated directly from the mathematical ratios.
5. **Data Audit Notes**: Explicit warnings regarding unassigned sectors or missing due dates to ensure executive decisions reflect data confidence levels.

---

## 5. What I Would Do With More Time

1. **Semantic Text-to-SQL / Graph Query Planner**: Integrate embedding-based semantic search over deal notes and client communication logs for nuanced unstructured context.
2. **Interactive Visual Analytics**: Add charts (Recharts / Chart.js) for interactive funnel drop-off Sankey diagrams and sector revenue pie charts.
3. **Persistent Session Memory**: Store multi-turn conversation threads in Redis / PostgreSQL to enable progressive drill-down conversations (e.g., *"Filter the previous table to only deals over ₹1 Crore"*).
4. **Role-Based Access Control (RBAC) & OAuth**: Support Monday.com OAuth 2.0 multi-tenant authentication so different executive teams automatically see authorized boards.
5. **Proactive Webhook & Slack Alerts**: Subscribe to Monday.com webhooks to automatically push daily morning executive digest cards to Slack / MS Teams.
