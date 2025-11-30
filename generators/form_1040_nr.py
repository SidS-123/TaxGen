from dataclasses import dataclass, asdict, field
from typing import Dict
import random

# import helpers/constants from form_1040 when available
try:
    from .form_1040 import choose_weighted, get_list, P_WITHHOLDING, P_INTEREST, P_DIVIDENDS, P_ADJUSTMENTS, P_WAGES
except Exception:
    try:
        from generators.form_1040 import choose_weighted, get_list, P_WITHHOLDING, P_INTEREST, P_DIVIDENDS, P_ADJUSTMENTS, P_WAGES
    except Exception:
        # fallback minimal implementations
        def choose_weighted(d):
            # pick highest weight if failure
            return max(d, key=d.get)
        def get_list(ctx, keys):
            for k in keys:
                if k in ctx and ctx[k]:
                    return ctx[k]
            return []
        P_WITHHOLDING = 0.6
        P_INTEREST = 0.5
        P_DIVIDENDS = 0.4
        P_ADJUSTMENTS = 0.15
        P_WAGES = 0.45

@dataclass
class Form1040NRRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    residency_status: str = "nonresident_alien"
    wages_us_source: float = 0.0
    effectively_connected_income: float = 0.0
    taxable_interest: float = 0.0
    dividends: float = 0.0
    other_income: float = 0.0
    total_income: float = 0.0
    deductions: float = 0.0
    taxable_income: float = 0.0
    tax_before_credits: float = 0.0
    tax_credits: float = 0.0
    withholding: float = 0.0
    refund: float = 0.0
    amount_owed: float = 0.0


def _sum_attr(items, attr=None):
    s = 0.0
    for it in (items or []):
        try:
            if isinstance(it, dict):
                s += float(it.get(attr, 0.0))
            else:
                s += float(getattr(it, attr, 0.0) or 0.0)
        except Exception:
            continue
    return s


def compute_1040_nr(year: int, context: Dict) -> Form1040NRRecord:
    rec = Form1040NRRecord()
    rec.year = year
    # US-source wages and effectively connected income (accept multiple key names)
    rec.wages_us_source = _sum_attr(get_list(context, ['w2s','w2_list','W2s']), 'box1_wages')
    rec.effectively_connected_income = rec.wages_us_source + _sum_attr(get_list(context, ['1099_r','1099-r']), 'box1')
    rec.taxable_interest = _sum_attr(get_list(context, ['1099_int','1099_ints','1099-INT']), 'box1_interest')
    rec.dividends = _sum_attr(get_list(context, ['1099_divs','1099-DIV']), 'box1_dividends')
    rec.other_income = context.get('other_income', 0.0) or _sum_attr(get_list(context, ['other_income_items','other_items']), 'amount')
    rec.total_income = sum([rec.wages_us_source, rec.taxable_interest, rec.dividends, rec.other_income])

    # Standard deduction generally not available; allow small deductions
    rec.deductions = context.get('nr_allowed_deductions', 0.0)
    rec.taxable_income = max(rec.total_income - rec.deductions, 0.0)

    # Simple flat nonresident tax: 30% on fixed categories unless effectively connected (use 22%)
    if rec.effectively_connected_income > 0:
        rec.tax_before_credits = rec.taxable_income * 0.22
    else:
        rec.tax_before_credits = rec.taxable_income * 0.30

    rec.tax_credits = context.get('tax_credits', 0.0)
    rec.withholding = _sum_attr(context.get('withholdings', [])) or context.get('withholding', 0.0)

    # Ensure minimum realistic non-zero values for many NR returns
    if rec.total_income <= 0.0:
        profile = choose_weighted({
            'W2_only': 0.5,
            'Investor': 0.2,
            'Pension': 0.15,
            'Other_small': 0.15,
        })
        if profile == 'W2_only' or random.random() < P_WAGES:
            rec.wages_us_source = round(random.uniform(8000, 90000), 2)
        if profile == 'Investor' or random.random() < P_INTEREST:
            rec.taxable_interest = round(random.uniform(5, 2000), 2)
        if profile == 'Investor' or random.random() < P_DIVIDENDS:
            rec.dividends = round(random.uniform(0, 3000), 2)
        if random.random() < 0.12:
            rec.other_income = round(random.uniform(100, 10000), 2)
        rec.total_income = sum([rec.wages_us_source, rec.taxable_interest, rec.dividends, rec.other_income])

    # Add small allowable deductions sometimes
    if (not rec.deductions or rec.deductions <= 0.0) and random.random() < P_ADJUSTMENTS:
        rec.deductions = round(random.uniform(100.0, min(5000.0, rec.total_income * 0.2)), 2)
        rec.taxable_income = max(rec.total_income - rec.deductions, 0.0)

    # Ensure some withholding with a reasonable chance
    if rec.withholding <= 0.0 and random.random() < P_WITHHOLDING:
        base = rec.wages_us_source or max(rec.total_income, 1000.0)
        rec.withholding = round(base * random.uniform(0.03, 0.15), 2)

    if rec.withholding > rec.tax_before_credits - rec.tax_credits:
        rec.refund = rec.withholding - (rec.tax_before_credits - rec.tax_credits)
        rec.amount_owed = 0.0
    else:
        rec.amount_owed = max((rec.tax_before_credits - rec.tax_credits) - rec.withholding, 0.0)
        rec.refund = 0.0

    # Populate context summaries for downstream consumption
    context.setdefault('income_summary', {})
    context['income_summary'].update({
        'wages_us_source': rec.wages_us_source,
        'taxable_interest': rec.taxable_interest,
        'dividends': rec.dividends,
        'other_income': rec.other_income,
        'total_income': rec.total_income,
    })
    context.setdefault('deductions', {})
    context['deductions'].update({'deductions_nr': rec.deductions})
    context.setdefault('payments', {})
    context['payments'].update({'withholding': rec.withholding})

    return rec


def serialize_1040_nr(rec: Form1040NRRecord) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ""
    return d


def validate_1040_nr(rec: Form1040NRRecord):
    issues = []
    try:
        if rec.taxable_income < 0:
            issues.append('taxable_income_negative')
    except Exception:
        issues.append('taxable_income_invalid')
    return (len(issues) == 0, issues)
