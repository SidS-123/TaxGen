from dataclasses import dataclass, asdict
import uuid
from typing import Dict
import random
from generators.prob_config import PROBS


@dataclass
class Form4506T:
    id: str
    year: int
    request_type: str
    transcripts_requested: int
    request_status: str
    notes: str


def compute_4506t(year: int, context: dict) -> Form4506T:
    # Simulate transcript requests for verification or audit
    if random.random() < PROBS.get('form_4506t', {}).get('fabricate_request_prob', 0.12):
        num = random.randint(1, 3)
        rtype = random.choice(['Tax Return', 'Wage & Income'])
        status = random.choice(['Requested', 'Completed', 'Denied'])
        rec = Form4506T(id=str(uuid.uuid4()), year=year, request_type=rtype, transcripts_requested=num, request_status=status, notes='Synthetic 4506-T')
        context.setdefault('transcripts', []).append(asdict(rec))
        return rec
    return Form4506T(id=str(uuid.uuid4()), year=year, request_type='', transcripts_requested=0, request_status='None', notes='No 4506-T')


def serialize_4506t(rec: Form4506T) -> Dict:
    d = asdict(rec)
    d['transcripts_requested'] = str(rec.transcripts_requested)
    return d


def validate_4506t(rec: Form4506T, context: dict):
    errs = []
    if rec.transcripts_requested < 0:
        errs.append('negative transcripts requested')
    return (len(errs) == 0, errs)
