from dataclasses import dataclass, asdict
from typing import Dict
import random
from .common import fake_name, fake_ssn


@dataclass
class Form5498SA:
    id: str
    year: int
    hsa_contributions_employee: float
    hsa_contributions_employer: float
    hsa_rollovers: float
    fmv_end_of_year: float
    catch_up_contributions: float
    notes: str


def compute_5498_sa(year: int, context: dict) -> Form5498SA:
    person_meta = context.get('person_meta', {})
    # If W-2 indicates Box12 code W or person_meta.hsa_enrolled
    enrolled = person_meta.get('hsa_enrolled', False)
    employee = round(random.uniform(0.0, 3500.0),2) if enrolled or random.random() < 0.3 else 0.0
    employer = round(random.uniform(0.0, 3500.0),2) if random.random() < 0.4 else 0.0
    catchup = round(random.uniform(0.0, 1000.0),2) if person_meta.get('age',0) >= 55 else 0.0
    fmv = round(random.uniform(0.0, 15000.0),2)

    rec = Form5498SA(id=str(random.randint(1000000,9999999)), year=year, hsa_contributions_employee=employee, hsa_contributions_employer=employer, hsa_rollovers=0.0, fmv_end_of_year=fmv, catch_up_contributions=catchup, notes='Synthetic 5498-SA')
    context.setdefault('hsa', {}).setdefault('5498sa', []).append(asdict(rec))
    return rec


def serialize_5498_sa(rec: Form5498SA) -> Dict:
    d = asdict(rec)
    for k,v in d.items():
        if isinstance(v,float):
            d[k] = f"{v:.2f}"
    return d


def validate_5498_sa(rec: Form5498SA, context: dict):
    errs = []
    return (len(errs)==0, errs)
