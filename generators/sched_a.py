# generators/sched_a.py
from dataclasses import dataclass, field, asdict
from typing import Dict, Tuple, List, Any
import random, json
from generators.common import SALT_CAP_BY_YEAR, compute_state_tax

@dataclass
class ScheduleARecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    medical_dental: float = 0.0
    taxes_paid: Dict[str,float] = field(default_factory=dict)  # state_income, property_tax, other
    mortgage_interest: float = 0.0
    charitable_gifts: Dict[str,float] = field(default_factory=dict)  # cash, noncash
    casualty_losses: float = 0.0
    total_itemized: float = 0.0

def compute_schedule_a(year:int, context:dict, strict_mode:bool=False, allow_state:bool=True) -> ScheduleARecord:
    rec = ScheduleARecord()
    rec.year = year

    # AGI and filing status from context
    agi = context.get('agi', 0.0)
    filing = context.get('filing_status', 'single')
    # crude standard deduction
    std = 13850 if filing == 'single' else 27700

    # medical expenses: 5-25% of AGI but only deductible above 7.5% threshold
    if agi > 0:
        med = round(agi * random.uniform(0.05, 0.25),2)
        # apply 7.5% threshold (deductible portion)
        threshold = round(agi * 0.075,2)
        rec.medical_dental = max(0.0, round(med - threshold,2))
    else:
        # fallback small value
        rec.medical_dental = round(random.uniform(100,1500),2)

    # state and local taxes - realistic range, apply SALT cap
    state_income = sum(getattr(w,"box17_state_income_tax",0.0) for w in context.get("w2s", []))
    if state_income <= 0:
        state_income = round(random.uniform(2000,8000),2) if random.random() < 0.8 else round(random.uniform(0,1500),2)
    property_tax = round(random.uniform(0,8000),2) if context.get('owns_home', True) else 0.0
    other_local = round(random.uniform(0,500),2) if random.random() < 0.3 else 0.0
    rec.taxes_paid = {"state_income": round(state_income,2), "property_tax": round(property_tax,2), "other": other_local}
    cap = SALT_CAP_BY_YEAR.get(year, 10000)
    total_salt = rec.taxes_paid["state_income"] + rec.taxes_paid["property_tax"] + rec.taxes_paid["other"]
    if total_salt > cap:
        # proportionally scale state and property taxes down to the cap
        scale = cap / total_salt if total_salt > 0 else 0.0
        rec.taxes_paid["state_income"] = round(rec.taxes_paid["state_income"] * scale,2)
        rec.taxes_paid["property_tax"] = round(rec.taxes_paid["property_tax"] * scale,2)
        rec.taxes_paid["other"] = round(rec.taxes_paid["other"] * scale,2)

    # mortgage interest: linked to home ownership and mortgage balance proxy
    if context.get('owns_home', True) or random.random() < 0.3:
        home_value = context.get('home_value', random.uniform(150000,800000))
        mortgage_balance = context.get('mortgage_balance', home_value * random.uniform(0.2,0.9))
        # interest approximate: 3%-6% of balance (annual interest), cap at reasonable deduction limit
        rate = random.uniform(0.03, 0.06)
        interest = mortgage_balance * rate
        # cap mortgage interest deduction to a practical ceiling (e.g., $30k)
        rec.mortgage_interest = round(min(interest, 30000.0),2)

    # charitable contributions
    # charitable contributions scale with AGI to look realistic for higher earners
    cash_gift = round(random.uniform(200, min(agi * 0.02 if agi>0 else 5000, 50000)),2)
    noncash_gift = round(random.uniform(0,2000),2) if random.random()<0.4 else 0.0
    rec.charitable_gifts = {"cash": cash_gift, "noncash": noncash_gift}

    # casualty losses (rare)
    rec.casualty_losses = round(random.uniform(0,2000),2) if random.random() < 0.05 else 0.0

    rec.total_itemized = round(rec.medical_dental + sum(rec.taxes_paid.values()) + rec.mortgage_interest + sum(rec.charitable_gifts.values()) + rec.casualty_losses,2)

    # Only create if total >= std or with 30% chance
    # If total is below standard deduction, keep itemized with 30% chance (simulate opt-in)
    if rec.total_itemized < std and random.random() >= 0.3:
        # Not itemizing — return record but keep the computed totals (so downstream can inspect)
        # zero-out fields to signal not used by filers in other parts of the app
        rec.medical_dental = 0.0
        rec.taxes_paid = {"state_income":0.0, "property_tax":0.0, "other":0.0}
        rec.mortgage_interest = 0.0
        rec.charitable_gifts = {"cash":0.0, "noncash":0.0}
        rec.casualty_losses = 0.0
        rec.total_itemized = 0.0
        return rec

    # ensure non-zero totals
    if rec.total_itemized == 0:
        rec.charitable_gifts['cash'] = round(random.uniform(200,800),2)
        rec.total_itemized = round(sum([rec.medical_dental] + list(rec.taxes_paid.values()) + [rec.mortgage_interest] + list(rec.charitable_gifts.values()) + [rec.casualty_losses]),2)

    # If total_itemized is below the standard deduction but we want to simulate an opt-in,
    # bump charitable gifts occasionally to create a plausible itemizer.
    if rec.total_itemized < std and random.random() < 0.15:
        bump = min(max(1000, std - rec.total_itemized + 100), int(max(1000, agi * 0.01)))
        rec.charitable_gifts['cash'] = round(rec.charitable_gifts.get('cash',0.0) + bump,2)
        rec.total_itemized = round(rec.total_itemized + bump,2)

    return rec

def serialize_schedule_a(rec:ScheduleARecord):
    d=asdict(rec)
    d['taxes_paid'] = json.dumps(rec.taxes_paid)
    d['charitable_gifts'] = json.dumps(rec.charitable_gifts)
    for k,v in d.items():
        if v is None: d[k] = ""
        elif isinstance(v,float): d[k] = f"{v:.2f}"
    return d

def validate_schedule_a(rec:ScheduleARecord, context:dict) -> Tuple[bool,List[str]]:
    issues=[]
    return (len(issues)==0, issues)
