from dataclasses import dataclass, asdict
import uuid
from typing import Dict, Tuple


@dataclass
class Form2210:
    id: str
    year: int
    tax_due: float
    payments: float
    safe_harbor_threshold: float
    shortfall: float
    penalty_amount: float
    notes: str


def _safe_harbor_threshold(context: dict) -> float:
    """Compute safe-harbor payment threshold.

    Rules (simplified):
    - 90% of current year tax due, OR
    - 100% of prior year tax (110% if prior AGI > 150k)
    Returns the larger of the two thresholds as the required amount to avoid penalty.
    """
    tax_due = float(context.get('1040', {}).get('tax_due', 0.0))
    prior_tax = float(context.get('prior_1040', {}).get('tax', 0.0))
    prior_agi = float(context.get('prior_1040', {}).get('agi', 0.0))

    thr_current = 0.90 * tax_due
    mult = 1.10 if prior_agi > 150000.0 else 1.00
    thr_prior = mult * prior_tax
    return max(thr_current, thr_prior)


def compute_2210(year: int, context: dict) -> Form2210:
    tax_due = float(context.get('1040', {}).get('tax_due', 0.0))
    payments = 0.0
    # sum available payment-like fields
    payments += float(context.get('1040', {}).get('tax_payments', 0.0))
    payments += float(context.get('1040', {}).get('tax_withheld', 0.0))
    payments += float(context.get('1040', {}).get('estimated_payments', 0.0))

    threshold = _safe_harbor_threshold(context)
    shortfall = max(0.0, threshold - payments)

    # Simplified penalty: 3% of shortfall (placeholder for interest/penalty computation)
    penalty = round(shortfall * 0.03, 2) if shortfall > 0 else 0.0

    # write penalty to context additional_taxes
    context.setdefault('1040', {}).setdefault('additional_taxes', 0.0)
    context['1040']['additional_taxes'] += penalty

    rec = Form2210(id=str(uuid.uuid4()), year=year, tax_due=round(tax_due,2), payments=round(payments,2), safe_harbor_threshold=round(threshold,2), shortfall=round(shortfall,2), penalty_amount=round(penalty,2), notes='Synthetic 2210')
    context.setdefault('penalties', {}).setdefault('2210', []).append(asdict(rec))
    return rec


def serialize_2210(rec: Form2210) -> Dict:
    d = asdict(rec)
    d['tax_due'] = f"{rec.tax_due:.2f}"
    d['payments'] = f"{rec.payments:.2f}"
    d['safe_harbor_threshold'] = f"{rec.safe_harbor_threshold:.2f}"
    d['shortfall'] = f"{rec.shortfall:.2f}"
    d['penalty_amount'] = f"{rec.penalty_amount:.2f}"
    return d


def validate_2210(rec: Form2210, context: dict) -> Tuple[bool, list]:
    errs = []
    if rec.tax_due < 0:
        errs.append('tax_due negative')
    if rec.payments < 0:
        errs.append('payments negative')
    if rec.penalty_amount < 0:
        errs.append('penalty negative')
    return (len(errs) == 0, errs)
