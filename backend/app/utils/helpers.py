import re
from datetime import datetime, date
from typing import Tuple, Optional

def format_currency_inr(amount: Optional[float], compact: bool = True) -> str:
    """Format currency nicely in INR (₹) with Lakhs/Crores for founder readability."""
    if amount is None or amount == 0:
        return "₹0"
    
    abs_amt = abs(amount)
    sign = "-" if amount < 0 else ""
    
    if compact:
        if abs_amt >= 10000000: # 1 Crore
            return f"{sign}₹{abs_amt / 10000000:.2f} Cr"
        elif abs_amt >= 100000: # 1 Lakh
            return f"{sign}₹{abs_amt / 100000:.2f} L"
        elif abs_amt >= 1000:
            return f"{sign}₹{abs_amt / 1000:.1f}k"
    
    return f"{sign}₹{amount:,.2f}"

def get_current_date_info(ref_date: Optional[date] = None) -> dict:
    """Get current calendar year, quarter, and month with standard date ranges."""
    today = ref_date or date.today()
    year = today.year
    month = today.month
    quarter = (month - 1) // 3 + 1
    
    # Quarter start and end dates
    q_start_month = (quarter - 1) * 3 + 1
    q_end_month = q_start_month + 2
    
    q_start = date(year, q_start_month, 1)
    if q_end_month in [1, 3, 5, 7, 8, 10, 12]:
        q_end = date(year, q_end_month, 31)
    elif q_end_month in [4, 6, 9, 11]:
        q_end = date(year, q_end_month, 30)
    else:
        q_end = date(year, q_end_month, 28)
        
    return {
        "today": today,
        "year": year,
        "month": month,
        "quarter": quarter,
        "quarter_name": f"Q{quarter} {year}",
        "quarter_start": q_start,
        "quarter_end": q_end,
    }

def get_quarter_range(year: int, quarter: int) -> Tuple[date, date]:
    """Return (start_date, end_date) for a given calendar year and quarter."""
    q_start_month = (quarter - 1) * 3 + 1
    q_end_month = q_start_month + 2
    start_d = date(year, q_start_month, 1)
    
    if q_end_month in [1, 3, 5, 7, 8, 10, 12]:
        end_d = date(year, q_end_month, 31)
    elif q_end_month in [4, 6, 9, 11]:
        end_d = date(year, q_end_month, 30)
    else:
        # leap year check
        is_leap = (year % 4 == 0 and year % 100 != 0) or (year % 400 == 0)
        end_d = date(year, q_end_month, 29 if is_leap else 28)
        
    return start_d, end_d

def is_date_in_range(d: Optional[date], start_date: date, end_date: date) -> bool:
    if not d:
        return False
    return start_date <= d <= end_date
