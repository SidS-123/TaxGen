from dataclasses import dataclass, asdict
import uuid
from typing import Dict
import random
from generators.prob_config import PROBS


@dataclass
class Form8379:
    id: str
    year: int
    joint_refund_amount: float
    injured_spouse_share: float
    spouse_share: float
    notes: str


def compute_8379(year: int, context: dict) -> Form8379:
    # Injured spouse claim often when joint refund is offset by one spouse's debt
    refund = context.get('1040', {}).get('refund', 0.0)
    if refund <= 0.0:
        # small chance to fabricate a refund scenario (increase frequency)
        if random.random() < PROBS.get('form_8379', {}).get('fabricate_refund_prob', 0.10):
            refund = round(random.uniform(500.0, 8000.0), 2)
        else:
            return Form8379(id=str(uuid.uuid4()), year=year, joint_refund_amount=0.0, injured_spouse_share=0.0, spouse_share=0.0, notes='No 8379')

    # Simulate offset: spouse A owes debt (e.g., past-due) and spouse B files injured spouse claim
    # Determine injured spouse entitlement percentage
    injured_pct = round(random.uniform(0.2, 0.9), 2)
    injured_share = round(refund * injured_pct, 2)
    spouse_share = round(refund - injured_share, 2)

    rec = Form8379(id=str(uuid.uuid4()), year=year, joint_refund_amount=round(refund,2), injured_spouse_share=injured_share, spouse_share=spouse_share, notes='Synthetic 8379')

    # persist to context
    context.setdefault('injured_spouse', []).append(asdict(rec))
    # reflect adjusted refund allocation
    context.setdefault('1040', {})['refund_allocations'] = {'injured_spouse': injured_share, 'other_spouse': spouse_share}
    return rec


def serialize_8379(rec: Form8379) -> Dict:
    d = asdict(rec)
    d['joint_refund_amount'] = f"{rec.joint_refund_amount:.2f}"
    d['injured_spouse_share'] = f"{rec.injured_spouse_share:.2f}"
    d['spouse_share'] = f"{rec.spouse_share:.2f}"
    return d


def validate_8379(rec: Form8379, context: dict):
    errs = []
    if rec.joint_refund_amount < 0:
        errs.append('joint_refund_amount negative')
    if rec.injured_spouse_share + rec.spouse_share != rec.joint_refund_amount:
        errs.append('allocation mismatch')
    return (len(errs) == 0, errs)
