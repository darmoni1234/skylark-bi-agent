import pytest
from datetime import date
from app.models.schemas import DealRecord, WorkOrderRecord
from app.services.analytics import (
    analyze_pipeline, analyze_sector_performance,
    analyze_revenue, analyze_delays, generate_leadership_summary
)
from app.services.monday_client import get_mock_deals_raw, get_mock_work_orders_raw
from app.services.data_cleaner import map_deal_row, map_work_order_row, find_matching_column

@pytest.fixture
def sample_dataset():
    deals_raw = get_mock_deals_raw()
    wo_raw = get_mock_work_orders_raw()
    
    sample_deal_cols = list(deals_raw[0].keys())
    deal_col_map = {
        target: find_matching_column(sample_deal_cols, target) or target
        for target in ["deal_name", "owner_code", "client_code", "deal_status", "close_date",
                       "closure_probability", "deal_value", "tentative_close_date", "deal_stage",
                       "product_deal", "sector", "created_date"]
    }

    sample_wo_cols = list(wo_raw[0].keys())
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

    deals = [map_deal_row(d, deal_col_map) for d in deals_raw]
    wos = [map_work_order_row(w, wo_col_map) for w in wo_raw]
    return deals, wos

def test_analyze_pipeline(sample_dataset):
    deals, _ = sample_dataset
    res = analyze_pipeline(deals)
    assert res.total_pipeline_value > 0
    assert res.active_deals_count > 0
    assert len(res.sector_breakdown) > 0
    assert res.weighted_pipeline_value <= res.total_pipeline_value

def test_analyze_pipeline_sector_filter(sample_dataset):
    deals, _ = sample_dataset
    res = analyze_pipeline(deals, sector_filter="Mining")
    assert res.total_pipeline_value > 0
    for s in res.sector_breakdown:
        assert "mining" in s.sector.lower()

def test_analyze_delays(sample_dataset):
    _, wos = sample_dataset
    # Fix reference date to 2026-03-01 to test delay detection
    ref_d = date(2026, 3, 1)
    res = analyze_delays(wos, reference_date=ref_d)
    assert res.total_work_orders == len(wos)
    assert res.delayed_count > 0
    for d in res.delayed_work_orders:
        assert d.days_delayed > 0

def test_analyze_revenue(sample_dataset):
    deals, wos = sample_dataset
    res = analyze_revenue(deals, wos)
    assert res["total_won_contract_value"] > 0
    assert res["total_billed_excl_gst"] > 0
    assert len(res["software_platforms"]) > 0

def test_leadership_summary(sample_dataset):
    deals, wos = sample_dataset
    res = generate_leadership_summary(deals, wos)
    assert len(res.key_insights) >= 3
    assert "total_value" in res.pipeline
    assert "completed" in res.operations
