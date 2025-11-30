from dataclasses import dataclass, asdict
import uuid
from typing import Dict
import random
from generators.prob_config import PROBS


@dataclass
class Form4852:
    id: str
    year: int
    employer_name: str
    estimated_wages: float
    estimated_withheld: float
    reason: str
    notes: str


def compute_4852(year: int, context: dict) -> Form4852:
    # If W-2s missing and person reported wages, simulate substitute
    wages = context.get('1040', {}).get('wages', None)
    if wages is None:
        # small chance to fabricate wages (increase to reduce sparsity)
        if random.random() < PROBS.get('form_4852', {}).get('fabricate_wages_prob', 0.15):
            wages = round(random.uniform(1000.0, 80000.0), 2)
        else:
            return Form4852(id=str(uuid.uuid4()), year=year, employer_name='', estimated_wages=0.0, estimated_withheld=0.0, reason='No W-2 needed', notes='No 4852')

    # Simulate employer info
    employer = context.get('employer', {}).get('name', f'Employer {random.randint(1,99)}')
    withheld = round(wages * random.uniform(0.05, 0.25), 2)
    reason = 'Employer did not provide W-2' if random.random() < 0.8 else 'W-2 lost'

    rec = Form4852(id=str(uuid.uuid4()), year=year, employer_name=employer, estimated_wages=round(wages,2), estimated_withheld=withheld, reason=reason, notes='Synthetic 4852')
    context.setdefault('w2s', []).append(asdict(rec))
    # reflect in 1040 if not set
    context.setdefault('1040', {}).setdefault('wages', rec.estimated_wages)
    context.setdefault('1040', {}).setdefault('tax_withheld', 0.0)
    context['1040']['tax_withheld'] += rec.estimated_withheld
    return rec


def serialize_4852(rec: Form4852) -> Dict:
    d = asdict(rec)
    d['estimated_wages'] = f"{rec.estimated_wages:.2f}"
    d['estimated_withheld'] = f"{rec.estimated_withheld:.2f}"
    return d


def validate_4852(rec: Form4852, context: dict):
    errs = []
    if rec.estimated_wages < 0:
        errs.append('estimated_wages negative')
    if rec.estimated_withheld < 0:
        errs.append('estimated_withheld negative')
    return (len(errs) == 0, errs)
