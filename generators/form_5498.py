from dataclasses import dataclass, asdict
from typing import Dict
import random
from .common import fake_name, fake_ssn


@dataclass
class Form5498:
    id: str
    year: int
    participant_name: str
    participant_tin: str
    traditional_ira_contributions: float
    roth_ira_contributions: float
    rollover_contributions: float
    recharacterizations: float
    fair_market_value_end_of_year: float
    rmd_required: bool
    notes: str


def compute_5498(year: int, context: dict) -> Form5498:
    person_meta = context.get('person_meta', {})
    name = person_meta.get('name') or fake_name()
    tin = person_meta.get('ssn') or fake_ssn()

    # Probability of contributions
    if random.random() < 0.6:
        trad = round(random.uniform(200.0, 6000.0),2)
    else:
        trad = 0.0
    if random.random() < 0.3:
        roth = round(random.uniform(200.0, 6000.0),2)
    else:
        roth = 0.0

    rec = Form5498(id=str(random.randint(1000000,9999999)), year=year, participant_name=name, participant_tin=tin, traditional_ira_contributions=trad, roth_ira_contributions=roth, rollover_contributions=0.0, recharacterizations=0.0, fair_market_value_end_of_year=round(random.uniform(1000.0,50000.0),2), rmd_required=(person_meta.get('age',0) >= 72), notes='Synthetic 5498')

    context.setdefault('5498_records', []).append(asdict(rec))
    return rec


def serialize_5498(rec: Form5498) -> Dict:
    d = asdict(rec)
    for k,v in d.items():
        if isinstance(v,float):
            d[k] = f"{v:.2f}"
    return d


def validate_5498(rec: Form5498, context: dict):
    errs = []
    if rec.traditional_ira_contributions < 0 or rec.roth_ira_contributions < 0:
        errs.append('negative contribution')
    return (len(errs)==0, errs)
