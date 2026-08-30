import pytest
from datetime import date
from app.services.data_cleaner import (
    normalize_text, normalize_sector, parse_currency, parse_number,
    parse_date, find_matching_column, map_deal_row, map_work_order_row,
    audit_dataset_quality
)

def test_normalize_text():
    assert normalize_text("  hello   world  ") == "hello world"
    assert normalize_text(None) is None
    assert normalize_text("null") is None
    assert normalize_text("N/A") is None
    assert normalize_text("-") is None

def test_normalize_sector():
    assert normalize_sector("renewables") == "Renewables"
    assert normalize_sector("SOLAR") == "Renewables"
    assert normalize_sector("powerline") == "Powerline"
    assert normalize_sector("mine") == "Mining"
    assert normalize_sector("railway") == "Railways"
    assert normalize_sector("infra") == "Construction"
    assert normalize_sector("unknown_domain") == "Unknown_Domain"

def test_parse_currency():
    assert parse_currency("₹ 1,23,456.78") == 123456.78
    assert parse_currency("Rs. 50,000") == 50000.0
    assert parse_currency("$1,000,000.50") == 1000000.50
    assert parse_currency(250000) == 250000.0
    assert parse_currency("#VALUE!") is None
    assert parse_currency(None) is None
    assert parse_currency("  ") is None

def test_parse_number():
    assert parse_number("5360 HA") == 5360.0
    assert parse_number("40MW") == 40.0
    assert parse_number("45days") == 45.0
    assert parse_number("304 RKM") == 304.0
    assert parse_number(1250) == 1250.0
    assert parse_number("NA") is None

def test_parse_date():
    assert parse_date("2026-02-26") == date(2026, 2, 26)
    assert parse_date("2025/11/28") == date(2025, 11, 28)
    assert parse_date(None) is None
    assert parse_date("invalid_date") is None

def test_find_matching_column():
    cols = ["Deal name masked", "BD/KAM Personnel code", "Sector", "Masked Deal value"]
    assert find_matching_column(cols, "deal_name") == "Deal name masked"
    assert find_matching_column(cols, "owner_code") == "BD/KAM Personnel code"
    assert find_matching_column(cols, "sector") == "Sector"
    assert find_matching_column(cols, "deal_value") == "Masked Deal value"

def test_deal_and_work_order_mapping():
    deal_raw = {
        "id": "1",
        "Deal Name": "Naruto",
        "Masked Deal value": "₹ 4,89,360.00",
        "Sector/service": "Mining",
        "Closure Probability": "High",
        "Tentative Close Date": "2026-02-26"
    }
    col_map = {
        "deal_name": "Deal Name",
        "deal_value": "Masked Deal value",
        "sector": "Sector/service",
        "closure_probability": "Closure Probability",
        "tentative_close_date": "Tentative Close Date"
    }
    deal = map_deal_row(deal_raw, col_map)
    assert deal.name == "Naruto"
    assert deal.deal_value == 489360.0
    assert deal.sector == "Mining"
    assert deal.closure_probability == "High"
    assert deal.tentative_close_date == "2026-02-26"
