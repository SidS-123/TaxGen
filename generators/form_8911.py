from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form8911:
    id: str
    year: int
    installation_cost: float
    credit_pct: float
    credit_amount: float
    notes: str


def compute_8911(year: int, context: dict) -> Form8911:
    home = context.get('home', {})
    # check several possible keys for charger installation cost
    cost = float(home.get('ev_charger_cost', 0.0) or home.get('ev_charger_installation', 0.0) or context.get('ev_charger_cost', 0.0) or 0.0)

    # Residential charger credit was 30% up to $1000 in prior years — simulate that
    pct = 0.30
    max_credit = float(context.get('policy', {}).get('ev_charger_credit_cap', 1000.0))

    credit = round(min(cost * pct, max_credit), 2)

    rec = Form8911(id=str(random.randint(1000000, 9999999)), year=year, installation_cost=round(cost,2), credit_pct=pct, credit_amount=credit, notes='Synthetic 8911')

    context.setdefault('credits', {}).setdefault('ev_charger_8911', []).append(asdict(rec))
    context.setdefault('1040', {}).setdefault('nonrefundable_credits', 0.0)
    context['1040']['nonrefundable_credits'] = round(context['1040']['nonrefundable_credits'] + credit, 2)

    return rec


def serialize_8911(rec: Form8911) -> Dict:
    d = asdict(rec)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


def validate_8911(rec: Form8911, context: dict):
    errs = []
    if rec.installation_cost < 0:
        errs.append('installation_cost negative')
    return (len(errs) == 0, errs)
