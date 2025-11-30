from dataclasses import dataclass, asdict
import uuid
from typing import Dict
import random
from generators.prob_config import PROBS


@dataclass
class Form843:
    id: str
    year: int
    claim_amount: float
    claim_type: str
    result: str
    notes: str


def compute_843(year: int, context: dict) -> Form843:
    # Simulate refund/abatement claims (e.g., refund for tax paid in error)
    # Trigger only when there's some tax paid
    tax_paid = context.get('1040', {}).get('tax_payments', 0.0)
    if tax_paid <= 0.0 and random.random() < PROBS.get('form_843', {}).get('fabricate_tax_paid_prob', 0.10):
        tax_paid = round(random.uniform(50.0, 5000.0), 2)

    if tax_paid <= 0.0:
        return Form843(id=str(uuid.uuid4()), year=year, claim_amount=0.0, claim_type='', result='No Claim', notes='No 843')

    claim = round(random.uniform(0.1, 0.9) * tax_paid, 2)
    ctype = random.choice(['Erroneous Levy', 'Penalty Abatement', 'Other Refund'])
    # Simple resolution logic
    resolved = random.choice(['Approved', 'Denied', 'Partial'])

    rec = Form843(id=str(uuid.uuid4()), year=year, claim_amount=claim, claim_type=ctype, result=resolved, notes='Synthetic 843')
    context.setdefault('refund_claims', []).append(asdict(rec))
    if resolved == 'Approved' or resolved == 'Partial':
        # apply partial/approved amounts to 1040 refund if possible
        applied = claim if resolved == 'Approved' else round(claim * 0.5, 2)
        context.setdefault('1040', {}).setdefault('refund', 0.0)
        context['1040']['refund'] += applied

    return rec


def serialize_843(rec: Form843) -> Dict:
    d = asdict(rec)
    d['claim_amount'] = f"{rec.claim_amount:.2f}"
    return d


def validate_843(rec: Form843, context: dict):
    errs = []
    if rec.claim_amount < 0:
        errs.append('claim_amount negative')
    return (len(errs) == 0, errs)
