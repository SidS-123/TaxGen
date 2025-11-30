# generators/sched_b.py
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Tuple
import random, json

@dataclass
class InterestEntry:
    payer_name: str
    payer_tin: str
    interest_amount: float
    tax_exempt: bool = False

@dataclass
class DividendEntry:
    payer_name: str
    payer_tin: str
    dividend_amount: float
    qualified_amount: float

@dataclass
class ScheduleBRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    interest_entries: List[Dict] = field(default_factory=list)
    dividend_entries: List[Dict] = field(default_factory=list)
    total_interest: float = 0.0
    total_dividends: float = 0.0
    tax_exempt_interest_total: float = 0.0
    foreign_accounts_flag: bool = False

def compute_schedule_b(year:int, context:dict, strict_mode:bool=False, allow_state:bool=True) -> ScheduleBRecord:
    rec = ScheduleBRecord()
    rec.year = year
    # Build from 1099-INT present in context
    for i in context.get("1099_int", []):
        amt = getattr(i, "box1_interest", 0.0)
        tax_ex = getattr(i, "box8_tax_exempt_interest", 0.0)
        if amt:
            payer_name = getattr(i, "payer_name", "") or getattr(i, "payee_name", "") or "Interest Payer"
            payer_tin = getattr(i, "payer_tin", "") or getattr(i, "payer_id", "") or __import__('uuid').uuid4().hex[:9]
            entry = {"payer_name": payer_name, "payer_tin": payer_tin, "interest_amount": round(amt,2), "tax_exempt": tax_ex>0}
            rec.interest_entries.append(entry)
            rec.total_interest += amt
        if getattr(i,"box6_foreign_tax",0.0)>0:
            rec.foreign_accounts_flag = True
        if tax_ex and tax_ex > 0:
            rec.tax_exempt_interest_total += tax_ex

    # If no interest entries from context, synthesize 3-8 payers
    if not rec.interest_entries:
        count = random.randint(3,8)
        for idx in range(count):
            amt = round(random.uniform(5,1200),2)
            name = f"Bank {idx}"
            # occasionally generate a small tax-exempt muni interest
            tax_ex = round(random.uniform(0, amt * 0.5),2) if random.random() < 0.12 else 0.0
            rec.interest_entries.append({"payer_name": name, "payer_tin": __import__('uuid').uuid4().hex[:9], "interest_amount": amt, "tax_exempt": tax_ex>0})
            rec.total_interest += amt
            rec.tax_exempt_interest_total = round(rec.tax_exempt_interest_total + tax_ex,2)

    # Build dividends from context (support multiple 1099-DIV formats)
    for d in context.get("1099_divs", []):
        # support common field names
        a = getattr(d, "box1_dividends", getattr(d, "box1a_total_dividends", getattr(d, 'box1a', 0.0)))
        q = getattr(d, "box1b_qualified_dividends", getattr(d, 'box1b', 0.0))
        if a:
            qual = round(q if q else (a * random.uniform(0.2,0.85)),2)
            rec.dividend_entries.append({"payer_name": getattr(d,"payer_name",""), "payer_tin": getattr(d,"payer_tin",""), "dividend_amount": round(a,2), "qualified_amount": qual})
            rec.total_dividends += a
        if getattr(d,"box6_foreign_tax",0.0)>0 or getattr(d, 'foreign_tax_paid', 0.0) > 0:
            rec.foreign_accounts_flag = True

    # If no dividends but investments flagged, create dividends
    investment_flag = context.get('investment_income', None)
    if not rec.dividend_entries and (investment_flag or random.random() < 0.5):
        # if investments likely, create at least a moderate dividend
        total_div = round(random.uniform(100, random.uniform(500,10000)),2)
        qual = round(total_div * random.uniform(0.2,0.85),2)
        rec.dividend_entries.append({"payer_name": "Investment Co.", "payer_tin": __import__('uuid').uuid4().hex[:9], "dividend_amount": total_div, "qualified_amount": qual})
        rec.total_dividends += total_div

    # set foreign flag if big dividends
    if rec.total_dividends > 5000:
        rec.foreign_accounts_flag = True

    # Round totals and ensure types
    rec.total_interest = round(rec.total_interest,2)
    rec.total_dividends = round(rec.total_dividends,2)
    # Ensure at least 1 non-zero entry total
    if rec.total_interest == 0.0 and rec.interest_entries:
        rec.total_interest = round(sum(e.get('interest_amount',0.0) for e in rec.interest_entries),2)
    if rec.total_dividends == 0.0 and rec.dividend_entries:
        rec.total_dividends = round(sum(e.get('dividend_amount',0.0) for e in rec.dividend_entries),2)
    # Round tax-exempt total
    rec.tax_exempt_interest_total = round(rec.tax_exempt_interest_total,2)
    return rec

def serialize_schedule_b(rec:ScheduleBRecord):
    d = asdict(rec)
    d['interest_entries'] = json.dumps(rec.interest_entries)
    d['dividend_entries'] = json.dumps(rec.dividend_entries)
    for k,v in d.items():
        if v is None: d[k]=""
        elif isinstance(v,float): d[k]=f"{v:.2f}"
    return d

def validate_schedule_b(rec:ScheduleBRecord, context:dict) -> Tuple[bool,List[str]]:
    issues=[]
    return (len(issues)==0, issues)
