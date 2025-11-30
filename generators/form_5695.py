from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form5695:
    id: str
    year: int
    solar_cost: float
    fuel_cell_cost: float
    credit_pct_solar: float
    credit_amount: float
    carryover: float
    notes: str


def compute_5695(year: int, context: dict) -> Form5695:
    home = context.get('home', {})
    solar = float(home.get('solar_cost', 0.0) or 0.0)
    fuel_cell = float(home.get('fuel_cell_cost', 0.0) or 0.0)

    # Simulated credit rates (modern historic rates vary) — use 26% for solar
    pct_solar = 0.26
    pct_fuel = 0.3

    solar_credit = round(solar * pct_solar, 2)
    fuel_credit = round(fuel_cell * pct_fuel, 2)

    total_credit = solar_credit + fuel_credit

    # Apply an annual maximum for immediate credit (simulate a cap)
    annual_cap = float(context.get('policy', {}).get('energy_credit_cap', 2000.0))
    claimed = min(total_credit, annual_cap)
    carry = round(max(0.0, total_credit - claimed), 2)

    rec = Form5695(id=str(random.randint(1000000, 9999999)), year=year, solar_cost=round(solar,2), fuel_cell_cost=round(fuel_cell,2), credit_pct_solar=pct_solar, credit_amount=claimed, carryover=carry, notes='Synthetic 5695')

    context.setdefault('credits', {}).setdefault('energy_5695', []).append(asdict(rec))
    context.setdefault('1040', {}).setdefault('nonrefundable_credits', 0.0)
    context['1040']['nonrefundable_credits'] = round(context['1040']['nonrefundable_credits'] + claimed, 2)

    # store carryover for later
    context.setdefault('credits', {}).setdefault('energy_5695_carryovers', []).append({'year': year, 'carryover': carry})

    return rec


def serialize_5695(rec: Form5695) -> Dict:
    d = asdict(rec)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


def validate_5695(rec: Form5695, context: dict):
    errs = []
    if rec.solar_cost < 0:
        errs.append('solar_cost negative')
    return (len(errs) == 0, errs)
