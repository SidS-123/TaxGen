from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form8880:
    id: str
    year: int
    retirement_contributions_total: float
    agi: float
    filing_status: str
    credit_rate: float
    credit_amount: float
    notes: str


def compute_8880(year: int, context: dict) -> Form8880:
    agi = context.get('1040', {}).get('agi', 0.0) or 0.0
    filing_status = context.get('person_meta', {}).get('filing_status', 'single')
    # aggregate retirement contributions from W-2 code and 5498
    w2s = context.get('w2_list', []) or context.get('w2s', [])
    contribs = 0.0
    for w in w2s:
        contribs += float(getattr(w, 'box12_code_D', 0.0) or 0.0) if hasattr(w, 'box12_code_D') else 0.0
    for r in context.get('5498_records', []):
        contribs += float(r.get('traditional_ira_contributions',0.0) or 0.0) + float(r.get('roth_ira_contributions',0.0) or 0.0)

    # determine credit rate
    if agi < 20000:
        rate = 0.5
    elif agi < 40000:
        rate = 0.2
    else:
        rate = 0.1

    # eligibility: AGI thresholds simplified
    if agi > 70000:
        credit = 0.0
    else:
        credit = round(min(contribs * rate, 2000.0), 2)

    rec = Form8880(id=str(random.randint(1000000,9999999)), year=year, retirement_contributions_total=round(contribs,2), agi=round(agi,2), filing_status=filing_status, credit_rate=rate, credit_amount=credit, notes='Synthetic 8880')
    context.setdefault('credits', {})['savers_credit'] = asdict(rec)
    context.setdefault('1040', {}).setdefault('nonrefundable_credits', 0.0)
    context['1040']['nonrefundable_credits'] = round(context['1040']['nonrefundable_credits'] + credit,2)
    return rec


def serialize_8880(rec: Form8880) -> Dict:
    d = asdict(rec)
    for k,v in d.items():
        if isinstance(v,float):
            d[k] = f"{v:.2f}"
    return d


def validate_8880(rec: Form8880, context: dict):
    errs = []
    return (len(errs)==0, errs)
