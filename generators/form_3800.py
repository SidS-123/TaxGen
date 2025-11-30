from dataclasses import dataclass, asdict, field
from typing import Dict
import random

@dataclass
class Form3800Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    general_business_credit_before_limitation: float = 0.0
    carryforward_credit_used: float = 0.0
    carryforward_remaining: float = 0.0
    credit_allowed: float = 0.0
    credit_limit_based_on_tax: float = 0.0


def compute_3800(year: int, context: Dict) -> Form3800Record:
    rec = Form3800Record()
    rec.year = year
    # Trigger: business owner presence
    is_business = bool(context.get('sched_c') or context.get('business'))
    P_BUSINESS_OWNER = 0.45
    if not is_business or random.random() > P_BUSINESS_OWNER:
        return rec

    b = context.get('business', {})
    # Startup credit
    startup = float(b.get('startup_expenses', 0.0) or random.choice([0.0, random.uniform(2000.0, 5000.0)]))
    energy = float(b.get('energy_investments', 0.0) or 0.0)
    research = float(b.get('research_expenses', 0.0) or 0.0)
    rehab = float(b.get('rehabilitation', 0.0) or 0.0)

    credit_startup = round(startup if startup else 0.0, 2)
    credit_energy = round(min(10000.0, energy * 0.2) if energy else 0.0, 2)
    credit_research = round(research * random.uniform(0.06, 0.20) if research else 0.0, 2)
    credit_rehab = round(rehab * 0.05 if rehab else 0.0, 2)

    rec.general_business_credit_before_limitation = round(credit_startup + credit_energy + credit_research + credit_rehab, 2)

    # Apply simple tax-based limitation
    taxable = float(context.get('person_meta', {}).get('agi', context.get('agi', 50000)))
    rec.credit_limit_based_on_tax = round(min(rec.general_business_credit_before_limitation, taxable * 0.10), 2)
    rec.credit_allowed = rec.credit_limit_based_on_tax
    rec.carryforward_remaining = round(max(0.0, rec.general_business_credit_before_limitation - rec.credit_allowed), 2)
    rec.carryforward_credit_used = round(rec.general_business_credit_before_limitation - rec.carryforward_remaining, 2)

    # write back
    context.setdefault('credits', {})
    context['credits']['general_business_credit'] = rec.credit_allowed
    context.setdefault('carryovers', {})
    context['carryovers']['3800'] = rec.carryforward_remaining

    return rec


def serialize_3800(rec: Form3800Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_3800(rec: Form3800Record):
    issues = []
    try:
        if rec.general_business_credit_before_limitation < 0:
            issues.append('credit_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
