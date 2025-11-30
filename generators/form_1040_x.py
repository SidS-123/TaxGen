from dataclasses import dataclass, asdict, field
from typing import Dict
import random

# try to import helpers from form_1040
try:
    from .form_1040 import choose_weighted, get_list, P_ADJUSTMENTS
except Exception:
    try:
        from generators.form_1040 import choose_weighted, get_list, P_ADJUSTMENTS
    except Exception:
        def choose_weighted(d):
            return max(d, key=d.get)
        def get_list(ctx, keys):
            for k in keys:
                if k in ctx and ctx[k]:
                    return ctx[k]
            return []
        P_ADJUSTMENTS = 0.15

@dataclass
class Form1040XRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    original_agi: float = 0.0
    amended_agi: float = 0.0
    original_tax: float = 0.0
    amended_tax: float = 0.0
    increase_in_tax: float = 0.0
    decrease_in_tax: float = 0.0
    refund_due: float = 0.0
    amount_owed: float = 0.0
    reason_explain: str = ""


def compute_1040_x(year: int, context: Dict) -> Form1040XRecord:
    rec = Form1040XRecord()
    rec.year = year
    orig = context.get('original_1040')
    amended = context.get('amended_1040')
    if orig:
        rec.original_agi = float(getattr(orig, 'agi', 0.0) or 0.0)
        rec.original_tax = float(getattr(orig, 'total_tax', 0.0) or 0.0)
    if amended:
        rec.amended_agi = float(getattr(amended, 'agi', 0.0) or 0.0)
        rec.amended_tax = float(getattr(amended, 'total_tax', 0.0) or 0.0)
    # If neither original nor amended provided meaningful values, synthesize a small amendment
    if (not rec.original_agi and not rec.amended_agi and not rec.original_tax and not rec.amended_tax):
        # pick a plausible change type
        profile = choose_weighted({'math_error': 0.5, 'income_change': 0.3, 'credit_change': 0.2})
        base_agi = float(context.get('income_summary', {}).get('agi', 30000))
        rec.original_agi = base_agi
        if profile == 'math_error':
            rec.amended_agi = rec.original_agi
            rec.original_tax = rec.original_agi * 0.12
            rec.amended_tax = rec.original_tax - round(random.uniform(50, 2000), 2)
        elif profile == 'income_change':
            rec.amended_agi = rec.original_agi + round(random.uniform(500, 5000), 2)
            rec.original_tax = rec.original_agi * 0.12
            rec.amended_tax = rec.amended_agi * 0.12
        else:
            rec.amended_agi = rec.original_agi
            rec.original_tax = rec.original_agi * 0.12
            rec.amended_tax = max(0.0, rec.original_tax - round(random.uniform(100, 1500), 2))

    if rec.amended_tax > rec.original_tax:
        rec.increase_in_tax = rec.amended_tax - rec.original_tax
        rec.decrease_in_tax = 0.0
        rec.amount_owed = rec.increase_in_tax
    else:
        rec.decrease_in_tax = rec.original_tax - rec.amended_tax
        rec.increase_in_tax = 0.0
        rec.refund_due = rec.decrease_in_tax

    rec.reason_explain = context.get('amend_reason', '')
    # write amendment summary into context for downstream
    context.setdefault('amendment_summary', {})
    context['amendment_summary'].update({
        'original_agi': rec.original_agi,
        'amended_agi': rec.amended_agi,
        'original_tax': rec.original_tax,
        'amended_tax': rec.amended_tax,
    })
    return rec


def serialize_1040_x(rec: Form1040XRecord) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ""
    return d


def validate_1040_x(rec: Form1040XRecord):
    issues = []
    try:
        if rec.original_agi < 0 or rec.amended_agi < 0:
            issues.append('agi_negative')
    except Exception:
        issues.append('agi_invalid')
    return (len(issues) == 0, issues)
