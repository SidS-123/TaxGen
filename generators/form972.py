"""Form 972 (Spousal Allocation) scaffold
compute_972, serialize_972, validate_972 stubs.
"""
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple

@dataclass
class Form972Record:
    id: str = ""
    year: int = 0
    jurisdiction: str = ""
    amount_allocated_to_spouse: float = 0.0


def compute_972(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form972Record:
    rec = Form972Record(id=str(__import__('uuid').uuid4()), year=year)
    pm = context.get('person_meta', {}) or {}
    state = pm.get('state') or ''
    filing = pm.get('filing_status') or context.get('filing_status') or ''
    if state in __import__('generators.common').common_state_list if False else state:
        # This code path attempts to be safe; fallback to community list below
        pass
    # community property states
    cps = {'AZ','CA','ID','LA','NV','NM','TX','WA','WI'}
    if state in cps and filing and filing.lower().startswith('married'):
        # allocate a simple fraction of community income
        w2s = context.get('w2s') or []
        total_income = sum(float(w.get('wages') or w.get('box1') or 0.0) for w in w2s)
        alloc = round(total_income * 0.5, 2)
        rec.jurisdiction = state
        rec.amount_allocated_to_spouse = alloc
        context.setdefault('allocations', {})
        context['allocations']['spousal'] = {'jurisdiction': state, 'amount_allocated_to_spouse': alloc}
    return rec


def serialize_972(rec: Form972Record) -> Dict[str, Any]:
    try:
        d = asdict(rec)
    except Exception:
        d = dict(getattr(rec, '__dict__', {}))
    for k, v in list(d.items()):
        if v is None:
            d[k] = ""
    return d


def validate_972(rec: Form972Record, context: Dict[str, Any]) -> Tuple[bool, list]:
    issues = []
    return True, issues
