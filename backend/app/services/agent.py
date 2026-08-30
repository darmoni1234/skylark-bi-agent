import json
import logging
import re
from typing import Any, Dict, List, Optional, Tuple
from app.config import settings
from app.models.schemas import (
    ChatResponse, DataSourcesInfo, DealRecord, WorkOrderRecord,
    PipelineSummary, ExecutiveSummary, DataQualityReport
)
from app.services.monday_client import MondayClient, get_mock_deals_raw, get_mock_work_orders_raw
from app.services.data_cleaner import (
    map_deal_row, map_work_order_row, find_matching_column,
    audit_dataset_quality, normalize_sector
)
from app.services.analytics import (
    analyze_pipeline, analyze_sector_performance, analyze_revenue,
    analyze_work_order_status, analyze_delays, search_records,
    generate_leadership_summary
)
from app.utils.helpers import format_currency_inr

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the Senior Business Intelligence AI Advisor for Skylark Drones executives and founders.
Your job is to answer strategic, financial, and operational questions based strictly on the verified, deterministic data computed from the Monday.com boards (Deals Funnel & Work Orders).

STRICT RULES:
1. NEVER invent, estimate, or hallucinate numbers. Use ONLY the exact figures provided in the COMPUTED ANALYTICS CONTEXT.
2. If data quality issues (such as missing sectors or unparsed values) affect the calculation, explicitly mention the caveat in your answer.
3. Keep the tone executive-ready: concise, structured, insightful, and actionable.
4. Use Markdown with clean formatting: bullet points, bold key figures (₹ Lakhs / ₹ Crores), and small Markdown tables when comparing sectors or stages.
5. If the query is ambiguous, state the assumption you made (e.g., 'Assuming current calendar quarter Q1 2026...') and provide the answer.
"""

class BIAgent:
    def __init__(
        self,
        monday_token: Optional[str] = None,
        deals_board_id: Optional[str] = None,
        work_orders_board_id: Optional[str] = None,
        openai_key: Optional[str] = None
    ):
        self.monday_token = monday_token or settings.MONDAY_API_TOKEN
        self.deals_board_id = deals_board_id or settings.DEALS_BOARD_ID
        self.work_orders_board_id = work_orders_board_id or settings.WORK_ORDERS_BOARD_ID
        self.openai_key = openai_key or settings.OPENAI_API_KEY
        self.monday_client = MondayClient(api_token=self.monday_token)

    async def get_data(self) -> Tuple[List[DealRecord], List[WorkOrderRecord], str, List[str], List[str]]:
        """
        Dynamically fetch data from Monday.com boards if configured;
        otherwise use the representative assignment mock dataset.
        Returns: (deals, work_orders, source_type, deals_cols, wo_cols)
        """
        source_type = "mock"
        deals_raw: List[Dict[str, Any]] = []
        wo_raw: List[Dict[str, Any]] = []
        deals_cols_found: List[str] = []
        wo_cols_found: List[str] = []

        if self.monday_client.is_configured:
            if not self.deals_board_id:
                raise ValueError("DEALS_BOARD_ID is required when MONDAY_API_TOKEN is configured.")
            items, cols, err = await self.monday_client.fetch_board_items(self.deals_board_id)
            if err or not items:
                raise RuntimeError(f"Failed to fetch live Deals board (ID: {self.deals_board_id}): {err}")
            deals_raw = items
            deals_cols_found = [c["title"] for c in cols]

            if not self.work_orders_board_id:
                raise ValueError("WORK_ORDERS_BOARD_ID is required when MONDAY_API_TOKEN is configured.")
            items, cols, err = await self.monday_client.fetch_board_items(self.work_orders_board_id)
            if err or not items:
                raise RuntimeError(f"Failed to fetch live Work Orders board (ID: {self.work_orders_board_id}): {err}")
            wo_raw = items
            wo_cols_found = [c["title"] for c in cols]
            source_type = "monday.com"
        else:
            deals_raw = get_mock_deals_raw()
            wo_raw = get_mock_work_orders_raw()
            source_type = "mock"

        # Build column mappings dynamically
        sample_deal_cols = list(deals_raw[0].keys()) if deals_raw else []
        deal_col_map = {
            target: find_matching_column(sample_deal_cols, target) or target
            for target in ["deal_name", "owner_code", "client_code", "deal_status", "close_date",
                           "closure_probability", "deal_value", "tentative_close_date", "deal_stage",
                           "product_deal", "sector", "created_date"]
        }

        sample_wo_cols = list(wo_raw[0].keys()) if wo_raw else []
        wo_col_map = {
            target: find_matching_column(sample_wo_cols, target) or target
            for target in ["deal_name", "client_code", "serial_no", "nature_of_work", "last_executed_month",
                           "execution_status", "data_delivery_date", "po_date", "doc_type", "probable_start_date",
                           "probable_end_date", "owner_code", "sector", "type_of_work", "software_platform",
                           "last_invoice_date", "latest_invoice_no", "amount_excl_gst", "amount_incl_gst",
                           "billed_value_excl_gst", "billed_value_incl_gst", "collected_amount_incl_gst",
                           "amount_receivable", "is_ar_priority", "quantity_by_ops", "quantity_as_per_po",
                           "quantity_billed", "balance_quantity", "invoice_status", "billing_status", "wo_status_billed"]
        }

        deals = [
            d for d in (map_deal_row(r, deal_col_map) for r in deals_raw)
            if d.name.lower() not in ["deal name", "deal name masked"] and (d.deal_status or "").lower() != "deal status"
        ]
        work_orders = [
            w for w in (map_work_order_row(r, wo_col_map) for r in wo_raw)
            if w.deal_name.lower() not in ["deal name", "deal name masked"] and (w.serial_no or "").lower() != "serial #"
        ]

        return deals, work_orders, source_type, sample_deal_cols, sample_wo_cols

    def classify_intent(self, question: str) -> Dict[str, Any]:
        """Classify question intent and extract parameters (sector, timeframe, entity)."""
        q_raw = question.lower().strip()
        q_clean = re.sub(r"[?!.,]", "", q_raw).strip()
        
        # Check ambiguous question
        is_ambiguous = q_clean in ["how is our pipeline", "how is the pipeline", "pipeline status", "pipeline", "how is pipeline"]

        # Detect sector
        sector_filter = None
        for sec in ["energy", "mining", "renewables", "renewable", "solar", "wind", "powerline", "power", "railways", "railway", "construction", "tender", "dsp", "aviation", "manufacturing", "security"]:
            if sec in q_clean:
                sector_filter = normalize_sector(sec)
                break

        # Detect timeframe
        timeframe = None
        if "this quarter" in q_clean or "current quarter" in q_clean:
            timeframe = "this_quarter"
        elif "last quarter" in q_clean or "previous quarter" in q_clean:
            timeframe = "last_quarter"
        elif "q1" in q_clean:
            timeframe = "q1"
        elif "q2" in q_clean:
            timeframe = "q2"
        elif "q3" in q_clean:
            timeframe = "q3"
        elif "q4" in q_clean:
            timeframe = "q4"

        # Detect primary intent category
        if any(w in q_clean for w in ["leadership update", "executive update", "executive summary", "management summary", "overall update", "founder update"]):
            intent = "leadership_update"
        elif any(w in q_clean for w in ["delay", "delayed", "overdue", "late", "behind schedule", "at risk", "risk"]):
            intent = "delays"
        elif any(w in q_clean for w in ["revenue", "billed", "billing", "collected", "collection", "invoiced", "receivable"]):
            intent = "revenue"
        elif any(w in q_clean for w in ["work order", "execution", "operation", "status of our work", "active work", "projects"]):
            intent = "work_orders"
        elif any(w in q_clean for w in ["which sector", "highest pipeline", "largest pipeline", "sector breakdown"]):
            intent = "sector_performance"
        elif is_ambiguous:
            intent = "ambiguous_pipeline"
        elif any(w in q_clean for w in ["pipeline", "funnel", "deals", "opportunities", "close", "closing", "likely to close"]):
            intent = "pipeline"
        elif any(w in q_clean for w in ["who", "which client", "which company", "search", "customer", "serial"]):
            intent = "search"
        else:
            intent = "general_bi"

        return {
            "intent": intent,
            "sector_filter": sector_filter,
            "timeframe": timeframe,
            "is_ambiguous": is_ambiguous
        }

    async def execute_query(self, question: str) -> ChatResponse:
        """Main entrypoint: executes deterministic analytics tool then synthesizes LLM answer."""
        deals, work_orders, source_type, _, _ = await self.get_data()
        sources_info = DataSourcesInfo(
            deals_used=len(deals),
            work_orders_used=len(work_orders),
            source_type=source_type
        )
        
        parsed = self.classify_intent(question)
        intent = parsed["intent"]
        sector_filter = parsed["sector_filter"]
        timeframe = parsed["timeframe"]

        clarification_note = None
        if parsed["is_ambiguous"]:
            clarification_note = "Would you like the overall pipeline, a sector-specific view (e.g. Energy/Renewables or Mining), or the pipeline for a particular time period (e.g. this quarter)? Showing the overall active pipeline below."

        # Execute relevant deterministic analytics
        computed_data: Dict[str, Any] = {}
        data_quality_notes: List[str] = []
        insights: List[str] = []

        if intent in ["pipeline", "ambiguous_pipeline"]:
            res = analyze_pipeline(deals, sector_filter=sector_filter, timeframe=timeframe)
            computed_data = res.model_dump()
            data_quality_notes = res.data_quality_notes
            insights.append(f"Total pipeline value: {format_currency_inr(res.total_pipeline_value)}")
            insights.append(f"Probability-weighted value: {format_currency_inr(res.weighted_pipeline_value)}")
            if res.sector_breakdown:
                insights.append(f"Top sector: {res.sector_breakdown[0].sector} ({format_currency_inr(res.sector_breakdown[0].total_value)})")

        elif intent == "sector_performance":
            res = analyze_sector_performance(deals, work_orders)
            computed_data = res
            insights.append(f"Top sector by pipeline: {res['top_pipeline_sector']}")
            if res["sectors"]:
                top = res["sectors"][0]
                insights.append(f"{top['sector']} accounts for {top['pipeline_formatted']} pipeline and {top['billed_formatted']} billed revenue.")

        elif intent == "revenue":
            res = analyze_revenue(deals, work_orders)
            computed_data = res
            insights.append(f"Total Won Contract Value: {res['won_value_formatted']} across {res['won_deals_count']} deals")
            insights.append(f"Total Billed (excl GST): {res['total_billed_formatted']}")
            insights.append(f"Total Collected: {res['total_collected_formatted']}")
            insights.append(f"Outstanding Receivables: {res['receivable_formatted']}")

        elif intent == "delays":
            res = analyze_delays(work_orders)
            computed_data = res.model_dump()
            data_quality_notes = res.notes
            insights.append(f"Identified {res.delayed_count} delayed or at-risk work orders past their probable delivery date.")
            if res.missing_due_date_count > 0:
                data_quality_notes.append(f"{res.missing_due_date_count} work orders lack due dates and could not be evaluated for delays.")

        elif intent == "work_orders":
            res = analyze_work_order_status(work_orders)
            computed_data = res
            insights.append(f"{res['completed_count']} completed work orders out of {res['total_work_orders']} total ({round(res['completed_count']/max(1, res['total_work_orders'])*100, 1)}% completion)")
            insights.append(f"{res['ongoing_count']} currently ongoing projects")

        elif intent == "leadership_update":
            res = generate_leadership_summary(deals, work_orders)
            computed_data = res.model_dump()
            insights = res.key_insights
            data_quality_notes = res.data_quality_notes

        else: # Search / General
            search_res = search_records(question, deals, work_orders)
            pipe_res = analyze_pipeline(deals)
            rev_res = analyze_revenue(deals, work_orders)
            computed_data = {
                "search_results": search_res,
                "pipeline_summary": pipe_res.model_dump(),
                "revenue_summary": rev_res
            }
            insights.append(f"Found {search_res['deals_found']} deal(s) and {search_res['work_orders_found']} work order(s) matching your search.")

        # Synthesize executive response using OpenAI or Deterministic Narrative Builder
        answer = await self._generate_response(question, intent, computed_data, clarification_note, sector_filter, timeframe)

        return ChatResponse(
            answer=answer,
            insights=insights,
            data_quality_notes=data_quality_notes,
            sources=sources_info,
            clarification=clarification_note,
            structured_data=computed_data
        )

    async def _generate_response(
        self,
        question: str,
        intent: str,
        computed_data: Dict[str, Any],
        clarification: Optional[str],
        sector_filter: Optional[str],
        timeframe: Optional[str]
    ) -> str:
        """Call OpenAI LLM if configured; otherwise use structured deterministic narrative builder."""
        if self.openai_key and self.openai_key.strip():
            try:
                from openai import AsyncOpenAI
                client = AsyncOpenAI(api_key=self.openai_key)
                prompt_content = f"""USER QUESTION: {question}

INTENT: {intent}
SECTOR FILTER: {sector_filter or 'None'}
TIMEFRAME: {timeframe or 'None'}
CLARIFICATION GIVEN: {clarification or 'None'}

COMPUTED DETERMINISTIC ANALYTICS:
```json
{json.dumps(computed_data, indent=2, default=str)}
```

Generate a structured, founder-friendly Markdown response adhering strictly to the above numbers.
Include:
- Key Headline / Executive takeaway
- Core figures in bold (e.g. ₹X.XX Cr / L)
- Clean table or bullet breakdown
- Data caveats/quality notes if present."""

                completion = await client.chat.completions.create(
                    model=settings.OPENAI_MODEL,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt_content}
                    ],
                    temperature=0.2,
                )
                res_text = completion.choices[0].message.content
                if res_text:
                    return res_text
            except Exception as e:
                logger.warning(f"OpenAI API call failed: {e}. Generating response with deterministic engine.")

        # Deterministic Narrative Generation (Zero Hallucination Fallback)
        return self._build_deterministic_narrative(question, intent, computed_data, clarification, sector_filter, timeframe)

    def _build_deterministic_narrative(
        self,
        question: str,
        intent: str,
        data: Dict[str, Any],
        clarification: Optional[str],
        sector_filter: Optional[str],
        timeframe: Optional[str]
    ) -> str:
        """Builds a rich, highly formatted founder-friendly executive Markdown response."""
        lines = []

        if clarification:
            lines.append(f"> 💡 *Clarification:* {clarification}\n")

        if intent in ["pipeline", "ambiguous_pipeline"]:
            tot = format_currency_inr(data.get("total_pipeline_value", 0))
            wgt = format_currency_inr(data.get("weighted_pipeline_value", 0))
            active_cnt = data.get("active_deals_count", 0)
            won_cnt = data.get("won_deals_count", 0)
            tf_desc = data.get("timeframe_applied") or (f"Sector: {sector_filter}" if sector_filter else "Overall Active Funnel")

            lines.append(f"### 📊 Sales Pipeline Overview ({tf_desc})")
            lines.append(f"- **Total Pipeline Value:** **{tot}**")
            lines.append(f"- **Probability-Weighted Pipeline:** **{wgt}**")
            lines.append(f"- **Active Opportunities:** **{active_cnt} deals**")
            lines.append(f"- **Closed Won Deals:** **{won_cnt} deals** ({format_currency_inr(data.get('won_deals_value', 0))})\n")

            if active_cnt == 0 and timeframe:
                lines.append(f"> ℹ️ *Note:* No active opportunities have tentative close dates scheduled within **{tf_desc}**.")
                if sector_filter:
                    lines.append(f"> In the overall pipeline across all closing dates, the **{sector_filter}** sector has active opportunities under negotiation/proposals.\n")
                else:
                    lines.append(f"> Most open deals are scheduled in earlier quarters (e.g. Q1 2026).\n")

            sectors = data.get("sector_breakdown", [])
            if sectors:
                lines.append("#### Sector Breakdown")
                lines.append("| Sector | Total Pipeline | Deals | Weighted Value | High Probability |")
                lines.append("| :--- | :--- | :--- | :--- | :--- |")
                for s in sectors[:6]:
                    lines.append(f"| **{s['sector']}** | {format_currency_inr(s['total_value'])} | {s['deal_count']} | {format_currency_inr(s['weighted_value'])} | {format_currency_inr(s['high_prob_value'])} |")
                lines.append("")

            top_deals = data.get("top_deals", [])
            if top_deals:
                lines.append("#### 🌟 Top High-Value Opportunities")
                for d in top_deals[:4]:
                    lines.append(f"- **{d['name']}** ({d['sector']}): **{d['value_formatted']}** — Stage: `{d['stage']}` (Probability: *{d['probability']}*)")
                lines.append("")

        elif intent == "sector_performance":
            top_sec = data.get("top_pipeline_sector", "Mining")
            lines.append(f"### 🏭 Sector Performance & Pipeline Health")
            lines.append(f"**{top_sec}** currently leads the business across pipeline volume and operational delivery.\n")

            sectors = data.get("sectors", [])
            if sectors:
                lines.append("| Sector | Pipeline Value | Active Deals | Work Orders | Billed Value | Collected |")
                lines.append("| :--- | :--- | :--- | :--- | :--- | :--- |")
                for s in sectors[:6]:
                    lines.append(f"| **{s['sector']}** | {s['pipeline_formatted']} | {s['active_deals']} | {s['work_orders_count']} | {s['billed_formatted']} | {s['collected_formatted']} |")
                lines.append("")

        elif intent == "revenue":
            lines.append("### 💰 Financial & Revenue Intelligence")
            lines.append(f"- **Total Won Contract Value:** **{data.get('won_value_formatted', '₹0')}** across {data.get('won_deals_count', 0)} deals")
            lines.append(f"- **Total Recognized Billing (Excl. GST):** **{data.get('total_billed_formatted', '₹0')}**")
            lines.append(f"- **Total Collected Amount (Incl. GST):** **{data.get('total_collected_formatted', '₹0')}**")
            lines.append(f"- **Outstanding Receivables:** **{data.get('receivable_formatted', '₹0')}**\n")

            sw = data.get("software_platforms", [])
            if sw:
                lines.append("#### Software Platform Attachments (SPECTRA / DMO)")
                for p in sw:
                    lines.append(f"- **{p['platform']}**: {p['formatted']}")
                lines.append("")

            top_wos = data.get("top_completed_work_orders", [])
            if top_wos:
                lines.append("#### 🏆 Largest Completed Work Orders")
                for w in top_wos[:3]:
                    lines.append(f"- **{w['deal_name']}** ({w['serial_no'] or 'N/A'}, {w['sector']}): **{w['billed_formatted']}**")
                lines.append("")

        elif intent == "delays":
            delayed_cnt = data.get("delayed_count", 0)
            lines.append(f"### ⚠️ Operational Risk & Delay Radar")
            if delayed_cnt == 0:
                lines.append("✅ **No work orders are currently identified as delayed.** All projects are on track or within their scheduled completion windows.")
            else:
                lines.append(f"Found **{delayed_cnt} work order(s)** past their scheduled delivery date requiring executive attention.\n")
                lines.append("| Project / Deal | Customer Code | Sector | Status | Due Date | Days Overdue | Risk |")
                lines.append("| :--- | :--- | :--- | :--- | :--- | :--- | :--- |")
                for d in data.get("delayed_work_orders", [])[:6]:
                    lines.append(f"| **{d['deal_name']}** | `{d['customer_code'] or 'N/A'}` | {d['sector']} | {d['execution_status']} | {d['probable_end_date'] or 'N/A'} | {d['days_delayed']} days | **{d['risk_level']}** |")
                lines.append("")

        elif intent == "work_orders":
            lines.append("### 🛠️ Work Orders & Operations Status")
            lines.append(f"- **Total Work Orders:** **{data.get('total_work_orders', 0)}**")
            lines.append(f"- **Completed:** **{data.get('completed_count', 0)}**")
            lines.append(f"- **Ongoing Execution:** **{data.get('ongoing_count', 0)}**")
            lines.append(f"- **Paused / Struck:** **{data.get('paused_count', 0)}**")
            lines.append(f"- **Not Started:** **{data.get('not_started_count', 0)}**\n")

        elif intent == "leadership_update":
            lines.append(f"### 📋 {data.get('headline', 'Leadership Executive Update')}\n")
            pipe = data.get("pipeline", {})
            rev = data.get("revenue", {})
            ops = data.get("operations", {})

            lines.append("#### 1. Sales Pipeline")
            lines.append(f"- **Total Pipeline:** **{pipe.get('total_value_formatted')}** ({pipe.get('weighted_value_formatted')} weighted) across {pipe.get('active_deals_count')} deals.")
            lines.append(f"- **Top Sector:** **{pipe.get('top_sector')}**")
            lines.append(f"- **Won Deals:** **{pipe.get('won_deals_count')}**\n")

            lines.append("#### 2. Financial & Revenue Performance")
            lines.append(f"- **Total Recognized Billing:** **{rev.get('billed_formatted')}**")
            lines.append(f"- **Collections:** **{rev.get('collected_formatted')}**")
            lines.append(f"- **Receivables Outstanding:** **{rev.get('receivable_formatted')}**\n")

            lines.append("#### 3. Operations & Delivery")
            lines.append(f"- **Total Work Orders:** {ops.get('total_work_orders')} (Completed: **{ops.get('completed')}**, Ongoing: **{ops.get('ongoing')}**)")
            lines.append(f"- **Delayed / At-Risk:** **{ops.get('delayed_count')} projects**\n")

            lines.append("#### 4. Strategic Key Insights")
            for ins in data.get("key_insights", []):
                lines.append(f"- {ins}")
            lines.append("")

            risks = data.get("risks", [])
            if risks:
                lines.append("#### 5. Identified Business Risks")
                for r in risks:
                    lines.append(f"- ⚠️ {r}")
                lines.append("")

        else: # Search
            s = data.get("search_results", {})
            lines.append(f"### 🔍 Search Results for '{s.get('query')}'")
            deals_found = s.get("deals", [])
            wos_found = s.get("work_orders", [])

            if deals_found:
                lines.append("#### Matching Deals")
                for d in deals_found[:5]:
                    lines.append(f"- **{d['name']}** ({d['sector']}) — {d['value_formatted']} | Stage: `{d['stage']}`")
                lines.append("")

            if wos_found:
                lines.append("#### Matching Work Orders")
                for w in wos_found[:5]:
                    lines.append(f"- **{w['deal_name']}** (`{w['serial_no'] or 'N/A'}`) — Status: `{w['status']}` | Billed: {w['billed_formatted']}")
                lines.append("")

            if not deals_found and not wos_found:
                lines.append("No exact records matched your search query. Please try searching by customer code (e.g. `COMPANY089`), deal name (e.g. `Sakura`), or sector (e.g. `Mining`).")

        # Append Data Quality Notes
        dq_notes = data.get("data_quality_notes", [])
        if dq_notes:
            lines.append("> ⚠️ **Data Quality Notice:** " + " ".join(dq_notes))

        return "\n".join(lines)
