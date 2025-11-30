# generators/sched_d.py
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Tuple
import random, json

@dataclass
class SaleLine:
    description: str
    date_acquired: str
    date_sold: str
    proceeds: float
    cost_basis: float
    gain_loss: float
    short_term: bool

@dataclass
class ScheduleDRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    short_term_sales: List[Dict] = field(default_factory=list)
    long_term_sales: List[Dict] = field(default_factory=list)
    total_short_term: float = 0.0
    total_long_term: float = 0.0
    net_gain_loss: float = 0.0

def compute_schedule_d(year:int, context:dict, strict_mode:bool=False, allow_state:bool=True) -> ScheduleDRecord:
    rec = ScheduleDRecord()
    rec.year = year
    # gather 1099-B trades
    trades = context.get("1099_b", [])
    for t in trades:
        desc = getattr(t, "box1a_description", "Security")
        proceeds = getattr(t, "box1d_proceeds", 0.0)
        basis = getattr(t, "box1e_cost_basis", 0.0)
        short = getattr(t, "box2a_gain_loss_type"," ").lower().startswith("short")
        gain = round(proceeds - basis, 2)
        entry = {"description": desc, "date_acquired": getattr(t,"box1b_date_acquired",""), "date_sold": getattr(t,"box1c_date_sold",""), "proceeds": round(proceeds,2), "cost_basis": round(basis,2), "gain_loss": gain}
        if short:
            rec.short_term_sales.append(entry)
            rec.total_short_term += gain
        else:
            rec.long_term_sales.append(entry)
            rec.total_long_term += gain

    # If insufficient trades, generate synthetic capital sales to ensure realistic non-zero samples
    existing = len(rec.short_term_sales) + len(rec.long_term_sales)
    if existing < 2:
        n = random.randint(2, min(15, 2 + random.randint(0,13)))
        for _ in range(n):
            # generate proceeds from small to large scale
            proceeds = round(random.uniform(200.0, 200000.0),2)
            # basis between 20% and 98% of proceeds
            basis = round(proceeds * random.uniform(0.2,0.98),2)
            # short-term if held < 1 year: 35% chance
            short = random.random() < 0.35
            gain = round(proceeds - basis,2)
            entry = {"description":"Synthetic sale","date_acquired":"2019-06-01" if not short else "2023-06-01","date_sold":"2024-08-15","proceeds":proceeds,"cost_basis":basis,"gain_loss":gain}
            if short:
                rec.short_term_sales.append(entry)
                rec.total_short_term += gain
            else:
                rec.long_term_sales.append(entry)
                rec.total_long_term += gain

    rec.total_short_term = round(rec.total_short_term,2)
    rec.total_long_term = round(rec.total_long_term,2)
    rec.net_gain_loss = round(rec.total_short_term + rec.total_long_term,2)
    return rec

def serialize_schedule_d(rec:ScheduleDRecord):
    d=asdict(rec)
    d['short_term_sales'] = json.dumps(rec.short_term_sales)
    d['long_term_sales'] = json.dumps(rec.long_term_sales)
    for k,v in d.items():
        if v is None: d[k]=""
        elif isinstance(v,float): d[k]=f"{v:.2f}"
    return d

def validate_schedule_d(rec:ScheduleDRecord, context:dict) -> Tuple[bool,List[str]]:
    issues=[]
    return (len(issues)==0, issues)
