# generators/sched_c.py
from dataclasses import dataclass, field, asdict
from typing import Dict, Tuple, List, Any
import random, json
from generators.common import compute_state_tax, ELECTIVE_DEFERRAL_LIMIT_BY_YEAR

@dataclass
class ScheduleCRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    business_name: str = ""
    principal_business_code: str = ""
    gross_receipts: float = 0.0
    returns_and_allowances: float = 0.0
    cogs: float = 0.0
    expenses: Dict[str,float] = field(default_factory=dict)
    total_expenses: float = 0.0
    net_profit_or_loss: float = 0.0

def generate_expense_breakdown(gross:float, business_code:str) -> Dict[str,float]:
    # Use ranges per spec: advertising 1-8%, contract_labor 2-15%, car 5-20%, supplies 1-10%, office 1-10%, other 1-10%
    props = {
        "advertising": random.uniform(0.01,0.08),
        "contract_labor": random.uniform(0.02,0.15),
        "car_and_travel": random.uniform(0.05,0.20),
        "office_expenses": random.uniform(0.01,0.10),
        "supplies": random.uniform(0.01,0.10),
        "depreciation": random.uniform(0.01,0.06),
        "rent": random.uniform(0.01,0.10),
        "other": random.uniform(0.01,0.10)
    }
    expenses = {}
    total = 0.0
    for k,p in props.items():
        val = round(gross * p * random.uniform(0.8,1.2),2)
        expenses[k] = val
        total += val
    # adjust to avoid expenses exceeding gross
    if total > gross * 0.98:
        scale = (gross * 0.85) / total
        for k in list(expenses.keys()):
            expenses[k] = round(expenses[k] * scale,2)
    return expenses

def compute_schedule_c(year:int, context:dict, strict_mode:bool=False, allow_state:bool=True) -> ScheduleCRecord:
    rec = ScheduleCRecord()
    rec.year = year

    # If a seeded ScheduleCRecord is provided in context, prefer it (useful for tests/seeds)
    seeded = context.get('sched_c_list')
    if seeded:
        first = seeded[0]
        if isinstance(first, ScheduleCRecord):
            return first
        if isinstance(first, dict):
            # convert dict to ScheduleCRecord
            for k,v in first.items():
                if hasattr(rec, k):
                    setattr(rec, k, v)
            return rec

    # decide whether to create C: based on presence of 1099-NEC or random chance
    if not context.get("1099_nec") and random.random() > 0.15:
        return rec  # empty indicates not created

    rec.business_name = random.choice(["Consulting LLC","Corner Store","Bakery Co","Freelance Dev"])
    rec.principal_business_code = str(random.randint(1000,9999))
    # gross receipts aggregated from 1099-NEC that match or random if none
    gross = 0.0
    for n in context.get("1099_nec", []):
        gross += getattr(n, "box1_nonemployee_comp", 0.0)
    if gross == 0.0:
        gross = round(random.uniform(5000,200000),2)
    rec.gross_receipts = gross
    rec.returns_and_allowances = 0.0

    # COGS typically 0-30% depending on business type
    rec.cogs = round(gross * random.uniform(0.0, 0.30),2)

    rec.expenses = generate_expense_breakdown(rec.gross_receipts, rec.principal_business_code)
    rec.total_expenses = round(sum(rec.expenses.values()),2)
    rec.net_profit_or_loss = round(rec.gross_receipts - rec.cogs - rec.total_expenses,2)
    # ensure not zero: if net is 0, nudge 'other' expense downward
    if abs(rec.net_profit_or_loss) < 1.0:
        # reduce other expense if present
        if 'other' in rec.expenses and rec.expenses['other'] > 0:
            reduce_by = min(rec.expenses['other'] * 0.3,  max(50, rec.total_expenses * 0.05))
            rec.expenses['other'] = round(rec.expenses['other'] - reduce_by,2)
            rec.total_expenses = round(sum(rec.expenses.values()),2)
            rec.net_profit_or_loss = round(rec.gross_receipts - rec.cogs - rec.total_expenses,2)
        # if still nearly zero, add small profit
        if abs(rec.net_profit_or_loss) < 1.0:
            rec.net_profit_or_loss = round(random.uniform(500, max(500, rec.gross_receipts*0.05)),2)

    return rec

def serialize_schedule_c(rec:ScheduleCRecord):
    d = asdict(rec)
    d['expenses'] = json.dumps(rec.expenses)
    for k,v in d.items():
        if v is None: d[k] = ""
        elif isinstance(v,float): d[k] = f"{v:.2f}"
    return d

def validate_schedule_c(rec:ScheduleCRecord, context:dict) -> Tuple[bool,List[str]]:
    issues=[]
    if rec.net_profit_or_loss != round(rec.gross_receipts - rec.cogs - rec.total_expenses,2):
        issues.append("net profit mismatch")
    return (len(issues)==0, issues)
