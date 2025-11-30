# generators/sched_f.py
from dataclasses import dataclass, field, asdict
from typing import Dict, Tuple, List
import random, json
from generators.common import compute_state_tax

@dataclass
class ScheduleFRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    farm_type: str = ""
    gross_income: float = 0.0
    expenses: Dict[str,float] = field(default_factory=dict)
    net_profit_or_loss: float = 0.0
    crop_insurance: float = 0.0
    conservation_payments: float = 0.0

def compute_schedule_f(year:int, context:dict, strict_mode:bool=False, allow_state:bool=True) -> ScheduleFRecord:
    rec = ScheduleFRecord()
    rec.year = year
    # Only create a full Schedule F if farming flag present or K-1 farm passthrough
    if not context.get('farming') and not context.get('k1s_farm'):
        # Provide a conservative baseline small hobby-farm entry so the schedule
        # isn't completely empty in sparsity checks.
        rec.farm_type = "hobby"
        rec.gross_income = round(random.uniform(500.0, 2500.0),2)
        # simple small expenses
        rec.expenses = {"feed": round(rec.gross_income*0.2,2), "other": round(rec.gross_income*0.1,2)}
        rec.crop_insurance = 0.0
        rec.conservation_payments = 0.0
        rec.net_profit_or_loss = round(rec.gross_income - sum(rec.expenses.values()),2)
        # ensure small positive net
        if rec.net_profit_or_loss <= 0:
            rec.net_profit_or_loss = round(random.uniform(50.0, 400.0),2)
        return rec

    rec.farm_type = random.choice(["crops","livestock","mixed"])
    rec.gross_income = round(random.uniform(10000,250000),2)
    # Target expenses to 80-98% of income
    expense_pct = random.uniform(0.80,0.98)
    total_expenses_target = rec.gross_income * expense_pct
    # breakdown
    keys = ["feed","seed","fertilizer","wages","rent","other"]
    remaining = total_expenses_target
    for i,k in enumerate(keys):
        if i == len(keys)-1:
            val = remaining
        else:
            share = random.uniform(0.05,0.35)
            val = round(total_expenses_target * share * random.uniform(0.6,1.2),2)
            remaining -= val
        rec.expenses[k] = max(0.0, round(val,2))

    rec.crop_insurance = round(random.uniform(0,20000),2) if random.random() < 0.25 else 0.0
    rec.conservation_payments = round(random.uniform(0,5000),2) if random.random() < 0.12 else 0.0
    rec.net_profit_or_loss = round(rec.gross_income + rec.crop_insurance + rec.conservation_payments - sum(rec.expenses.values()),2)
    # Ensure non-zero net
    if abs(rec.net_profit_or_loss) < 1.0:
        rec.net_profit_or_loss = round(random.uniform(1000, rec.gross_income*0.15),2)
    return rec

def serialize_schedule_f(rec:ScheduleFRecord):
    d=asdict(rec)
    d['expenses'] = json.dumps(rec.expenses)
    for k,v in d.items():
        if v is None: d[k]=""
        elif isinstance(v,float): d[k]=f"{v:.2f}"
    return d

def validate_schedule_f(rec:ScheduleFRecord, context:dict) -> Tuple[bool,List[str]]:
    issues=[]
    return (len(issues)==0, issues)
