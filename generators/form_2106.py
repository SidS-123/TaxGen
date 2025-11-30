from dataclasses import dataclass, asdict
from typing import Dict, List
import random
import uuid
from generators.prob_config import PROBS


@dataclass
class Form2106:
    id: str
    year: int
    unreimbursed_expenses: float
    mileage_deduction: float
    other_expenses: float
    total_deduction: float
    notes: str


def compute_2106(year: int, context: dict) -> Form2106:
    # Only some filers have employee business expenses (post-2017 limited)
    if context.get('person_meta', {}).get('employee', False) is False and random.random() > PROBS.get('form_2106', {}).get('non_employee_skip_prob', 0.6):
        return Form2106(id=str(uuid.uuid4()), year=year, unreimbursed_expenses=0.0, mileage_deduction=0.0, other_expenses=0.0, total_deduction=0.0, notes='No 2106')

    unreimbursed = round(random.uniform(200.0, 8000.0), 2) if random.random() < PROBS.get('form_2106', {}).get('unreimbursed_prob', 0.6) else 0.0
    mileage = round(random.uniform(0.0, 3000.0), 2) if random.random() < PROBS.get('form_2106', {}).get('mileage_prob', 0.5) else 0.0
    other = round(random.uniform(0.0, 2000.0), 2) if random.random() < PROBS.get('form_2106', {}).get('other_prob', 0.4) else 0.0
    total = round(unreimbursed + mileage + other, 2)

    rec = Form2106(id=str(uuid.uuid4()), year=year, unreimbursed_expenses=unreimbursed, mileage_deduction=mileage, other_expenses=other, total_deduction=total, notes='Synthetic 2106')
    context.setdefault('2106_records', []).append(asdict(rec))
    # For older code paths, add to schedule A misc (if present)
    context.setdefault('sched_a', {}).setdefault('misc_other', 0.0)
    context['sched_a']['misc_other'] += total
    return rec


def serialize_2106(rec: Form2106) -> Dict:
    d = asdict(rec)
    d['unreimbursed_expenses'] = f"{rec.unreimbursed_expenses:.2f}"
    d['mileage_deduction'] = f"{rec.mileage_deduction:.2f}"
    d['other_expenses'] = f"{rec.other_expenses:.2f}"
    d['total_deduction'] = f"{rec.total_deduction:.2f}"
    return d


def validate_2106(rec: Form2106, context: dict):
    errs = []
    if rec.total_deduction < 0:
        errs.append('total_deduction negative')
    return (len(errs) == 0, errs)
