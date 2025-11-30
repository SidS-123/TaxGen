from dataclasses import dataclass, asdict, field
from typing import Dict
import random

@dataclass
class Form3468Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    solar_credit: float = 0.0
    rehabilitation_credit: float = 0.0
    advanced_energy_credit: float = 0.0
    energy_property_basis: float = 0.0
    limitation_amount: float = 0.0
    credit_allowed: float = 0.0


def compute_3468(year: int, context: Dict) -> Form3468Record:
    rec = Form3468Record()
    rec.year = year
    b = context.get('business', {})
    solar = float(b.get('solar_investment', 0.0) or 0.0)
    fuel = float(b.get('fuel_cells', 0.0) or 0.0)
    renew = float(b.get('renewable_energy', 0.0) or 0.0)
    ev = float(b.get('ev_charging', 0.0) or 0.0)

    if not any([solar, fuel, renew, ev]):
        return rec

    rec.energy_property_basis = round(solar + fuel + renew + ev, 2)
    rec.solar_credit = round(solar * 0.30, 2) if solar else 0.0
    rec.advanced_energy_credit = round((fuel + renew) * 0.20, 2) if (fuel or renew) else 0.0
    # EV charging 6-30% depending on location; approximate 10% if present
    rec.rehabilitation_credit = round(ev * random.uniform(0.06, 0.30), 2) if ev else 0.0

    rec.credit_allowed = round(rec.solar_credit + rec.advanced_energy_credit + rec.rehabilitation_credit, 2)
    rec.limitation_amount = round(min(rec.credit_allowed, (context.get('person_meta', {}).get('agi', 50000) * 0.1)), 2)

    # tie into Form 3800 via context
    context.setdefault('credits', {})
    context['credits']['energy_business'] = rec.credit_allowed
    context.setdefault('carryovers', {})
    context['carryovers']['3468'] = max(0.0, rec.credit_allowed - rec.limitation_amount)

    return rec


def serialize_3468(rec: Form3468Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_3468(rec: Form3468Record):
    issues = []
    try:
        if rec.credit_allowed < 0:
            issues.append('credit_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
