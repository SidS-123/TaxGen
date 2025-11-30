from dataclasses import dataclass, asdict, field
from typing import Dict
import random

@dataclass
class Form4684Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    loss_before_limit: float = 0.0
    insurance_reimbursement: float = 0.0
    net_loss: float = 0.0
    after_10_percent_agi_limit: float = 0.0
    qualified_disaster_loss: float = 0.0
    subject_to_100_rule: float = 0.0
    final_deductible_loss: float = 0.0


def compute_4684(year: int, context: Dict) -> Form4684Record:
    rec = Form4684Record()
    rec.year = year
    prop = context.get('property', {})
    events = prop.get('casualty_events') or []
    if not events:
        return rec

    ev = events[0]
    fmv_before = float(ev.get('fmv_before', prop.get('fair_market_value_before', 0.0)) or 0.0)
    fmv_after = float(ev.get('fmv_after', prop.get('fair_market_value_after', 0.0)) or 0.0)
    insurance = float(context.get('insurance', {}).get('reimbursements', 0.0) or 0.0)

    drop = max(0.0, fmv_before - fmv_after)
    rec.loss_before_limit = round(drop, 2)
    rec.insurance_reimbursement = round(insurance, 2)
    rec.net_loss = round(max(0.0, rec.loss_before_limit - rec.insurance_reimbursement), 2)

    agi = float(context.get('person_meta', {}).get('agi', context.get('agi', 0.0)) or 0.0)
    # Apply 10% of AGI rule for non-disaster
    rec.after_10_percent_agi_limit = round(max(0.0, rec.net_loss - (0.10 * agi)), 2)

    # Qualified disaster: if flagged use more generous rule (no 10% AGI)
    if prop.get('disaster_area') or ev.get('disaster', False):
        rec.qualified_disaster_loss = rec.net_loss
        rec.final_deductible_loss = rec.net_loss
    else:
        rec.qualified_disaster_loss = 0.0
        rec.final_deductible_loss = rec.after_10_percent_agi_limit

    rec.subject_to_100_rule = round(max(0.0, rec.final_deductible_loss - 100.0), 2)

    context.setdefault('itemized', {})
    context['itemized']['casualty_losses'] = rec.final_deductible_loss

    return rec


def serialize_4684(rec: Form4684Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_4684(rec: Form4684Record):
    issues = []
    try:
        if rec.loss_before_limit < 0:
            issues.append('loss_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
