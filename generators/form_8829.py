from dataclasses import dataclass, asdict, field
from typing import Dict
import random

@dataclass
class Form8829Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    total_home_sqft: float = 0.0
    office_sqft: float = 0.0
    business_use_percentage: float = 0.0
    direct_expenses: float = 0.0
    indirect_expenses: float = 0.0
    allowable_expenses_before_limit: float = 0.0
    limit_based_on_income: float = 0.0
    carryover_unallowed: float = 0.0
    depreciation_allowed: float = 0.0


def compute_8829(year: int, context: Dict) -> Form8829Record:
    rec = Form8829Record()
    rec.year = year
    # Determine trigger: Schedule C existence
    sched_c = context.get('sched_c') or {}
    gross_income = 0.0
    if isinstance(sched_c, list) and sched_c:
        gross_income = float(sched_c[0].get('gross_income', 0.0) if isinstance(sched_c[0], dict) else getattr(sched_c[0], 'gross_income', 0.0) or 0.0)
    elif isinstance(sched_c, dict):
        gross_income = float(sched_c.get('gross_income', 0.0))

    # Probability: home office affects ~20-25% per guideline, but final sparsity rules require >=0.40.
    P_HOME_OFFICE = max(0.22, 0.40)
    if not gross_income or random.random() > P_HOME_OFFICE:
        return rec

    b = context.get('business', {})
    rec.total_home_sqft = float(b.get('sqft_total') or random.randint(800, 4000))
    # office sqft from context or choose 5-20% of home
    rec.office_sqft = float(b.get('sqft_office') or max(50.0, round(rec.total_home_sqft * random.uniform(0.05, 0.20), 2)))
    rec.business_use_percentage = round(rec.office_sqft / max(1.0, rec.total_home_sqft), 4)

    # Direct expenses should be non-zero
    rec.direct_expenses = float(b.get('direct_expenses') or round(random.uniform(200.0, 8000.0), 2))

    # Indirect expenses: proportional share of home costs
    mortgage = float(b.get('mortgage_interest', 0.0) or 0.0)
    utilities = float(b.get('utilities', 0.0) or 0.0)
    repairs = float(b.get('repairs', 0.0) or 0.0)
    insurance = float(b.get('insurance', 0.0) or 0.0)
    rent = float(b.get('rent', 0.0) or 0.0)
    base_indirect = mortgage + utilities + repairs + insurance + rent
    rec.indirect_expenses = round(rec.business_use_percentage * base_indirect, 2)

    rec.allowable_expenses_before_limit = round(rec.direct_expenses + rec.indirect_expenses, 2)

    # Limit based on business income: conservative rule - cannot exceed gross income from the activity
    rec.limit_based_on_income = round(max(0.0, gross_income * rec.business_use_percentage), 2)
    rec.carryover_unallowed = round(max(0.0, rec.allowable_expenses_before_limit - rec.limit_based_on_income), 2)

    # Depreciation: 2-4% of home office basis; basis approximate as office_sqft/total_home_sqft * (home_value)
    home_value = float(b.get('home_value', rec.total_home_sqft * 150.0))
    basis = rec.business_use_percentage * home_value
    dep_rate = random.uniform(0.02, 0.04)
    rec.depreciation_allowed = round(basis * dep_rate, 2)

    # Write back to context
    context.setdefault('adjustments', {})
    context['adjustments']['home_office_deduction'] = rec.allowable_expenses_before_limit - rec.carryover_unallowed
    context.setdefault('carryovers', {})
    context['carryovers']['8829'] = rec.carryover_unallowed

    return rec


def serialize_8829(rec: Form8829Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_8829(rec: Form8829Record):
    issues = []
    try:
        if rec.office_sqft > rec.total_home_sqft:
            issues.append('office_sqft_gt_total')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
