import json
import logging
from typing import Any, Dict, List, Optional, Tuple
import httpx
from app.config import settings

logger = logging.getLogger(__name__)

MONDAY_API_URL = "https://api.monday.com/v2"

BOARD_QUERY = """
query GetBoardData($board_id: [ID!]!, $cursor: String) {
  boards(ids: $board_id) {
    id
    name
    columns {
      id
      title
      type
    }
    items_page(limit: 500, cursor: $cursor) {
      cursor
      items {
        id
        name
        column_values {
          id
          text
          value
          type
        }
      }
    }
  }
}
"""

import time
from typing import Any, Dict, List, Optional, Tuple

_BOARD_CACHE: Dict[str, Tuple[float, List[Dict[str, Any]], List[Dict[str, Any]]]] = {}
CACHE_TTL_SECONDS = 60.0

class MondayClient:
    def __init__(self, api_token: Optional[str] = None):
        self.api_token = api_token or settings.MONDAY_API_TOKEN
        self.headers = {
            "Authorization": f"Bearer {self.api_token}",
            "Content-Type": "application/json",
            "API-Version": "2024-01"
        }

    @property
    def is_configured(self) -> bool:
        return bool(self.api_token and self.api_token.strip())

    async def fetch_board_items(
        self, board_id: str, max_pages: int = 10, force_refresh: bool = False
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]], Optional[str]]:
        """
        Fetch all items and column metadata from a Monday.com board using GraphQL.
        Includes 60s cache and exponential retry for network resilience.
        """
        if not self.is_configured:
            return [], [], "Monday.com API token is not configured."

        if not board_id or not str(board_id).strip():
            return [], [], "Board ID is required."

        cache_key = f"{board_id}_{self.api_token[:10]}"
        now = time.time()
        if not force_refresh and cache_key in _BOARD_CACHE:
            cached_time, cached_items, cached_cols = _BOARD_CACHE[cache_key]
            if now - cached_time < CACHE_TTL_SECONDS:
                return cached_items, cached_cols, None

        all_items: List[Dict[str, Any]] = []
        columns: List[Dict[str, Any]] = []
        cursor: Optional[str] = None
        page = 0

        async with httpx.AsyncClient(timeout=45.0) as client:
            while page < max_pages:
                page += 1
                variables = {"board_id": [str(board_id)]}
                if cursor:
                    variables["cursor"] = cursor

                response = None
                last_err = None
                for attempt in range(3):
                    try:
                        response = await client.post(
                            MONDAY_API_URL,
                            json={"query": BOARD_QUERY, "variables": variables},
                            headers=self.headers
                        )
                        if response.status_code in [200, 400, 401, 403, 404]:
                            break
                        # Retry on 5xx or 429
                        await asyncio.sleep(0.5 * (attempt + 1))
                    except (httpx.RequestError, httpx.TimeoutException) as e:
                        last_err = e
                        await asyncio.sleep(0.8 * (attempt + 1))

                if response is None:
                    return [], [], f"Network error communicating with Monday.com: {last_err}"

                if response.status_code != 200:
                    return [], [], f"Monday.com API error (HTTP {response.status_code}): {response.text}"

                data = response.json()
                if "errors" in data:
                    error_msg = "; ".join([e.get("message", "Unknown GraphQL error") for e in data["errors"]])
                    return [], [], f"Monday.com GraphQL error: {error_msg}"

                boards = data.get("data", {}).get("boards", [])
                if not boards:
                    return [], [], f"Board with ID {board_id} was not found."

                board = boards[0]
                if not columns:
                    columns = board.get("columns", [])

                items_page = board.get("items_page", {})
                items = items_page.get("items", [])

                col_id_to_title = {c["id"]: c["title"] for c in columns}

                for item in items:
                    row: Dict[str, Any] = {
                        "id": item["id"],
                        "name": item["name"]
                    }
                    for cv in item.get("column_values", []):
                        col_title = col_id_to_title.get(cv["id"], cv["id"])
                        val_text = cv.get("text")
                        if val_text is not None and val_text != "":
                            row[col_title] = val_text
                        else:
                            raw_val = cv.get("value")
                            if raw_val:
                                try:
                                    parsed = json.loads(raw_val)
                                    row[col_title] = parsed
                                except Exception:
                                    row[col_title] = raw_val
                            else:
                                row[col_title] = None
                    all_items.append(row)

                cursor = items_page.get("cursor")
                if not cursor:
                    break

        _BOARD_CACHE[cache_key] = (now, all_items, columns)
        return all_items, columns, None

# Sample seed data based directly on the actual assignment dataset from the Excel/PDF uploads
# Used when API credentials are not provided or for offline development/testing
def get_mock_deals_raw() -> List[Dict[str, Any]]:
    return [
        {"id": "deal-1", "Deal Name": "Naruto", "Owner code": "OWNER_001", "Client Code": "COMPANY089", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 489360.0, "Tentative Close Date": "2026-02-26", "Deal Stage": "B. Sales Qualified Leads", "Product deal": "Service + Spectra", "Sector/service": "Mining", "Created Date": "2025-12-26"},
        {"id": "deal-2", "Deal Name": "Sasuke", "Owner code": "OWNER_001", "Client Code": "COMPANY091", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": None, "Masked Deal value": 17616960.0, "Tentative Close Date": "2026-02-28", "Deal Stage": "B. Sales Qualified Leads", "Product deal": None, "Sector/service": "Mining", "Created Date": "2025-09-15"},
        {"id": "deal-3", "Deal Name": "Sasuke", "Owner code": "OWNER_002", "Client Code": "COMPANY124", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 611700.0, "Tentative Close Date": "2026-02-26", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": None, "Sector/service": "Powerline", "Created Date": "2025-11-12"},
        {"id": "deal-4", "Deal Name": "Sakura", "Owner code": "OWNER_002", "Client Code": "COMPANY046", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Low", "Masked Deal value": 2348928.0, "Tentative Close Date": "2026-03-20", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": None, "Sector/service": "Powerline", "Created Date": "2025-10-14"},
        {"id": "deal-5", "Deal Name": "Sakura", "Owner code": "OWNER_002", "Client Code": "COMPANY148", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 428190.0, "Tentative Close Date": "2026-02-26", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": None, "Sector/service": "Powerline", "Created Date": "2025-10-10"},
        {"id": "deal-6", "Deal Name": "Sakura", "Owner code": "OWNER_002", "Client Code": "COMPANY047", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 2936160.0, "Tentative Close Date": "2026-02-12", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": None, "Sector/service": "Powerline", "Created Date": "2025-07-07"},
        {"id": "deal-7", "Deal Name": "Sakura", "Owner code": "OWNER_003", "Client Code": "COMPANY197", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Low", "Masked Deal value": 305850000.0, "Tentative Close Date": "2024-09-30", "Deal Stage": "D. Feasibility", "Product deal": "Pure Service", "Sector/service": "Tender", "Created Date": "2024-08-30"},
        {"id": "deal-8", "Deal Name": "Sakura", "Owner code": "OWNER_001", "Client Code": "COMPANY177", "Deal Status": "On Hold", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": None, "Tentative Close Date": "2025-06-11", "Deal Stage": "M. Projects On Hold", "Product deal": None, "Sector/service": "Powerline", "Created Date": "2024-11-17"},
        {"id": "deal-9", "Deal Name": "Sakura", "Owner code": "OWNER_001", "Client Code": "COMPANY094", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": None, "Tentative Close Date": "2025-06-12", "Deal Stage": "M. Projects On Hold", "Product deal": None, "Sector/service": "Renewables", "Created Date": "2024-11-17"},
        {"id": "deal-10", "Deal Name": "Sakura", "Owner code": "OWNER_001", "Client Code": "COMPANY178", "Deal Status": "On Hold", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": None, "Tentative Close Date": "2025-06-23", "Deal Stage": "M. Projects On Hold", "Product deal": None, "Sector/service": "Renewables", "Created Date": "2024-08-09"},
        {"id": "deal-11", "Deal Name": "Sakura", "Owner code": "OWNER_004", "Client Code": "COMPANY149", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 4281900.0, "Tentative Close Date": "2026-01-31", "Deal Stage": "H. Work Order Received", "Product deal": "Spectra + DMO", "Sector/service": "DSP", "Created Date": "2025-11-19"},
        {"id": "deal-12", "Deal Name": "Sakura", "Owner code": "OWNER_004", "Client Code": "COMPANY149", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Low", "Masked Deal value": 6117000.0, "Tentative Close Date": "2026-03-25", "Deal Stage": "F. Negotiations", "Product deal": "Hardware", "Sector/service": "DSP", "Created Date": "2025-11-19"},
        {"id": "deal-13", "Deal Name": "Sakura", "Owner code": "OWNER_002", "Client Code": "COMPANY171", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Low", "Masked Deal value": 1835100.0, "Tentative Close Date": "2026-02-20", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": None, "Sector/service": "Renewables", "Created Date": "2025-05-21"},
        {"id": "deal-14", "Deal Name": "Sakura", "Owner code": "OWNER_003", "Client Code": "COMPANY111", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 7832265.523, "Tentative Close Date": "2026-01-31", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": "Pure Service", "Sector/service": "Railways", "Created Date": "2025-09-15"},
        {"id": "deal-15", "Deal Name": "Sakura", "Owner code": "OWNER_003", "Client Code": "COMPANY111", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 7832265.523, "Tentative Close Date": "2026-02-28", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": "Pure Service", "Sector/service": "Railways", "Created Date": "2026-01-08"},
        {"id": "deal-16", "Deal Name": "Sakura", "Owner code": "OWNER_003", "Client Code": "COMPANY111", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 7832265.523, "Tentative Close Date": "2026-03-31", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": "Pure Service", "Sector/service": "Railways", "Created Date": "2026-01-08"},
        {"id": "deal-17", "Deal Name": "Sakura", "Owner code": "OWNER_004", "Client Code": "COMPANY149", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 12234000.0, "Tentative Close Date": "2026-02-14", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": "Dock + DMO + Spectra + Service", "Sector/service": "DSP", "Created Date": None},
        {"id": "deal-18", "Deal Name": "Sakura", "Owner code": "OWNER_004", "Client Code": "COMPANY129", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 1835100.0, "Tentative Close Date": "2026-01-08", "Deal Stage": "F. Negotiations", "Product deal": "Service + Spectra", "Sector/service": "Mining", "Created Date": "2025-11-14"},
        {"id": "deal-19", "Deal Name": "Sakura", "Owner code": "OWNER_004", "Client Code": "COMPANY129", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 1101060.0, "Tentative Close Date": "2026-01-15", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": "Dock + Spectra + Service", "Sector/service": "Mining", "Created Date": "2025-11-14"},
        {"id": "deal-20", "Deal Name": "Sakura", "Owner code": "OWNER_004", "Client Code": "COMPANY107", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 3670200.0, "Tentative Close Date": "2026-01-15", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": "Dock + DMO + Spectra + Service", "Sector/service": "DSP", "Created Date": "2025-11-14"},
        {"id": "deal-21", "Deal Name": "Luffy", "Owner code": "OWNER_003", "Client Code": "COMPANY093", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 122340000.0, "Tentative Close Date": "2026-02-28", "Deal Stage": "F. Negotiations", "Product deal": "Service + Spectra", "Sector/service": "Mining", "Created Date": "2025-11-17"},
        {"id": "deal-22", "Deal Name": "Zoro", "Owner code": "OWNER_003", "Client Code": "COMPANY067", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 3058500.0, "Tentative Close Date": "2026-01-15", "Deal Stage": "B. Sales Qualified Leads", "Product deal": "Pure Service", "Sector/service": "Renewables", "Created Date": "2025-11-18"},
        {"id": "deal-23", "Deal Name": "Nami", "Owner code": "OWNER_004", "Client Code": "COMPANY110", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Low", "Masked Deal value": 91755000.0, "Tentative Close Date": "2026-01-15", "Deal Stage": "E. Proposal/Commercials Sent", "Product deal": "Service + Spectra", "Sector/service": "Railways", "Created Date": "2025-11-18"},
        {"id": "deal-24", "Deal Name": "Sanji", "Owner code": "OWNER_003", "Client Code": "COMPANY048", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Medium", "Masked Deal value": 7340400.0, "Tentative Close Date": "2026-02-15", "Deal Stage": "F. Negotiations", "Product deal": "Dock + DMO", "Sector/service": "Railways", "Created Date": "2025-11-18"},
        {"id": "deal-25", "Deal Name": "Rukia", "Owner code": "OWNER_001", "Client Code": "COMPANY087", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 3058500.0, "Tentative Close Date": "2026-04-01", "Deal Stage": "C. Demo Done", "Product deal": "Service + Spectra", "Sector/service": "Mining", "Created Date": "2025-11-18"},
        {"id": "deal-26", "Deal Name": "Bugs Bunny", "Owner code": "OWNER_003", "Client Code": "COMPANY126", "Deal Status": "Won", "Close Date (A)": "2025-11-28", "Closure Probability": "High", "Masked Deal value": 489360.0, "Tentative Close Date": "2025-08-31", "Deal Stage": "G. Project Won", "Product deal": "Pure Service", "Sector/service": "Renewables", "Created Date": "2025-04-30"},
        {"id": "deal-27", "Deal Name": "Scooby-Doo", "Owner code": "OWNER_001", "Client Code": "COMPANY024", "Deal Status": "Won", "Close Date (A)": "2025-12-31", "Closure Probability": "High", "Masked Deal value": 14277078.0, "Tentative Close Date": "2025-08-31", "Deal Stage": "H. Work Order Received", "Product deal": "Pure Service", "Sector/service": "Powerline", "Created Date": "2025-05-05"},
        {"id": "deal-28", "Deal Name": "Alias_160", "Owner code": "OWNER_001", "Client Code": "COMPANY090", "Deal Status": "Won", "Close Date (A)": "2025-07-18", "Closure Probability": "High", "Masked Deal value": 2424950.0, "Tentative Close Date": "2025-09-15", "Deal Stage": "G. Project Won", "Product deal": "Pure Service", "Sector/service": "Mining", "Created Date": "2025-08-16"},
        {"id": "deal-29", "Deal Name": "Alias_162", "Owner code": "OWNER_003", "Client Code": "COMPANY111", "Deal Status": "Won", "Close Date (A)": "2026-01-12", "Closure Probability": "High", "Masked Deal value": 4787115.0, "Tentative Close Date": "2025-12-31", "Deal Stage": "G. Project Won", "Product deal": "Pure Service", "Sector/service": "Railways", "Created Date": "2025-09-15"},
        {"id": "deal-30", "Deal Name": "Tanjiro", "Owner code": "OWNER_003", "Client Code": "COMPANY161", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "High", "Masked Deal value": 5872320.0, "Tentative Close Date": "2026-01-31", "Deal Stage": "F. Negotiations", "Product deal": "Pure Service", "Sector/service": "Renewables", "Created Date": "2025-11-26"},
        {"id": "deal-31", "Deal Name": "Edward Elric", "Owner code": "OWNER_002", "Client Code": "COMPANY179", "Deal Status": "Dead", "Close Date (A)": None, "Closure Probability": None, "Masked Deal value": 17739300.0, "Tentative Close Date": "2025-05-13", "Deal Stage": "L. Project Lost", "Product deal": "Pure Service", "Sector/service": "Mining", "Created Date": "2024-11-17"},
        {"id": "deal-32", "Deal Name": "Alphonse", "Owner code": "OWNER_003", "Client Code": "COMPANY058", "Deal Status": "Dead", "Close Date (A)": None, "Closure Probability": None, "Masked Deal value": 21409500.0, "Tentative Close Date": "2025-01-14", "Deal Stage": "L. Project Lost", "Product deal": "Pure Service", "Sector/service": "Renewables", "Created Date": "2024-11-17"},
        {"id": "deal-33", "Deal Name": "Unknown Deal Error", "Owner code": "OWNER_006", "Client Code": "COMPANY099", "Deal Status": "Open", "Close Date (A)": None, "Closure Probability": "Low", "Masked Deal value": "#VALUE!", "Tentative Close Date": "2026-02-15", "Deal Stage": "D. Feasibility", "Product deal": None, "Sector/service": None, "Created Date": None}
    ]

def get_mock_work_orders_raw() -> List[Dict[str, Any]]:
    return [
        {"id": "wo-1", "Deal name masked": "Scooby-Doo", "Customer Name Code": "WOCOMPANY_002", "Serial #": "SDPLDEAL-075", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": "2025-09-27", "Date of PO/LOI": "2025-10-29", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-31", "Probable End Date": "2025-06-03", "BD/KAM Personnel code": "OWNER_003", "Sector": "Mining", "Type of Work": "Raw images/videography", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2026-01-14", "latest invoice no.": "SDPL/FY25-26/916", "Amount in Rupees (Excl of GST) (Masked)": 264398.08, "Amount in Rupees (Incl of GST) (Masked)": 311989.73, "Billed Value in Rupees (Excl of GST.) (Masked)": 23959.68, "Billed Value in Rupees (Incl of GST.) (Masked)": 0.0, "Collected Amount in Rupees (Incl of GST.) (Masked)": 0.0, "Amount Receivable (Masked)": 0.0, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "5360 HA", "Quantity billed (till date)": None, "Balance in quantity": 5360.0, "Invoice Status": None, "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": "Update Required"},
        {"id": "wo-2", "Deal name masked": "Appa", "Customer Name Code": "WOCOMPANY_038", "Serial #": "SDPLDEAL-101", "Nature of Work": "Proof of Concept", "Last executed month of recurring project": None, "Execution Status": "Not Started", "Data Delivery Date": None, "Date of PO/LOI": "2025-07-31", "Document Type": "Purchase Order", "Probable Start Date": "2025-08-11", "Probable End Date": "2025-08-15", "BD/KAM Personnel code": "OWNER_002", "Sector": "Powerline", "Type of Work": "Powerline Inspection", "Is any Skylark software platform part of the client deliverables in this deal?": None, "Last invoice date": None, "latest invoice no.": None, "Amount in Rupees (Excl of GST) (Masked)": 154150.0, "Amount in Rupees (Incl of GST) (Masked)": 181897.0, "Billed Value in Rupees (Excl of GST.) (Masked)": 184980.0, "Billed Value in Rupees (Incl of GST.) (Masked)": 0.0, "Collected Amount in Rupees (Incl of GST.) (Masked)": 0.0, "Amount Receivable (Masked)": 0.0, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "4", "Quantity billed (till date)": None, "Balance in quantity": 4.0, "Invoice Status": None, "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": None},
        {"id": "wo-3", "Deal name masked": "Sakura", "Customer Name Code": "WOCOMPANY_002", "Serial #": "SDPLDEAL-002", "Nature of Work": "Monthly Contract", "Last executed month of recurring project": "Dec", "Execution Status": "Executed until current month", "Data Delivery Date": "2025-12-31", "Date of PO/LOI": "2025-05-16", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-01", "Probable End Date": "2026-04-30", "BD/KAM Personnel code": "OWNER_003", "Sector": "Mining", "Type of Work": "Volumetric survey", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": None, "latest invoice no.": None, "Amount in Rupees (Excl of GST) (Masked)": 2984097.36, "Amount in Rupees (Incl of GST) (Masked)": 3521234.88, "Billed Value in Rupees (Excl of GST.) (Masked)": 1215157.54, "Billed Value in Rupees (Incl of GST.) (Masked)": 28272.42, "Collected Amount in Rupees (Incl of GST.) (Masked)": 0.0, "Amount Receivable (Masked)": 28272.42, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "3000", "Quantity billed (till date)": None, "Balance in quantity": 3000.0, "Invoice Status": None, "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": None},
        {"id": "wo-4", "Deal name masked": "Sakura", "Customer Name Code": "WOCOMPANY_002", "Serial #": "SDPLDEAL-003", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": None, "Date of PO/LOI": "2025-05-08", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-20", "Probable End Date": "2025-05-31", "BD/KAM Personnel code": "OWNER_003", "Sector": "Mining", "Type of Work": "Topography Survey: RGB", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-09-15", "latest invoice no.": "SDPL/FY25-26/449", "Amount in Rupees (Excl of GST) (Masked)": 184980.0, "Amount in Rupees (Incl of GST) (Masked)": 218276.4, "Billed Value in Rupees (Excl of GST.) (Masked)": 135652.0, "Billed Value in Rupees (Incl of GST.) (Masked)": 218276.4, "Collected Amount in Rupees (Incl of GST.) (Masked)": 66880.14, "Amount Receivable (Masked)": 151396.26, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "600", "Quantity billed (till date)": None, "Balance in quantity": 600.0, "Invoice Status": "Not billed yet", "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": None},
        {"id": "wo-5", "Deal name masked": "SpongeBob", "Customer Name Code": "WOCOMPANY_032", "Serial #": "SDPLDEAL-004", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": None, "Date of PO/LOI": "2025-05-06", "Document Type": "LOA/LOI", "Probable Start Date": "2025-05-24", "Probable End Date": "2025-06-20", "BD/KAM Personnel code": "OWNER_003", "Sector": "Powerline", "Type of Work": "Powerline Inspection", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": None, "latest invoice no.": None, "Amount in Rupees (Excl of GST) (Masked)": 1132250.25, "Amount in Rupees (Incl of GST) (Masked)": 1336055.29, "Billed Value in Rupees (Excl of GST.) (Masked)": 3662604.0, "Billed Value in Rupees (Incl of GST.) (Masked)": 1433885.90, "Collected Amount in Rupees (Incl of GST.) (Masked)": 0.0, "Amount Receivable (Masked)": 1433885.90, "AR Priority account": "Priority", "Quantity by Ops": None, "Quantities as per PO": "59.33", "Quantity billed (till date)": None, "Balance in quantity": 59.33, "Invoice Status": None, "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Closed", "Billing Status": "Partially Billed"},
        {"id": "wo-6", "Deal name masked": "Edward Elric", "Customer Name Code": "WOCOMPANY_008", "Serial #": "SDPLDEAL-005", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": None, "Date of PO/LOI": "2025-05-16", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-20", "Probable End Date": "2025-05-31", "BD/KAM Personnel code": "OWNER_003", "Sector": "Renewables", "Type of Work": "Hydrology", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-07-18", "latest invoice no.": "SDPL/FY25-26/359", "Amount in Rupees (Excl of GST) (Masked)": 135652.0, "Amount in Rupees (Incl of GST) (Masked)": 160069.36, "Billed Value in Rupees (Excl of GST.) (Masked)": 151417.19, "Billed Value in Rupees (Incl of GST.) (Masked)": 160069.36, "Collected Amount in Rupees (Incl of GST.) (Masked)": 160069.36, "Amount Receivable (Masked)": 0.0, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "1", "Quantity billed (till date)": 1.0, "Balance in quantity": 0.0, "Invoice Status": "Fully Billed", "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": "BIlled"},
        {"id": "wo-7", "Deal name masked": "Pumbaa", "Customer Name Code": "WOCOMPANY_047", "Serial #": "SDPLDEAL-001", "Nature of Work": "Annual Rate Contract", "Last executed month of recurring project": "June", "Execution Status": "Ongoing", "Data Delivery Date": None, "Date of PO/LOI": "2025-05-15", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-19", "Probable End Date": "2025-11-19", "BD/KAM Personnel code": "OWNER_005", "Sector": "Renewables", "Type of Work": "Others", "Is any Skylark software platform part of the client deliverables in this deal?": "SPECTRA", "Last invoice date": "2025-09-06", "latest invoice no.": "SDPL/FY25-26/431", "Amount in Rupees (Excl of GST) (Masked)": 3995568.0, "Amount in Rupees (Incl of GST) (Masked)": 4714770.24, "Billed Value in Rupees (Excl of GST.) (Masked)": 1742808.44, "Billed Value in Rupees (Incl of GST.) (Masked)": 4321872.72, "Collected Amount in Rupees (Incl of GST.) (Masked)": 1405108.08, "Amount Receivable (Masked)": 2916764.64, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "12", "Quantity billed (till date)": 2.0, "Balance in quantity": 10.0, "Invoice Status": "Partially Billed", "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": None},
        {"id": "wo-8", "Deal name masked": "Sakura", "Customer Name Code": "WOCOMPANY_002", "Serial #": "SDPLDEAL-006", "Nature of Work": "Monthly Contract", "Last executed month of recurring project": "November", "Execution Status": "Executed until current month", "Data Delivery Date": None, "Date of PO/LOI": "2025-05-21", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-01", "Probable End Date": "2026-04-30", "BD/KAM Personnel code": "OWNER_003", "Sector": "Mining", "Type of Work": "Topography Survey: RGB", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-06-16", "latest invoice no.": "SDPL/FY25-26/064", "Amount in Rupees (Excl of GST) (Masked)": 727588.0, "Amount in Rupees (Incl of GST) (Masked)": 858553.84, "Billed Value in Rupees (Excl of GST.) (Masked)": 81360.37, "Billed Value in Rupees (Incl of GST.) (Masked)": 178672.29, "Collected Amount in Rupees (Incl of GST.) (Masked)": 178672.18, "Amount Receivable (Masked)": 0.10, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "1600", "Quantity billed (till date)": None, "Balance in quantity": 1600.0, "Invoice Status": "Partially Billed", "Expected Billing Month": None, "Actual Billing Month": None, "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": None},
        {"id": "wo-9", "Deal name masked": "Alias_160", "Customer Name Code": "WOCOMPANY_051", "Serial #": "SDPLDEAL-008", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": "2025-05-28", "Date of PO/LOI": "2025-04-10", "Document Type": "Purchase Order", "Probable Start Date": "2025-04-20", "Probable End Date": "2025-05-31", "BD/KAM Personnel code": "OWNER_001", "Sector": "Mining", "Type of Work": "Topography Survey: RGB", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-07-23", "latest invoice no.": "SDPL/FY25-26/365", "Amount in Rupees (Excl of GST) (Masked)": 126649.64, "Amount in Rupees (Incl of GST) (Masked)": 149446.58, "Billed Value in Rupees (Excl of GST.) (Masked)": 112652.82, "Billed Value in Rupees (Incl of GST.) (Masked)": 96005.24, "Collected Amount in Rupees (Incl of GST.) (Masked)": None, "Amount Receivable (Masked)": 96005.24, "AR Priority account": None, "Quantity by Ops": "447.17", "Quantities as per PO": "460", "Quantity billed (till date)": None, "Balance in quantity": 460.0, "Invoice Status": "Fully Billed", "Expected Billing Month": None, "Actual Billing Month": "July", "Actual Collection Month": None, "WO Status (billed)": "Closed", "Billing Status": None},
        {"id": "wo-10", "Deal name masked": "Mojo Jojo", "Customer Name Code": "WOCOMPANY_036", "Serial #": "SDPLDEAL-021", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": "2025-06-24", "Date of PO/LOI": "2025-04-10", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-01", "Probable End Date": "2025-05-31", "BD/KAM Personnel code": "OWNER_001", "Sector": "Mining", "Type of Work": "Topography Survey: RGB", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-07-19", "latest invoice no.": "SDPL/FY25-26/360", "Amount in Rupees (Excl of GST) (Masked)": 227987.85, "Amount in Rupees (Incl of GST) (Masked)": 269025.66, "Billed Value in Rupees (Excl of GST.) (Masked)": 215828.50, "Billed Value in Rupees (Incl of GST.) (Masked)": 254677.63, "Collected Amount in Rupees (Incl of GST.) (Masked)": 233094.38, "Amount Receivable (Masked)": 21583.24, "AR Priority account": None, "Quantity by Ops": "1206.67", "Quantities as per PO": "1275", "Quantity billed (till date)": None, "Balance in quantity": 1275.0, "Invoice Status": "Fully Billed", "Expected Billing Month": None, "Actual Billing Month": "July", "Actual Collection Month": None, "WO Status (billed)": "Closed", "Billing Status": None},
        {"id": "wo-11", "Deal name masked": "Tanjiro", "Customer Name Code": "WOCOMPANY_005", "Serial #": "SDPLDEAL-026", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": "2025-06-16", "Date of PO/LOI": "2025-04-10", "Document Type": "Purchase Order", "Probable Start Date": "2025-05-01", "Probable End Date": "2025-05-30", "BD/KAM Personnel code": "OWNER_001", "Sector": "Mining", "Type of Work": "Topography Survey: RGB", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-08-07", "latest invoice no.": "SDPL/FY25-26/394", "Amount in Rupees (Excl of GST) (Masked)": 440190.74, "Amount in Rupees (Incl of GST) (Masked)": 519425.07, "Billed Value in Rupees (Excl of GST.) (Masked)": 396450.37, "Billed Value in Rupees (Incl of GST.) (Masked)": 467811.44, "Collected Amount in Rupees (Incl of GST.) (Masked)": 467810.72, "Amount Receivable (Masked)": 0.72, "AR Priority account": None, "Quantity by Ops": "1073.63", "Quantities as per PO": "1180", "Quantity billed (till date)": None, "Balance in quantity": 1180.0, "Invoice Status": "Fully Billed", "Expected Billing Month": None, "Actual Billing Month": "August", "Actual Collection Month": None, "WO Status (billed)": "Closed", "Billing Status": None},
        {"id": "wo-12", "Deal name masked": "Armin", "Customer Name Code": "WOCOMPANY_020", "Serial #": "SDPLDEAL-030", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Completed", "Data Delivery Date": "2025-05-09", "Date of PO/LOI": "2025-04-10", "Document Type": "Purchase Order", "Probable Start Date": "2025-04-15", "Probable End Date": "2025-05-30", "BD/KAM Personnel code": "OWNER_001", "Sector": "Mining", "Type of Work": "Topography Survey: RGB", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-08-07", "latest invoice no.": "SDPL/FY25-26/396", "Amount in Rupees (Excl of GST) (Masked)": 355161.6, "Amount in Rupees (Incl of GST) (Masked)": 419090.69, "Billed Value in Rupees (Excl of GST.) (Masked)": 336437.92, "Billed Value in Rupees (Incl of GST.) (Masked)": 396996.75, "Collected Amount in Rupees (Incl of GST.) (Masked)": None, "Amount Receivable (Masked)": 396996.75, "AR Priority account": None, "Quantity by Ops": "1505.65", "Quantities as per PO": "1600", "Quantity billed (till date)": None, "Balance in quantity": 1600.0, "Invoice Status": "Fully Billed", "Expected Billing Month": None, "Actual Billing Month": "August", "Actual Collection Month": None, "WO Status (billed)": "Closed", "Billing Status": None},
        {"id": "wo-13", "Deal name masked": "Alphonse", "Customer Name Code": "WOCOMPANY_009", "Serial #": "SDPLDEAL-040", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Ongoing", "Data Delivery Date": None, "Date of PO/LOI": "2025-04-10", "Document Type": "Purchase Order", "Probable Start Date": "2025-06-12", "Probable End Date": "2025-06-30", "BD/KAM Personnel code": "OWNER_001", "Sector": "Mining", "Type of Work": "Topography Survey: RGB", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-08-21", "latest invoice no.": "SDPL/FY25-26/418", "Amount in Rupees (Excl of GST) (Masked)": 755939.27, "Amount in Rupees (Incl of GST) (Masked)": 892008.34, "Billed Value in Rupees (Excl of GST.) (Masked)": 545913.72, "Billed Value in Rupees (Incl of GST.) (Masked)": 644178.18, "Collected Amount in Rupees (Incl of GST.) (Masked)": 383312.44, "Amount Receivable (Masked)": 260865.75, "AR Priority account": "Priority", "Quantity by Ops": "6539.58", "Quantities as per PO": "5838", "Quantity billed (till date)": None, "Balance in quantity": 5838.0, "Invoice Status": "Partially Billed", "Expected Billing Month": None, "Actual Billing Month": "August", "Actual Collection Month": None, "WO Status (billed)": "Closed", "Billing Status": None},
        {"id": "wo-14", "Deal name masked": "Timon", "Customer Name Code": "WOCOMPANY_046", "Serial #": "SDPLDEAL-050", "Nature of Work": "Proof of Concept", "Last executed month of recurring project": None, "Execution Status": "Pause / struck", "Data Delivery Date": None, "Date of PO/LOI": "2025-06-17", "Document Type": "Purchase Order", "Probable Start Date": "2025-01-01", "Probable End Date": "2025-06-20", "BD/KAM Personnel code": "OWNER_003", "Sector": "Railways", "Type of Work": "LiDAR Survey: LiDAR", "Is any Skylark software platform part of the client deliverables in this deal?": "NONE", "Last invoice date": "2025-06-17", "latest invoice no.": "SDPL/FY25-26/068", "Amount in Rupees (Excl of GST) (Masked)": 443952.0, "Amount in Rupees (Incl of GST) (Masked)": 523863.36, "Billed Value in Rupees (Excl of GST.) (Masked)": 443952.0, "Billed Value in Rupees (Incl of GST.) (Masked)": 523863.36, "Collected Amount in Rupees (Incl of GST.) (Masked)": 523863.36, "Amount Receivable (Masked)": 0.0, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "1", "Quantity billed (till date)": 1.0, "Balance in quantity": 0.0, "Invoice Status": "Fully Billed", "Expected Billing Month": None, "Actual Billing Month": "June", "Actual Collection Month": None, "WO Status (billed)": "Closed", "Billing Status": None},
        {"id": "wo-15", "Deal name masked": "Delayed Project Alpha", "Customer Name Code": "WOCOMPANY_019", "Serial #": "SDPLDEAL-066", "Nature of Work": "One time Project", "Last executed month of recurring project": None, "Execution Status": "Ongoing", "Data Delivery Date": None, "Date of PO/LOI": "2025-06-11", "Document Type": "Purchase Order", "Probable Start Date": "2025-06-02", "Probable End Date": "2025-06-13", "BD/KAM Personnel code": "OWNER_001", "Sector": "Renewables", "Type of Work": "Solar Inspection, Thermography", "Is any Skylark software platform part of the client deliverables in this deal?": "SPECTRA", "Last invoice date": None, "latest invoice no.": None, "Amount in Rupees (Excl of GST) (Masked)": 5224698.44, "Amount in Rupees (Incl of GST) (Masked)": 6165144.16, "Billed Value in Rupees (Excl of GST.) (Masked)": 2330748.0, "Billed Value in Rupees (Incl of GST.) (Masked)": 2750282.64, "Collected Amount in Rupees (Incl of GST.) (Masked)": 0.0, "Amount Receivable (Masked)": 2750282.64, "AR Priority account": None, "Quantity by Ops": None, "Quantities as per PO": "Rate based on MW slabs", "Quantity billed (till date)": None, "Balance in quantity": None, "Invoice Status": "Partially Billed", "Expected Billing Month": None, "Actual Billing Month": "Dec", "Actual Collection Month": None, "WO Status (billed)": "Open", "Billing Status": "Update Required"}
    ]
