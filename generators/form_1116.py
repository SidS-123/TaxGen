from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form1116:
    id: str
    year: int
    passive_category_income: float
    general_category_income: float
    foreign_taxes_paid: float
    carryback: float
    carryforward: float
    credit_allowed: float
    notes: str


def compute_1116(year: int, context: dict) -> Form1116:
    # Determine whether to generate a Form 1116 (10-15% of filers with foreign income)
    has_foreign = False
    if context.get('foreign'):
        has_foreign = True
    else:
        # small random chance
        has_foreign = random.random() < 0.12

    if not has_foreign:
        # return an empty placeholder
        rec = Form1116(id=str(random.randint(1000000, 9999999)), year=year, passive_category_income=0.0, general_category_income=0.0, foreign_taxes_paid=0.0, carryback=0.0, carryforward=0.0, credit_allowed=0.0, notes='No foreign income')
        return rec

    # Attempt to source foreign income from context (Form 2555 values or explicit fields)
    foreign = context.get('foreign', {})
    wages = 0.0
    if isinstance(foreign, dict):
        f2555 = foreign.get('2555') or {}
        wages = float(f2555.get('foreign_wages', 0.0) or 0.0)
        # also accept an explicit foreign_income key
        wages = max(wages, float(foreign.get('foreign_income', 0.0) or 0.0))

    # also check common contexts for foreign dividends
    divs = 0.0
    for d in context.get('1099_divs', []) or []:
        if d.get('foreign_tax_paid') or d.get('foreign_country'):
            divs += float(d.get('amount', 0.0) or 0.0)

    total_foreign_income = round(max(0.0, wages + divs), 2)

    if total_foreign_income <= 0.0:
        # minimal synthetic foreign income
        total_foreign_income = round(random.uniform(2000.0, 50000.0), 2)

    # Compute foreign taxes paid (if provided in context, prefer that)
    foreign_taxes_paid = float(foreign.get('taxes_paid', 0.0) or 0.0)
    if not foreign_taxes_paid:
        foreign_taxes_paid = round(total_foreign_income * random.uniform(0.01, 0.15), 2)

    # Simple allocation between passive and general categories
    passive_share = random.choice([0.0, 0.2, 0.5])
    passive_income = round(total_foreign_income * passive_share, 2)
    general_income = round(total_foreign_income - passive_income, 2)

    # Credit allowed can't exceed foreign_taxes_paid; also apply a rough limitation relative to US tax exposure
    # For simulation, assume some portion of foreign taxes are allowable
    credit_allowed = round(min(foreign_taxes_paid, total_foreign_income * 0.15), 2)

    # carryback/forward simulation
    carryback = 0.0
    carryforward = round(max(0.0, foreign_taxes_paid - credit_allowed), 2)

    rec = Form1116(id=str(random.randint(1000000, 9999999)), year=year, passive_category_income=passive_income, general_category_income=general_income, foreign_taxes_paid=foreign_taxes_paid, carryback=carryback, carryforward=carryforward, credit_allowed=credit_allowed, notes='Synthetic 1116')

    # Write into context: add to credits and to 1040 nonrefundable credits (Schedule 3)
    context.setdefault('credits', {}).setdefault('foreign', []).append(asdict(rec))
    context.setdefault('1040', {}).setdefault('nonrefundable_credits', 0.0)
    context['1040']['nonrefundable_credits'] = round(context['1040']['nonrefundable_credits'] + credit_allowed, 2)

    return rec


def serialize_1116(rec: Form1116) -> Dict:
    d = asdict(rec)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


def validate_1116(rec: Form1116, context: dict):
    errs = []
    if rec.foreign_taxes_paid < 0:
        errs.append('foreign_taxes_paid negative')
    if rec.credit_allowed < 0:
        errs.append('credit_allowed negative')
    return (len(errs) == 0, errs)
