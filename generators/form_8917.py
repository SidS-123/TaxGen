from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form8917:
    id: str
    year: int
    tuition_paid: float
    adjustments: float
    deduction_amount: float
    applied_to_schedule1: bool
    notes: str


def compute_8917(year: int, context: dict) -> Form8917:
    t_records = context.get('1098_t') or []
    agi = context.get('1040', {}).get('agi', 0.0) or 0.0
    # legacy: allow only specific years (simulate allowed for 2022-2017 etc.)
    allowed_years = set([2017,2018,2019,2020,2021,2022])
    if year not in allowed_years:
        # return empty/zero record
        rec = Form8917(id=str(random.randint(1000000,9999999)), year=year, tuition_paid=0.0, adjustments=0.0, deduction_amount=0.0, applied_to_schedule1=False, notes='Not allowed for year')
        return rec

    if not t_records or random.random() > 0.25:
        # mostly zero unless 1098-T exists and hit probability
        rec = Form8917(id=str(random.randint(1000000,9999999)), year=year, tuition_paid=0.0, adjustments=0.0, deduction_amount=0.0, applied_to_schedule1=False, notes='Not generated')
        return rec

    # sum tuition and scholarships
    tuition = sum(float(r.get('tuition_paid',0.0) or 0.0) for r in t_records)
    scholarships = sum(float(r.get('scholarships_and_grants',0.0) or 0.0) for r in t_records)
    adjustments = min(scholarships, tuition)
    eligible = max(0.0, tuition - adjustments)
    deduction = min(eligible, 4000.0)

    rec = Form8917(id=str(random.randint(1000000,9999999)), year=year, tuition_paid=round(tuition,2), adjustments=round(adjustments,2), deduction_amount=round(deduction,2), applied_to_schedule1=True, notes='Synthetic tuition & fees deduction')
    # integration
    context.setdefault('sched1', {})['tuition_deduction'] = rec.deduction_amount
    context.setdefault('adjustments_total', 0.0)
    context['adjustments_total'] = round(context['adjustments_total'] + rec.deduction_amount,2)
    return rec


def serialize_8917(rec: Form8917) -> Dict:
    d = asdict(rec)
    for k,v in d.items():
        if isinstance(v,float):
            d[k] = f"{v:.2f}"
    return d


def validate_8917(rec: Form8917, context: dict):
    errs = []
    if rec.deduction_amount < 0 or rec.deduction_amount > 4000:
        errs.append('deduction out of bounds')
    return (len(errs)==0, errs)
