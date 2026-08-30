from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple
from collections import defaultdict
from app.models.schemas import (
    DealRecord, WorkOrderRecord, PipelineSummary, SectorPipelineMetric,
    StagePipelineMetric, DelayAnalysisResult, DelayedWorkOrder,
    ExecutiveSummary, LeadershipUpdateResponse, DataSourcesInfo
)
from app.utils.helpers import format_currency_inr, get_current_date_info, get_quarter_range, is_date_in_range
from app.services.data_cleaner import parse_date

PROBABILITY_WEIGHTS = {
    "High": 0.80,
    "Medium": 0.50,
    "Low": 0.20
}

def analyze_pipeline(
    deals: List[DealRecord],
    sector_filter: Optional[str] = None,
    timeframe: Optional[str] = None,
    reference_date: Optional[date] = None
) -> PipelineSummary:
    """
    Perform deterministic calculations on the Deals funnel.
    Supports timeframe filtering ('this_quarter', 'last_quarter', 'q1', 'q2', 'q3', 'q4', 'this_year').
    """
    ref_d = reference_date or date.today()
    date_info = get_current_date_info(ref_d)
    
    start_filter_date: Optional[date] = None
    end_filter_date: Optional[date] = None
    timeframe_desc: Optional[str] = None

    if timeframe:
        tf_lower = timeframe.lower().strip()
        if "this quarter" in tf_lower or "current quarter" in tf_lower or tf_lower == "this_quarter":
            start_filter_date = date_info["quarter_start"]
            end_filter_date = date_info["quarter_end"]
            timeframe_desc = f"{date_info['quarter_name']} ({start_filter_date.strftime('%b %d')} - {end_filter_date.strftime('%b %d, %Y')})"
        elif "last quarter" in tf_lower or "previous quarter" in tf_lower or tf_lower == "last_quarter":
            prev_q = 4 if date_info["quarter"] == 1 else date_info["quarter"] - 1
            prev_year = date_info["year"] - 1 if date_info["quarter"] == 1 else date_info["year"]
            start_filter_date, end_filter_date = get_quarter_range(prev_year, prev_q)
            timeframe_desc = f"Q{prev_q} {prev_year} ({start_filter_date.strftime('%b %d')} - {end_filter_date.strftime('%b %d, %Y')})"
        elif tf_lower in ["q1", "q2", "q3", "q4"]:
            q_num = int(tf_lower[1])
            start_filter_date, end_filter_date = get_quarter_range(date_info["year"], q_num)
            timeframe_desc = f"Q{q_num} {date_info['year']}"

    filtered_deals = []
    missing_sector_count = 0
    missing_value_count = 0

    for d in deals:
        # Sector filtering
        if sector_filter:
            if not d.sector:
                missing_sector_count += 1
                continue
            if sector_filter.lower() not in d.sector.lower():
                continue
        elif not d.sector:
            missing_sector_count += 1

        if d.deal_value is None:
            missing_value_count += 1

        # Date window filtering on tentative close date or close date
        if start_filter_date and end_filter_date:
            d_date = parse_date(d.tentative_close_date) or parse_date(d.close_date)
            if not d_date or not is_date_in_range(d_date, start_filter_date, end_filter_date):
                continue

        filtered_deals.append(d)

    # Calculate metrics
    total_val = 0.0
    weighted_val = 0.0
    won_val = 0.0
    active_count = 0
    won_count = 0
    lost_count = 0

    sector_groups = defaultdict(lambda: {"total": 0.0, "weighted": 0.0, "high_prob": 0.0, "count": 0})
    stage_groups = defaultdict(lambda: {"total": 0.0, "count": 0})

    for d in filtered_deals:
        st = (d.deal_status or "").lower()
        val = d.deal_value or 0.0
        prob = d.closure_probability or "Medium"
        weight = PROBABILITY_WEIGHTS.get(prob, 0.50)
        
        # Check active vs won vs dead
        if st in ["won", "closed won"] or (d.deal_stage and "won" in d.deal_stage.lower()):
            won_count += 1
            won_val += val
        elif st in ["dead", "lost", "closed lost"] or (d.deal_stage and "lost" in d.deal_stage.lower()):
            lost_count += 1
        else: # Active pipeline
            active_count += 1
            total_val += val
            weighted_val += (val * weight)
            
            sec = d.sector or "Unclassified"
            sector_groups[sec]["total"] += val
            sector_groups[sec]["weighted"] += (val * weight)
            sector_groups[sec]["count"] += 1
            if prob == "High":
                sector_groups[sec]["high_prob"] += val

            stage = d.deal_stage or "Open / Unspecified"
            stage_groups[stage]["total"] += val
            stage_groups[stage]["count"] += 1

    sector_breakdown = [
        SectorPipelineMetric(
            sector=k,
            total_value=v["total"],
            deal_count=v["count"],
            weighted_value=v["weighted"],
            high_prob_value=v["high_prob"]
        )
        for k, v in sorted(sector_groups.items(), key=lambda x: x[1]["total"], reverse=True)
    ]

    stage_breakdown = [
        StagePipelineMetric(
            stage=k,
            total_value=v["total"],
            deal_count=v["count"]
        )
        for k, v in sorted(stage_groups.items(), key=lambda x: x[1]["total"], reverse=True)
    ]

    top_deals = [
        {
            "id": d.id,
            "name": d.name,
            "sector": d.sector or "Unassigned",
            "value": d.deal_value,
            "value_formatted": format_currency_inr(d.deal_value),
            "probability": d.closure_probability or "Medium",
            "stage": d.deal_stage or "Active",
            "tentative_close_date": d.tentative_close_date
        }
        for d in sorted(
            [d for d in filtered_deals if (d.deal_status or "").lower() not in ["dead", "lost", "closed lost", "won", "closed won"]],
            key=lambda x: (x.deal_value or 0.0),
            reverse=True
        )[:5]
    ]

    notes = []
    if missing_sector_count > 0:
        notes.append(f"{missing_sector_count} deal(s) have unclassified sector information.")
    if missing_value_count > 0:
        notes.append(f"{missing_value_count} deal(s) have missing monetary deal valuations.")

    return PipelineSummary(
        total_pipeline_value=total_val,
        weighted_pipeline_value=weighted_val,
        active_deals_count=active_count,
        won_deals_count=won_count,
        won_deals_value=won_val,
        lost_deals_count=lost_count,
        sector_breakdown=sector_breakdown,
        stage_breakdown=stage_breakdown,
        top_deals=top_deals,
        timeframe_applied=timeframe_desc,
        data_quality_notes=notes
    )

def analyze_sector_performance(deals: List[DealRecord], work_orders: List[WorkOrderRecord]) -> Dict[str, Any]:
    """Combine Deals and Work Orders to assess comprehensive sector metrics."""
    pipeline_res = analyze_pipeline(deals)
    
    wo_by_sector = defaultdict(lambda: {"count": 0, "completed": 0, "ongoing": 0, "billed_val": 0.0, "collected": 0.0})
    for wo in work_orders:
        sec = wo.sector or "Unclassified"
        wo_by_sector[sec]["count"] += 1
        st = (wo.execution_status or "").lower()
        if "completed" in st:
            wo_by_sector[sec]["completed"] += 1
        elif "ongoing" in st or "executed" in st:
            wo_by_sector[sec]["ongoing"] += 1
        wo_by_sector[sec]["billed_val"] += (wo.billed_value_excl_gst or wo.amount_excl_gst or 0.0)
        wo_by_sector[sec]["collected"] += (wo.collected_amount_incl_gst or 0.0)

    combined_sectors = []
    all_sectors = set([s.sector for s in pipeline_res.sector_breakdown] + list(wo_by_sector.keys()))
    
    for sec in all_sectors:
        pipe_match = next((s for s in pipeline_res.sector_breakdown if s.sector == sec), None)
        wo_match = wo_by_sector.get(sec, {"count": 0, "completed": 0, "ongoing": 0, "billed_val": 0.0, "collected": 0.0})
        
        pipe_val = pipe_match.total_value if pipe_match else 0.0
        combined_sectors.append({
            "sector": sec,
            "pipeline_value": pipe_val,
            "pipeline_formatted": format_currency_inr(pipe_val),
            "active_deals": pipe_match.deal_count if pipe_match else 0,
            "work_orders_count": wo_match["count"],
            "completed_work_orders": wo_match["completed"],
            "ongoing_work_orders": wo_match["ongoing"],
            "billed_value": wo_match["billed_val"],
            "billed_formatted": format_currency_inr(wo_match["billed_val"]),
            "collected_value": wo_match["collected"],
            "collected_formatted": format_currency_inr(wo_match["collected"])
        })

    combined_sectors.sort(key=lambda x: (x["pipeline_value"] + x["billed_value"]), reverse=True)
    return {
        "sectors": combined_sectors,
        "top_pipeline_sector": combined_sectors[0]["sector"] if combined_sectors else "None",
        "total_sectors_count": len(combined_sectors)
    }

def analyze_revenue(deals: List[DealRecord], work_orders: List[WorkOrderRecord]) -> Dict[str, Any]:
    """Calculate recognized revenue, billed values, collected amounts, and software revenue."""
    won_deals = [d for d in deals if (d.deal_status or "").lower() in ["won", "closed won"] or (d.deal_stage and "won" in d.deal_stage.lower())]
    total_won_contract_value = sum(d.deal_value or 0.0 for d in won_deals)

    total_billed_excl_gst = sum(wo.billed_value_excl_gst or 0.0 for wo in work_orders)
    total_billed_incl_gst = sum(wo.billed_value_incl_gst or 0.0 for wo in work_orders)
    total_collected = sum(wo.collected_amount_incl_gst or 0.0 for wo in work_orders)
    total_receivable = sum(wo.amount_receivable or 0.0 for wo in work_orders if (wo.amount_receivable or 0.0) > 0)
    
    # Software attached breakdown
    software_breakdown = defaultdict(float)
    for wo in work_orders:
        platform = wo.software_platform or "NONE"
        val = wo.billed_value_excl_gst or wo.amount_excl_gst or 0.0
        software_breakdown[platform] += val

    top_completed_wos = [
        {
            "id": wo.id,
            "deal_name": wo.deal_name,
            "serial_no": wo.serial_no,
            "customer_code": wo.customer_code,
            "sector": wo.sector or "Unclassified",
            "billed_value": wo.billed_value_excl_gst,
            "billed_formatted": format_currency_inr(wo.billed_value_excl_gst),
            "amount": wo.amount_excl_gst,
            "amount_formatted": format_currency_inr(wo.amount_excl_gst)
        }
        for wo in sorted(
            [w for w in work_orders if "completed" in (w.execution_status or "").lower()],
            key=lambda x: (x.billed_value_excl_gst or x.amount_excl_gst or 0.0),
            reverse=True
        )[:5]
    ]

    return {
        "won_deals_count": len(won_deals),
        "total_won_contract_value": total_won_contract_value,
        "won_value_formatted": format_currency_inr(total_won_contract_value),
        "total_billed_excl_gst": total_billed_excl_gst,
        "total_billed_formatted": format_currency_inr(total_billed_excl_gst),
        "total_collected": total_collected,
        "total_collected_formatted": format_currency_inr(total_collected),
        "total_receivable": total_receivable,
        "receivable_formatted": format_currency_inr(total_receivable),
        "software_platforms": [
            {"platform": k, "amount": v, "formatted": format_currency_inr(v)}
            for k, v in sorted(software_breakdown.items(), key=lambda x: x[1], reverse=True)
        ],
        "top_completed_work_orders": top_completed_wos
    }

def analyze_work_order_status(work_orders: List[WorkOrderRecord]) -> Dict[str, Any]:
    """Breakdown work orders by execution and billing status."""
    status_counts = defaultdict(int)
    billing_counts = defaultdict(int)

    for wo in work_orders:
        status_counts[wo.execution_status or "Unspecified"] += 1
        billing_counts[wo.billing_status or wo.invoice_status or "Unspecified"] += 1

    return {
        "total_work_orders": len(work_orders),
        "execution_status_breakdown": dict(status_counts),
        "billing_status_breakdown": dict(billing_counts),
        "completed_count": sum(c for k, c in status_counts.items() if "completed" in k.lower()),
        "ongoing_count": sum(c for k, c in status_counts.items() if "ongoing" in k.lower() or "executed" in k.lower()),
        "not_started_count": sum(c for k, c in status_counts.items() if "not started" in k.lower()),
        "paused_count": sum(c for k, c in status_counts.items() if "pause" in k.lower() or "struck" in k.lower())
    }

def analyze_delays(work_orders: List[WorkOrderRecord], reference_date: Optional[date] = None) -> DelayAnalysisResult:
    """
    Detect delayed work orders deterministically.
    Condition:
    1. Execution Status is NOT 'Completed'
    2. Probable End Date or Delivery Date is in the past (< today)
    """
    today = reference_date or date.today()
    delayed: List[DelayedWorkOrder] = []
    missing_due_dates = 0

    for wo in work_orders:
        status_clean = (wo.execution_status or "").lower()
        if "completed" in status_clean:
            continue

        end_d = parse_date(wo.probable_end_date) or parse_date(wo.data_delivery_date)
        if not end_d:
            missing_due_dates += 1
            continue

        if end_d < today:
            days_overdue = (today - end_d).days
            risk = "Critical" if days_overdue > 60 else ("High" if days_overdue > 30 else "Medium")
            delayed.append(DelayedWorkOrder(
                deal_name=wo.deal_name,
                serial_no=wo.serial_no,
                customer_code=wo.customer_code,
                sector=wo.sector or "Unclassified",
                execution_status=wo.execution_status or "Ongoing",
                probable_end_date=end_d.isoformat(),
                amount_excl_gst=wo.amount_excl_gst,
                days_delayed=days_overdue,
                risk_level=risk
            ))

    delayed.sort(key=lambda x: (x.days_delayed or 0), reverse=True)
    notes = []
    if missing_due_dates > 0:
        notes.append(f"{missing_due_dates} active work order(s) lack expected completion dates.")

    return DelayAnalysisResult(
        total_work_orders=len(work_orders),
        delayed_count=len(delayed),
        delayed_work_orders=delayed,
        missing_due_date_count=missing_due_dates,
        notes=notes
    )

def search_records(
    query: str,
    deals: List[DealRecord],
    work_orders: List[WorkOrderRecord]
) -> Dict[str, Any]:
    """Search for specific clients, deal names, owner codes, or serial numbers."""
    q = query.lower().strip()
    matched_deals = []
    matched_wo = []

    for d in deals:
        fields = [d.name, d.owner_code, d.client_code, d.sector, d.deal_stage, d.product_deal]
        if any(f and q in f.lower() for f in fields):
            matched_deals.append({
                "id": d.id,
                "name": d.name,
                "client": d.client_code,
                "owner": d.owner_code,
                "sector": d.sector,
                "value_formatted": format_currency_inr(d.deal_value),
                "stage": d.deal_stage,
                "probability": d.closure_probability
            })

    for wo in work_orders:
        fields = [wo.deal_name, wo.customer_code, wo.serial_no, wo.owner_code, wo.sector, wo.type_of_work]
        if any(f and q in f.lower() for f in fields):
            matched_wo.append({
                "id": wo.id,
                "deal_name": wo.deal_name,
                "serial_no": wo.serial_no,
                "customer": wo.customer_code,
                "sector": wo.sector,
                "status": wo.execution_status,
                "amount_formatted": format_currency_inr(wo.amount_excl_gst),
                "billed_formatted": format_currency_inr(wo.billed_value_excl_gst)
            })

    return {
        "query": query,
        "deals_found": len(matched_deals),
        "work_orders_found": len(matched_wo),
        "deals": matched_deals[:10],
        "work_orders": matched_wo[:10]
    }

def generate_leadership_summary(
    deals: List[DealRecord],
    work_orders: List[WorkOrderRecord],
    reference_date: Optional[date] = None
) -> ExecutiveSummary:
    """Generate structured executive summary synthesizing pipeline, revenue, ops, risks, and data quality."""
    pipeline = analyze_pipeline(deals, reference_date=reference_date)
    revenue = analyze_revenue(deals, work_orders)
    ops = analyze_work_order_status(work_orders)
    delays = analyze_delays(work_orders, reference_date=reference_date)
    sector_perf = analyze_sector_performance(deals, work_orders)

    top_sector = sector_perf["top_pipeline_sector"]
    total_pipe_formatted = format_currency_inr(pipeline.total_pipeline_value)
    weighted_pipe_formatted = format_currency_inr(pipeline.weighted_pipeline_value)
    billed_formatted = revenue["total_billed_formatted"]

    insights = [
        f"Active sales pipeline stands at {total_pipe_formatted} ({weighted_pipe_formatted} probability-weighted) across {pipeline.active_deals_count} opportunities.",
        f"{top_sector} is the leading sector contributing the highest combined pipeline and revenue.",
        f"Operational execution is healthy with {ops['completed_count']} of {ops['total_work_orders']} work orders completed ({round(ops['completed_count'] / max(1, ops['total_work_orders']) * 100, 1)}% completion rate).",
        f"Total recognized billing reaches {billed_formatted} with collections at {revenue['total_collected_formatted']}."
    ]

    risks = []
    if delays.delayed_count > 0:
        risks.append(f"{delays.delayed_count} work orders are past their estimated delivery date and flagged as delayed or at-risk.")
    if revenue["total_receivable"] > 0:
        risks.append(f"Outstanding payment receivables amount to {revenue['receivable_formatted']}.")
    if pipeline.sector_breakdown:
        top_sec_share = (pipeline.sector_breakdown[0].total_value / max(1.0, pipeline.total_pipeline_value)) * 100
        if top_sec_share > 50:
            risks.append(f"High sector concentration: {pipeline.sector_breakdown[0].sector} accounts for {top_sec_share:.1f}% of overall pipeline value.")

    data_quality_notes = list(set(pipeline.data_quality_notes + delays.notes))

    return ExecutiveSummary(
        headline=f"Skylark Drones Executive Briefing — {date.today().strftime('%B %Y')}",
        pipeline={
            "total_value": pipeline.total_pipeline_value,
            "total_value_formatted": total_pipe_formatted,
            "weighted_value": pipeline.weighted_pipeline_value,
            "weighted_value_formatted": weighted_pipe_formatted,
            "active_deals_count": pipeline.active_deals_count,
            "won_deals_count": pipeline.won_deals_count,
            "top_sector": top_sector,
            "top_deals": pipeline.top_deals
        },
        operations={
            "total_work_orders": ops["total_work_orders"],
            "completed": ops["completed_count"],
            "ongoing": ops["ongoing_count"],
            "delayed_count": delays.delayed_count,
            "delayed_orders": [d.model_dump() for d in delays.delayed_work_orders[:5]]
        },
        revenue={
            "total_won_contract_value": revenue["total_won_contract_value"],
            "won_value_formatted": revenue["won_value_formatted"],
            "total_billed": revenue["total_billed_excl_gst"],
            "billed_formatted": billed_formatted,
            "total_collected": revenue["total_collected"],
            "collected_formatted": revenue["total_collected_formatted"],
            "total_receivable": revenue["total_receivable"],
            "receivable_formatted": revenue["receivable_formatted"]
        },
        key_insights=insights,
        risks=risks,
        data_quality_notes=data_quality_notes,
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    )
