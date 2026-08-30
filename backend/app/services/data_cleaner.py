import re
from datetime import datetime, date
from typing import Any, Dict, List, Optional, Tuple
from dateutil import parser as date_parser
from app.models.schemas import DealRecord, WorkOrderRecord, DataQualityReport, DataQualityIssue

COLUMN_ALIASES = {
    # Deals board
    "deal_name": ["deal name", "deal_name", "name", "opportunity", "title", "deal name masked"],
    "owner_code": ["owner code", "owner_code", "owner", "bd/kam", "bd/kam personnel code", "kam", "sales rep"],
    "client_code": ["client code", "client_code", "customer code", "customer name code", "account", "client", "customer"],
    "deal_status": ["deal status", "deal_status", "status", "stage status"],
    "close_date": ["close date", "close date (a)", "actual close date", "closed date", "close_date"],
    "closure_probability": ["closure probability", "probability", "confidence", "win probability"],
    "deal_value": ["masked deal value", "deal value", "deal_value", "amount", "value", "pipeline value", "estimated value"],
    "tentative_close_date": ["tentative close date", "expected close date", "target close date", "close date target", "due date"],
    "deal_stage": ["deal stage", "deal_stage", "stage", "sales stage", "funnel stage"],
    "product_deal": ["product deal", "product_deal", "product", "offering", "service type", "solution"],
    "sector": ["sector/service", "sector", "industry", "vertical", "domain"],
    "created_date": ["created date", "created_date", "lead date", "date created", "creation date"],

    # Work orders board
    "serial_no": ["serial #", "serial no", "serial_no", "wo number", "work order id", "project id", "id"],
    "nature_of_work": ["nature of work", "contract type", "engagement model", "work nature"],
    "last_executed_month": ["last executed month of recurring project", "last executed month", "execution month"],
    "execution_status": ["execution status", "project status", "delivery status", "work order status", "operational status"],
    "data_delivery_date": ["data delivery date", "delivery date", "dispatch date"],
    "po_date": ["date of po/loi", "po date", "loi date", "order date"],
    "doc_type": ["document type", "doc type", "po/loi type"],
    "probable_start_date": ["probable start date", "start date", "target start date", "commencement date"],
    "probable_end_date": ["probable end date", "end date", "due date", "expected completion date", "target end date"],
    "type_of_work": ["type of work", "scope of work", "service scope"],
    "software_platform": ["is any skylark software platform part of the client deliverables in this deal?", "software platform", "platform", "software", "spectra/dmo"],
    "last_invoice_date": ["last invoice date", "invoice date", "latest invoice date"],
    "latest_invoice_no": ["latest invoice no.", "invoice no", "invoice number"],
    "amount_excl_gst": ["amount in rupees (excl of gst) (masked)", "amount excl gst", "total amount excl gst", "order value excl gst"],
    "amount_incl_gst": ["amount in rupees (incl of gst) (masked)", "amount incl gst", "total amount incl gst"],
    "billed_value_excl_gst": ["billed value in rupees (excl of gst.) (masked)", "billed amount excl gst", "billed value excl gst"],
    "billed_value_incl_gst": ["billed value in rupees (incl of gst.) (masked)", "billed value incl gst"],
    "collected_amount_incl_gst": ["collected amount in rupees (incl of gst.) (masked)", "collected amount", "received amount", "collections"],
    "amount_receivable": ["amount receivable (masked)", "receivable", "outstanding", "pending payment"],
    "is_ar_priority": ["ar priority account", "ar priority", "priority account"],
    "quantity_by_ops": ["quantity by ops", "ops quantity", "actual volume"],
    "quantity_as_per_po": ["quantities as per po", "po quantity", "target volume"],
    "quantity_billed": ["quantity billed (till date)", "billed quantity"],
    "balance_quantity": ["balance in quantity", "balance quantity", "remaining quantity"],
    "invoice_status": ["invoice status", "invoicing status"],
    "billing_status": ["billing status", "wo billing status"],
    "wo_status_billed": ["wo status (billed)", "billed status", "closure status"]
}

SECTOR_CANONICAL_MAP = {
    "energy": "Renewables",
    "mining": "Mining",
    "mine": "Mining",
    "powerline": "Powerline",
    "power": "Powerline",
    "power lines": "Powerline",
    "transmission": "Powerline",
    "renewables": "Renewables",
    "renewable": "Renewables",
    "solar": "Renewables",
    "wind": "Renewables",
    "railways": "Railways",
    "railway": "Railways",
    "rail": "Railways",
    "construction": "Construction",
    "infra": "Construction",
    "infrastructure": "Construction",
    "tender": "Tender",
    "tenders": "Tender",
    "dsp": "DSP",
    "security": "Security and Surveillance",
    "security and surveillance": "Security and Surveillance",
    "surveillance": "Security and Surveillance",
    "aviation": "Aviation",
    "manufacturing": "Manufacturing",
    "others": "Others",
    "other": "Others"
}

def normalize_text(val: Any) -> Optional[str]:
    """Strip whitespace, collapse duplicate spaces, handle nulls."""
    if val is None:
        return None
    s = str(val).strip()
    if not s or s.lower() in ["none", "null", "nan", "n/a", "#n/a", "-", ""]:
        return None
    # collapse multiple spaces
    return re.sub(r"\s+", " ", s)

def normalize_sector(val: Any) -> Optional[str]:
    """Map messy sector strings into standardized domain sector names."""
    norm = normalize_text(val)
    if not norm:
        return None
    
    clean = norm.lower()
    for pattern, canonical in SECTOR_CANONICAL_MAP.items():
        if pattern == clean or pattern in clean:
            return canonical
    return norm.title()

def parse_currency(val: Any) -> Optional[float]:
    """Robustly parse messy currency numbers, removing symbols, commas, and handling #VALUE!."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        if str(val).lower() == "nan":
            return None
        return float(val)
    
    s = str(val).strip()
    if not s or s.upper() in ["#VALUE!", "NULL", "NONE", "NAN", "N/A", "-", ""]:
        return None
    
    # Remove currency symbols (₹, Rs, Rs., $, commas, spaces)
    clean = re.sub(r"[₹\$,\s]|Rs\.?|INR", "", s, flags=re.IGNORECASE).strip()
    
    try:
        num = float(clean)
        return num
    except (ValueError, TypeError):
        return None

def parse_number(val: Any) -> Optional[float]:
    """Parse numeric values with optional trailing text like HA, MW, days, km, Acres."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip()
    if not s or s.upper() in ["#VALUE!", "NULL", "NONE", "NAN", "N/A"]:
        return None
    # Extract first numeric sequence (including optional decimal and sign)
    match = re.search(r"[-+]?\d*\.?\d+", s.replace(",", ""))
    if match:
        try:
            return float(match.group(0))
        except (ValueError, TypeError):
            return None
    return None

def parse_date(val: Any) -> Optional[date]:
    """Parse various date string formats into standard date object."""
    if val is None:
        return None
    if isinstance(val, (datetime, date)):
        return val.date() if isinstance(val, datetime) else val
    
    s = normalize_text(val)
    if not s:
        return None
    
    # Check for simple ISO YYYY-MM-DD
    iso_match = re.match(r"^(\d{4})[-/](\d{1,2})[-/](\d{1,2})$", s)
    if iso_match:
        try:
            y, m, d = int(iso_match.group(1)), int(iso_match.group(2)), int(iso_match.group(3))
            return date(y, m, d)
        except ValueError:
            pass
            
    # Try general parser
    try:
        parsed = date_parser.parse(s, fuzzy=True)
        return parsed.date()
    except Exception:
        return None

def find_matching_column(available_columns: List[str], target_field: str) -> Optional[str]:
    """Find the best column matching a canonical field using COLUMN_ALIASES."""
    aliases = COLUMN_ALIASES.get(target_field, [target_field])
    
    # Pass 1: Exact case-insensitive match
    for col in available_columns:
        col_clean = col.strip().lower()
        for alias in aliases:
            if col_clean == alias.lower():
                return col
                
    # Pass 2: Substring or containment match
    for col in available_columns:
        col_clean = col.strip().lower()
        for alias in aliases:
            if alias.lower() in col_clean or col_clean in alias.lower():
                return col
                
    return None

def map_deal_row(raw_row: Dict[str, Any], col_map: Dict[str, str]) -> DealRecord:
    """Map a raw dictionary/GraphQL item into a clean DealRecord."""
    def get_val(field: str) -> Any:
        col_name = col_map.get(field)
        if col_name and col_name in raw_row:
            return raw_row[col_name]
        # fallback to direct key lookup
        return raw_row.get(field)

    item_id = str(raw_row.get("id", raw_row.get("item_id", "deal_item")))
    name = normalize_text(get_val("deal_name") or raw_row.get("name", "Unnamed Deal")) or "Unnamed Deal"
    
    deal_val_raw = get_val("deal_value")
    deal_value = parse_currency(deal_val_raw)
    
    prob_raw = normalize_text(get_val("closure_probability"))
    prob = None
    if prob_raw:
        if "high" in prob_raw.lower():
            prob = "High"
        elif "med" in prob_raw.lower():
            prob = "Medium"
        elif "low" in prob_raw.lower():
            prob = "Low"
        else:
            prob = prob_raw.title()
            
    close_d = parse_date(get_val("close_date"))
    tentative_d = parse_date(get_val("tentative_close_date"))
    created_d = parse_date(get_val("created_date"))
    
    return DealRecord(
        id=item_id,
        name=name,
        owner_code=normalize_text(get_val("owner_code")),
        client_code=normalize_text(get_val("client_code")),
        deal_status=normalize_text(get_val("deal_status")),
        close_date=close_d.isoformat() if close_d else None,
        closure_probability=prob,
        deal_value=deal_value,
        tentative_close_date=tentative_d.isoformat() if tentative_d else None,
        deal_stage=normalize_text(get_val("deal_stage")),
        product_deal=normalize_text(get_val("product_deal")),
        sector=normalize_sector(get_val("sector")),
        created_date=created_d.isoformat() if created_d else None,
        raw_values=raw_row
    )

def map_work_order_row(raw_row: Dict[str, Any], col_map: Dict[str, str]) -> WorkOrderRecord:
    """Map a raw dictionary/GraphQL item into a clean WorkOrderRecord."""
    def get_val(field: str) -> Any:
        col_name = col_map.get(field)
        if col_name and col_name in raw_row:
            return raw_row[col_name]
        return raw_row.get(field)

    item_id = str(raw_row.get("id", raw_row.get("item_id", "wo_item")))
    deal_name = normalize_text(get_val("deal_name") or raw_row.get("name", "Unnamed Work Order")) or "Unnamed Work Order"
    
    po_d = parse_date(get_val("po_date"))
    start_d = parse_date(get_val("probable_start_date"))
    end_d = parse_date(get_val("probable_end_date"))
    delivery_d = parse_date(get_val("data_delivery_date"))
    inv_d = parse_date(get_val("last_invoice_date"))
    
    ar_prio_raw = normalize_text(get_val("is_ar_priority"))
    is_ar_prio = bool(ar_prio_raw and "priority" in ar_prio_raw.lower())

    return WorkOrderRecord(
        id=item_id,
        deal_name=deal_name,
        customer_code=normalize_text(get_val("client_code")),
        serial_no=normalize_text(get_val("serial_no")),
        nature_of_work=normalize_text(get_val("nature_of_work")),
        last_executed_month=normalize_text(get_val("last_executed_month")),
        execution_status=normalize_text(get_val("execution_status")),
        data_delivery_date=delivery_d.isoformat() if delivery_d else None,
        po_date=po_d.isoformat() if po_d else None,
        doc_type=normalize_text(get_val("doc_type")),
        probable_start_date=start_d.isoformat() if start_d else None,
        probable_end_date=end_d.isoformat() if end_d else None,
        owner_code=normalize_text(get_val("owner_code")),
        sector=normalize_sector(get_val("sector")),
        type_of_work=normalize_text(get_val("type_of_work")),
        software_platform=normalize_text(get_val("software_platform")),
        last_invoice_date=inv_d.isoformat() if inv_d else None,
        latest_invoice_no=normalize_text(get_val("latest_invoice_no")),
        amount_excl_gst=parse_currency(get_val("amount_excl_gst")),
        amount_incl_gst=parse_currency(get_val("amount_incl_gst")),
        billed_value_excl_gst=parse_currency(get_val("billed_value_excl_gst")),
        billed_value_incl_gst=parse_currency(get_val("billed_value_incl_gst")),
        collected_amount_incl_gst=parse_currency(get_val("collected_amount_incl_gst")),
        amount_receivable=parse_currency(get_val("amount_receivable")),
        is_ar_priority=is_ar_prio,
        quantity_by_ops=normalize_text(get_val("quantity_by_ops")),
        quantity_as_per_po=normalize_text(get_val("quantity_as_per_po")),
        quantity_billed=parse_number(get_val("quantity_billed")),
        balance_quantity=parse_number(get_val("balance_quantity")),
        invoice_status=normalize_text(get_val("invoice_status")),
        billing_status=normalize_text(get_val("billing_status")),
        wo_status_billed=normalize_text(get_val("wo_status_billed")),
        raw_values=raw_row
    )

def audit_dataset_quality(deals: List[DealRecord], work_orders: List[WorkOrderRecord]) -> DataQualityReport:
    """Generate a comprehensive audit of data quality across deals and work orders."""
    missing_sec_deals = sum(1 for d in deals if not d.sector)
    missing_val_deals = sum(1 for d in deals if d.deal_value is None)
    missing_dates_deals = sum(1 for d in deals if not d.tentative_close_date and not d.close_date)
    
    missing_sec_wo = sum(1 for w in work_orders if not w.sector)
    missing_dates_wo = sum(1 for w in work_orders if not w.probable_end_date and not w.data_delivery_date)
    invalid_currency_records = sum(1 for d in deals if d.raw_values.get("Masked Deal value") == "#VALUE!")
    
    issues: List[DataQualityIssue] = []
    notes: List[str] = []
    
    if missing_sec_deals > 0:
        issues.append(DataQualityIssue(
            category="Missing Sector",
            description=f"{missing_sec_deals} deals have unassigned sector classifications.",
            impacted_records_count=missing_sec_deals,
            examples=[d.name for d in deals if not d.sector][:3]
        ))
        notes.append(f"{missing_sec_deals} deals do not specify an industry sector.")
        
    if missing_val_deals > 0:
        issues.append(DataQualityIssue(
            category="Missing Deal Value",
            description=f"{missing_val_deals} deals have missing or unparseable monetary amounts.",
            impacted_records_count=missing_val_deals,
            examples=[d.name for d in deals if d.deal_value is None][:3]
        ))
        notes.append(f"{missing_val_deals} deals lack numeric deal valuations.")
        
    if missing_dates_wo > 0:
        issues.append(DataQualityIssue(
            category="Missing Work Order Due Dates",
            description=f"{missing_dates_wo} work orders lack end dates for delay computation.",
            impacted_records_count=missing_dates_wo,
            examples=[w.deal_name for w in work_orders if not w.probable_end_date][:3]
        ))
        notes.append(f"{missing_dates_wo} work orders are missing probable completion dates.")
        
    if invalid_currency_records > 0:
        issues.append(DataQualityIssue(
            category="Formula/Syntax Errors in Source",
            description=f"{invalid_currency_records} records contain '#VALUE!' excel calculation errors.",
            impacted_records_count=invalid_currency_records,
            examples=["Deal amount stored as #VALUE!"]
        ))
        notes.append(f"Found source errors (e.g. #VALUE!) which were excluded from financial sums.")
        
    return DataQualityReport(
        total_deals=len(deals),
        total_work_orders=len(work_orders),
        missing_sectors_deals=missing_sec_deals,
        missing_values_deals=missing_val_deals,
        missing_dates_deals=missing_dates_deals,
        missing_sectors_wo=missing_sec_wo,
        missing_dates_wo=missing_dates_wo,
        invalid_currency_records=invalid_currency_records,
        issues=issues,
        notes=notes
    )
