from dataclasses import dataclass, asdict
import uuid
from typing import Dict
import random
from generators.prob_config import PROBS


@dataclass
class Form9465:
    id: str
    year: int
    balance_due: float
    requested_months: int
    monthly_payment: float
    accepted: bool
    notes: str


def compute_9465(year: int, context: dict) -> Form9465:
    balance = context.get('1040', {}).get('balance_due', 0.0)
    # If balance not set, small chance to create installment scenario
    if balance <= 0.0 and random.random() < PROBS.get('form_9465', {}).get('fabricate_installment_prob', 0.08):
        balance = round(random.uniform(200.0, 20000.0), 2)

    if balance <= 0.0:
        return Form9465(id=str(uuid.uuid4()), year=year, balance_due=0.0, requested_months=0, monthly_payment=0.0, accepted=False, notes='No installment needed')

    # Applicant requests 3-60 months
    months = random.choice([3,6,12,24,36,60])
    monthly = round(balance / months + random.uniform(0, 10.0), 2)
    # Simple acceptance rule: if monthly < 200 or months <= 36, accepted
    accepted = (monthly < 200.0) or (months <= 36)

    rec = Form9465(id=str(uuid.uuid4()), year=year, balance_due=round(balance,2), requested_months=months, monthly_payment=monthly, accepted=accepted, notes='Synthetic 9465')
    context.setdefault('installments', []).append(asdict(rec))
    # if accepted, reduce balance in context to zero (payments will be modeled later)
    if accepted:
        context.setdefault('1040', {})['balance_due'] = 0.0
    return rec


def serialize_9465(rec: Form9465) -> Dict:
    d = asdict(rec)
    d['balance_due'] = f"{rec.balance_due:.2f}"
    d['monthly_payment'] = f"{rec.monthly_payment:.2f}"
    d['accepted'] = 'Y' if rec.accepted else 'N'
    return d


def validate_9465(rec: Form9465, context: dict):
    errs = []
    if rec.balance_due < 0:
        errs.append('balance_due negative')
    if rec.requested_months < 0:
        errs.append('requested_months negative')
    return (len(errs) == 0, errs)
