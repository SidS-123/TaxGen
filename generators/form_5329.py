from dataclasses import dataclass, asdict
from typing import Dict
import random
from .common import make_nonzero_if_triggered


@dataclass
class Form5329:
    id: str
    year: int
    early_distribution_amount: float
    early_distribution_penalty: float
    excess_contribution_amount: float
    excess_contribution_penalty: float
    hsa_excess_penalty: float
    other_penalties: float
    total_penalty: float
    notes: str


def compute_5329(year: int, context: dict) -> Form5329:
    dists = context.get('1099_r') or []
    contribs = context.get('5498') or []
    hsa = context.get('5498_sa') or []
    person_meta = context.get('person_meta', {})

    early_amount = 0.0
    for d in dists:
        code = d.get('distribution_code')
        amt = float(d.get('taxable_amount', d.get('gross_distribution',0.0)) or 0.0)
        age = person_meta.get('age', 0)
        if code and ('early' in str(code).lower() or age < 59.5):
            early_amount += amt

    early_amount = make_nonzero_if_triggered(early_amount, early_amount>0, min_nonzero=100.0)
    early_pen = round(min(early_amount * 0.10, early_amount * 0.20),2)

    # excess contributions
    excess_amount = 0.0
    for c in contribs:
        lim = float(c.get('limit', 6000))
        total = float(c.get('total',0.0) or 0.0)
        if total > lim:
            excess_amount += total - lim
    excess_pen = round(excess_amount * 0.06,2)

    hsa_excess = 0.0
    for h in hsa:
        if float(h.get('hsa_contributions_employee',0.0) or 0.0) + float(h.get('hsa_contributions_employer',0.0) or 0.0) > float(h.get('limit',0.0) or 0.0):
            hsa_excess += max(0.0, (float(h.get('hsa_contributions_employee',0.0) or 0.0) + float(h.get('hsa_contributions_employer',0.0) or 0.0) - float(h.get('limit',0.0) or 0.0)))
    hsa_pen = round(hsa_excess * 0.06,2)

    other = 0.0
    total = round(early_pen + excess_pen + hsa_pen + other,2)

    rec = Form5329(id=str(random.randint(1000000,9999999)), year=year, early_distribution_amount=round(early_amount,2), early_distribution_penalty=round(early_pen,2), excess_contribution_amount=round(excess_amount,2), excess_contribution_penalty=round(excess_pen,2), hsa_excess_penalty=round(hsa_pen,2), other_penalties=round(other,2), total_penalty=round(total,2), notes='Synthetic 5329')

    context.setdefault('taxes', {}).setdefault('penalties', {})['5329'] = asdict(rec)
    context.setdefault('1040', {}).setdefault('additional_taxes', 0.0)
    context['1040']['additional_taxes'] = round(context['1040']['additional_taxes'] + rec.total_penalty,2)
    return rec


def serialize_5329(rec: Form5329) -> Dict:
    d = asdict(rec)
    for k,v in d.items():
        if isinstance(v,float):
            d[k] = f"{v:.2f}"
    return d


def validate_5329(rec: Form5329, context: dict):
    errs = []
    if rec.total_penalty != round(rec.early_distribution_penalty + rec.excess_contribution_penalty + rec.hsa_excess_penalty + rec.other_penalties,2):
        errs.append('total penalty mismatch')
    return (len(errs)==0, errs)
