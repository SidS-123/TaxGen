from dataclasses import dataclass, asdict, field
from typing import Dict, List
import random

try:
    from .form_1040 import get_list, choose_weighted, P_WITHHOLDING, P_CREDITS, P_WAGES
except Exception:
    try:
        from generators.form_1040 import get_list, choose_weighted, P_WITHHOLDING, P_CREDITS, P_WAGES
    except Exception:
        def get_list(ctx, keys):
            for k in keys:
                if k in ctx and ctx[k]:
                    return ctx[k]
            return []
        def choose_weighted(d):
            return max(d, key=d.get)
        P_WITHHOLDING = 0.6
        P_CREDITS = 0.35
        P_WAGES = 0.6

@dataclass
class Form1040ESRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    expected_taxable_income: float = 0.0
    estimated_total_tax: float = 0.0
    credits: float = 0.0
    withholding_expected: float = 0.0
    estimated_tax_due: float = 0.0
    quarterly_payments: List[float] = field(default_factory=list)


def compute_1040_es(year: int, context: Dict) -> Form1040ESRecord:
    rec = Form1040ESRecord()
    rec.year = year
    # Estimate based on wage/1099 aggregates (accept variants)
    wages = sum((it.get('box1_wages', 0.0) if isinstance(it, dict) else getattr(it, 'box1_wages', 0.0) or 0.0) for it in get_list(context, ['w2s','w2_list','W2s']))
    other = sum((it.get('amount', 0.0) if isinstance(it, dict) else getattr(it, 'amount', 0.0) or 0.0) for it in get_list(context, ['other_income_items','other_items']))
    rec.expected_taxable_income = wages + other

    # base estimate of tax
    rec.estimated_total_tax = rec.expected_taxable_income * 0.12
    rec.credits = context.get('expected_credits', 0.0) or context.get('credits', 0.0)
    rec.withholding_expected = sum(context.get('withholdings', [])) if context.get('withholdings') else context.get('federal_withholding', 0.0)

    rec.estimated_tax_due = max(rec.estimated_total_tax - rec.credits - rec.withholding_expected, 0.0)

    # If there's no estimated tax due, decide whether to require quarterly payments based on profile
    if rec.estimated_tax_due <= 0.0:
        profile = choose_weighted({'salaried': 0.6, 'self_employed': 0.25, 'investor': 0.15})
        if profile == 'self_employed' or (rec.expected_taxable_income > 50000 and random.random() < 0.4):
            # higher replacement tax rate for SE
            rec.estimated_total_tax = max(rec.estimated_total_tax, rec.expected_taxable_income * 0.15)
            rec.estimated_tax_due = max(rec.estimated_total_tax - rec.credits - rec.withholding_expected, 0.0)

    if rec.estimated_tax_due > 0:
        per = rec.estimated_tax_due / 4.0
        rec.quarterly_payments = [round(per, 2)] * 4
    else:
        rec.quarterly_payments = [0.0, 0.0, 0.0, 0.0]

    # ensure small quarterly payments sometimes to reduce sparsity
    if sum(rec.quarterly_payments) == 0.0 and random.random() < 0.25:
        amt = round(max(50.0, rec.expected_taxable_income * 0.005), 2)
        rec.quarterly_payments = [amt, amt, amt, amt]

    # write back payments summary
    context.setdefault('payments', {})
    context['payments'].update({'estimated_total_tax': rec.estimated_total_tax, 'quarterly_payments': rec.quarterly_payments})

    return rec


def serialize_1040_es(rec: Form1040ESRecord) -> Dict[str, str]:
    d = asdict(rec)
    # flatten quarterly payments to q1..q4
    for i in range(4):
        d[f'quarter_{i+1}'] = f"{(rec.quarterly_payments[i] if i < len(rec.quarterly_payments) else 0.0):.2f}"
    # remove list
    d.pop('quarterly_payments', None)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_1040_es(rec: Form1040ESRecord):
    issues = []
    try:
        if rec.estimated_total_tax < 0:
            issues.append('estimated_total_tax_negative')
    except Exception:
        issues.append('estimated_total_tax_invalid')
    return (len(issues) == 0, issues)
