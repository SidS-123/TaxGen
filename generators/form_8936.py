from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form8936:
    id: str
    year: int
    vehicle_description: str
    vehicle_cost: float
    credit_amount: float
    notes: str


def compute_8936(year: int, context: dict) -> Form8936:
    vehicles = context.get('vehicles', []) or []
    # find first EV purchase in context
    ev = None
    for v in vehicles:
        if v.get('ev') or v.get('electric_vehicle'):
            ev = v
            break

    if not ev:
        # synthesize a small EV purchase
        ev = {'make_model': 'Generic EV', 'price': 30000.0}

    price = float(ev.get('price') or ev.get('vehicle_cost') or 30000.0)
    desc = ev.get('make_model') or ev.get('model') or 'Electric Vehicle'

    # Simplified rule: full credit 7500 if price <= 60000, else reduced
    if price <= 60000.0:
        credit = 7500.0
    else:
        credit = 3750.0

    rec = Form8936(id=str(random.randint(1000000, 9999999)), year=year, vehicle_description=desc, vehicle_cost=round(price,2), credit_amount=round(credit,2), notes='Synthetic 8936')

    context.setdefault('credits', {}).setdefault('ev_8936', []).append(asdict(rec))
    context.setdefault('1040', {}).setdefault('nonrefundable_credits', 0.0)
    context['1040']['nonrefundable_credits'] = round(context['1040']['nonrefundable_credits'] + credit, 2)

    return rec


def serialize_8936(rec: Form8936) -> Dict:
    d = asdict(rec)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


def validate_8936(rec: Form8936, context: dict):
    errs = []
    if rec.vehicle_cost < 0:
        errs.append('vehicle_cost negative')
    return (len(errs) == 0, errs)
