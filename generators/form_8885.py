from dataclasses import dataclass, asdict
import random
import uuid
from generators.prob_config import PROBS


@dataclass
class Form8885:
    id: str
    year: int
    eligible: bool
    credit_amount: float
    notes: str


def compute_8885(year: int, context: dict) -> Form8885:
    # Simplified Health Coverage Tax Credit (HCTC) simulation
    # Many filers aren't eligible; eligibility here is randomized but
    # made a bit more likely if certain flags exist in context.
    eligible_flag = False
    if context.get('person_meta', {}).get('retiree', False):
        eligible_flag = random.random() < PROBS.get('form_8885', {}).get('retiree_prob', 0.5)
    else:
        eligible_flag = random.random() < PROBS.get('form_8885', {}).get('non_retiree_prob', 0.12)

    if not eligible_flag:
        rec = Form8885(id=str(uuid.uuid4()), year=year, eligible=False, credit_amount=0.0, notes='Not eligible')
        context.setdefault('credits', {}).setdefault('hctc', []).append(asdict(rec))
        return rec

    income = context.get('1040', {}).get('agi', 50000.0)
    # simplified credit: 20% of qualified premiums up to a cap depending on income
    cap = 2000.0 if income < 40000 else 1000.0
    qualified_premiums = min(cap * 1.5, random.uniform(500.0, cap * 2))
    credit = round(min(cap, 0.2 * qualified_premiums), 2)

    rec = Form8885(id=str(uuid.uuid4()), year=year, eligible=True, credit_amount=credit, notes='Synthetic 8885')
    context.setdefault('credits', {}).setdefault('hctc', []).append(asdict(rec))
    # apply to 1040 nonrefundable credits if present
    context.setdefault('1040', {}).setdefault('nonrefundable_credits', 0.0)
    context['1040']['nonrefundable_credits'] += credit
    return rec


def serialize_8885(rec: Form8885) -> dict:
    d = asdict(rec)
    d['credit_amount'] = f"{rec.credit_amount:.2f}"
    d['eligible'] = 'Y' if rec.eligible else 'N'
    return d


def validate_8885(rec: Form8885, context: dict):
    errs = []
    if rec.credit_amount < 0:
        errs.append('credit_amount negative')
    return (len(errs) == 0, errs)
