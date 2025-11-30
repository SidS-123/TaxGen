from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form8606:
    id: str
    year: int
    nondeductible_contributions: float
    roth_conversions: float
    nondeductible_basis_begin: float
    nondeductible_basis_end: float
    distributions: float
    taxable_amount: float
    notes: str


def compute_8606(year: int, context: dict) -> Form8606:
    contribs = context.get('5498') or []
    r_conversions = 0.0
    nondeductible = 0.0
    for r in contribs:
        nondeductible += float(r.get('nondeductible', 0.0) or 0.0)
        r_conversions += float(r.get('roth_conversion', 0.0) or 0.0)

    dists = context.get('1099_r') or []
    distributions = sum(float(d.get('gross_distribution',0.0) or 0.0) for d in dists)

    taxable_amount = max(0.0, distributions - nondeductible * 0.5)
    basis_begin = context.get('ira', {}).get('basis', 0.0) or 0.0
    basis_end = round(basis_begin + nondeductible - (distributions - taxable_amount),2)

    rec = Form8606(id=str(random.randint(1000000,9999999)), year=year, nondeductible_contributions=round(nondeductible,2), roth_conversions=round(r_conversions,2), nondeductible_basis_begin=round(basis_begin,2), nondeductible_basis_end=round(basis_end,2), distributions=round(distributions,2), taxable_amount=round(taxable_amount,2), notes='Synthetic 8606')

    context.setdefault('ira', {}).setdefault('8606', {})
    context['ira']['8606'] = asdict(rec)
    context.setdefault('1040', {})['ira_taxable'] = round(context.get('1040', {}).get('ira_taxable', 0.0) + rec.taxable_amount,2)
    return rec


def serialize_8606(rec: Form8606) -> Dict:
    d = asdict(rec)
    for k,v in d.items():
        if isinstance(v,float):
            d[k] = f"{v:.2f}"
    return d


def validate_8606(rec: Form8606, context: dict):
    errs = []
    if rec.nondeductible_contributions < 0:
        errs.append('negative contributions')
    return (len(errs)==0, errs)
