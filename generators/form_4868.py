from dataclasses import dataclass, asdict
import uuid
from typing import Dict
import random
from generators.prob_config import PROBS


@dataclass
class Form4868:
    id: str
    year: int
    extension_requested: bool
    estimated_tax_due: float
    payment_made: float
    notes: str


def compute_4868(year: int, context: dict) -> Form4868:
    # If taxpayer owes tax and misses April deadline, they may request extension
    tax_due = context.get('1040', {}).get('tax_due', 0.0)
    # small chance to request extension even with small tax due (increase frequency)
    if tax_due <= 0.0 and random.random() < PROBS.get('form_4868', {}).get('fabricate_extension_prob', 0.10):
        tax_due = round(random.uniform(50.0, 2000.0), 2)

    if tax_due <= 0.0:
        return Form4868(id=str(uuid.uuid4()), year=year, extension_requested=False, estimated_tax_due=0.0, payment_made=0.0, notes='No extension needed')

    # Simulate payment towards estimated tax due
    payment = round(tax_due * random.uniform(0.0, 1.0), 2)
    rec = Form4868(id=str(uuid.uuid4()), year=year, extension_requested=True, estimated_tax_due=round(tax_due,2), payment_made=payment, notes='Synthetic 4868')

    context.setdefault('extensions', []).append(asdict(rec))
    # reflect payments in 1040 tax payments
    context.setdefault('1040', {}).setdefault('tax_payments', 0.0)
    context['1040']['tax_payments'] += payment
    return rec


def serialize_4868(rec: Form4868) -> Dict:
    d = asdict(rec)
    d['estimated_tax_due'] = f"{rec.estimated_tax_due:.2f}"
    d['payment_made'] = f"{rec.payment_made:.2f}"
    d['extension_requested'] = 'Y' if rec.extension_requested else 'N'
    return d


def validate_4868(rec: Form4868, context: dict):
    errs = []
    if rec.estimated_tax_due < 0:
        errs.append('estimated_tax_due negative')
    if rec.payment_made < 0:
        errs.append('payment_made negative')
    return (len(errs) == 0, errs)
