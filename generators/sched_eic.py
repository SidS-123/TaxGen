# generators/sched_eic.py
from dataclasses import dataclass, field, asdict
import random
from typing import Tuple, List
from generators.common import EIC_TABLE_BY_YEAR, INVESTMENT_INCOME_LIMIT_BY_YEAR

@dataclass
class ScheduleEICRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    num_qualifying_children:int = 0
    earned_income: float = 0.0
    investment_income: float = 0.0
    credit_amount: float = 0.0

def compute_schedule_eic(year:int, context:dict, strict_mode:bool=False, allow_state:bool=True) -> ScheduleEICRecord:
    rec = ScheduleEICRecord()
    rec.year = year
    meta = context.get("person_meta", {})
    # assume dependents list contains qualifying children entries (caller responsible for ages)
    rec.num_qualifying_children = len(meta.get("dependents", []))
    # earned income from W-2 + Schedule C
    rec.earned_income = round(sum(getattr(w,"box1_wages",0.0) for w in context.get("w2s", [])) + sum(getattr(c,"net_profit_or_loss",0.0) for c in context.get("sched_c_list",[])),2)
    # simple investment income approximation: interest + dividends + net capital gain
    int_income = sum(getattr(i,"box1_interest",0.0) + getattr(i,"box8_tax_exempt_interest",0.0) for i in context.get("1099_int",[]))
    div_income = sum(getattr(d,"box1_dividends",0.0) + getattr(d,"box2a_total_capital_gain_distributions",0.0) for d in context.get("1099_divs",[]))
    capg = sum(max(0.0, getattr(b,"box1d_proceeds",0.0) - getattr(b,"box1e_cost_basis",0.0)) for b in context.get("1099_b",[]))
    rec.investment_income = round(int_income + div_income + capg,2)

    # disqualify if investment income exceeds the annual limit (default to 11000)
    inv_limit = INVESTMENT_INCOME_LIMIT_BY_YEAR.get(year, 11000)
    if rec.investment_income > inv_limit:
        rec.credit_amount = 0.0
        return rec

    # simplified parameters by number of qualifying children
    capped_children = min(rec.num_qualifying_children, 3)
    max_credit_map = {0: 600.0, 1: 3720.0, 2: 6165.0, 3: 6935.0}
    phasein_rate_map = {0: 0.0765, 1: 0.34, 2: 0.4, 3: 0.45}
    phaseout_start_map = {0: 9000.0, 1: 20000.0, 2: 20000.0, 3: 20000.0}
    phaseout_rate_map = {0: 0.0765, 1: 0.1598, 2: 0.2106, 3: 0.2106}

    max_credit = max_credit_map.get(capped_children, max_credit_map[3])
    phasein_rate = phasein_rate_map.get(capped_children, phasein_rate_map[3])
    phaseout_start = phaseout_start_map.get(capped_children, phaseout_start_map[3])
    phaseout_rate = phaseout_rate_map.get(capped_children, phaseout_rate_map[3])

    # phase-in: credit is the lesser of phase-in amount or maximum credit
    initial_credit = min(max_credit, round(rec.earned_income * phasein_rate,2))

    # reduce by phaseout based on AGI (use earned_income as AGI proxy if agi not provided)
    agi = context.get('agi', rec.earned_income)
    reduction = 0.0
    if agi > phaseout_start:
        reduction = round((agi - phaseout_start) * phaseout_rate,2)

    calculated = max(0.0, initial_credit - reduction)
    rec.credit_amount = round(calculated,2)
    return rec

def serialize_schedule_eic(rec:ScheduleEICRecord):
    d=asdict(rec)
    for k,v in d.items():
        if v is None: d[k]=""
        elif isinstance(v,float): d[k]=f"{v:.2f}"
    return d

def validate_schedule_eic(rec:ScheduleEICRecord, context:dict) -> Tuple[bool,List[str]]:
    return (True, [])
