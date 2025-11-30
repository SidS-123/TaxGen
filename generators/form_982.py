from dataclasses import dataclass, asdict
import uuid
from typing import Dict, Tuple
from generators.prob_config import PROBS


@dataclass
class Form982:
    id: str
    year: int
    discharge_amount: float
    insolvency: bool
    reduction_to_tax_attributes: float
    notes: str


def compute_982(year: int, context: dict) -> Form982:
    # Determine if there's cancelled debt in context (e.g., mortgage modifications)
    cancelled = context.get('debt', {}).get('cancelled_amount', 0.0) if context.get('debt') else 0.0
    if cancelled <= 0.0:
        # small chance to generate an event
        import random
        if random.random() < PROBS.get('form_982', {}).get('fabricate_cancelled_prob', 0.08):
            cancelled = round(random.uniform(1000.0, 50000.0), 2)
        else:
            cancelled = 0.0

    if cancelled == 0.0:
        rec = Form982(id=str(uuid.uuid4()), year=year, discharge_amount=0.0, insolvency=False, reduction_to_tax_attributes=0.0, notes='No discharge')
        context.setdefault('tax_events', {}).setdefault('982', []).append(asdict(rec))
        return rec

    # Simplified insolvency test: liabilities > assets by at least cancelled amount
    assets = context.get('assets', {}).get('total', 0.0)
    liabilities = context.get('liabilities', {}).get('total', 0.0)
    insolvency = (liabilities - assets) >= cancelled

    reduction = round(cancelled * 0.5 if insolvency else 0.0, 2)

    # Adjust AGI by excluding discharge to extent allowed (simplified)
    context.setdefault('1040', {}).setdefault('agi', context.get('1040', {}).get('agi', 0.0))
    if insolvency:
        context['1040']['agi'] = max(0.0, context['1040']['agi'] - reduction)

    rec = Form982(id=str(uuid.uuid4()), year=year, discharge_amount=round(cancelled, 2), insolvency=insolvency, reduction_to_tax_attributes=reduction, notes='Synthetic 982')
    context.setdefault('tax_events', {}).setdefault('982', []).append(asdict(rec))
    return rec


def serialize_982(rec: Form982) -> Dict:
    d = asdict(rec)
    d['discharge_amount'] = f"{rec.discharge_amount:.2f}"
    d['reduction_to_tax_attributes'] = f"{rec.reduction_to_tax_attributes:.2f}"
    d['insolvency'] = 'Y' if rec.insolvency else 'N'
    return d


def validate_982(rec: Form982, context: dict) -> Tuple[bool, list]:
    errs = []
    if rec.discharge_amount < 0:
        errs.append('discharge_amount negative')
    return (len(errs) == 0, errs)
