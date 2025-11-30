from dataclasses import dataclass, asdict, field
from typing import Dict
import random

@dataclass
class Form8582Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    passive_income_total: float = 0.0
    passive_losses_total: float = 0.0
    allowed_losses: float = 0.0
    disallowed_losses: float = 0.0
    carryforward_to_next_year: float = 0.0
    special_allowance_real_estate: float = 0.0
    phaseout_amount: float = 0.0


def compute_8582(year: int, context: Dict) -> Form8582Record:
    rec = Form8582Record()
    rec.year = year
    sched_e = context.get('sched_e', {})
    rental_income = float(sched_e.get('rental_income', 0.0) if isinstance(sched_e, dict) else 0.0)
    rental_losses = float(sched_e.get('rental_losses', 0.0) if isinstance(sched_e, dict) else 0.0)
    agi = float(context.get('person_meta', {}).get('agi', context.get('agi', 0.0)) or 0.0)

    if rental_income == 0.0 and rental_losses == 0.0:
        return rec

    rec.passive_income_total = rental_income
    rec.passive_losses_total = abs(rental_losses)

    # Real estate professional allows full losses
    if context.get('sched_e', {}).get('real_estate_professional'):
        rec.allowed_losses = rec.passive_losses_total
        rec.disallowed_losses = 0.0
    else:
        # If AGI < 100k allow larger loss; otherwise limited
        if agi < 100000:
            rec.allowed_losses = round(min(rec.passive_losses_total, random.uniform(5000.0, 25000.0)), 2)
        else:
            # phaseout: allow max 2% of AGI up to passive_losses_total
            rec.allowed_losses = round(min(rec.passive_losses_total, agi * 0.02), 2)
        rec.disallowed_losses = round(max(0.0, rec.passive_losses_total - rec.allowed_losses), 2)

    rec.carryforward_to_next_year = rec.disallowed_losses
    rec.special_allowance_real_estate = round(rec.allowed_losses if context.get('sched_e', {}).get('real_estate_professional') else 0.0, 2)
    rec.phaseout_amount = round(max(0.0, max(0.0, agi - 100000)), 2)

    context.setdefault('sched_e', {})
    context['sched_e']['allowed_passive_losses'] = rec.allowed_losses
    context.setdefault('carryovers', {})
    context['carryovers']['8582'] = rec.carryforward_to_next_year

    return rec


def serialize_8582(rec: Form8582Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_8582(rec: Form8582Record):
    issues = []
    try:
        if rec.allowed_losses < 0:
            issues.append('allowed_losses_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
