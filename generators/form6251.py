"""Form 6251 (AMT) implementation (approximate for synthetic data).

This module computes a simplified AMT based on taxable income, preference items (SALT addback,
depreciation adjustments, ISO exercises), and computes tentative minimum tax and AMT liability.
It writes `context['amt']` and `context['payments']['amt_due']` when applicable.
"""
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple, List
import uuid


@dataclass
class Form6251Record:
    id: str = ""
    year: int = 0
    alt_taxable_interest: float = 0.0
    tax_preference_items: Dict[str, float] = None
    exemption_amount: float = 0.0
    taxable_amt_income: float = 0.0
    tentative_minimum_tax: float = 0.0
    regular_tax: float = 0.0
    amt_liability: float = 0.0
    amt_credit_allowed: float = 0.0
    amt_due_or_refund: float = 0.0


AMT_EXEMPTIONS = {'single': 80000.0, 'mfj': 126500.0}
AMT_RATE_BREAKPOINT = 206100.0
AMT_RATE_LOW = 0.26
AMT_RATE_HIGH = 0.28


def compute_6251(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form6251Record:
    rec = Form6251Record(id=str(uuid.uuid4()), year=year, tax_preference_items={})

    income_summary = context.get('income_summary', {}) or {}
    person = context.get('person_meta', {}) or {}

    # Regular tax if provided else estimate
    regular_tax = float(income_summary.get('regular_tax') or income_summary.get('tax_liability') or 0.0)
    rec.regular_tax = round(regular_tax, 2)

    # Taxable income baseline
    taxable_income = float(income_summary.get('taxable_income') or income_summary.get('taxable') or 0.0)
    if taxable_income <= 0:
        # fallback to AGI heuristic
        agi = float(person.get('agi') or income_summary.get('agi') or 0.0)
        taxable_income = round(max(0.0, agi * 0.85), 2)
    rec.taxable_amt_income = taxable_income

    # Preference items: SALT addback
    itemized = context.get('itemized', {}) or {}
    state_tax = float(itemized.get('state_local_taxes') or itemized.get('state_tax') or 0.0)
    salt_cap = 10000.0
    salt_addback = max(0.0, state_tax - salt_cap)
    if salt_addback > 0:
        rec.tax_preference_items['salt_addback'] = round(salt_addback, 2)

    # Depreciation adjustments (approximate)
    depr = context.get('depreciation', {}) or {}
    depr_total = float(depr.get('total') or depr.get('amt_preference') or 0.0)
    # not all depreciation is an AMT preference; use a fraction
    depr_pref = round(depr_total * 0.25, 2) if depr_total else 0.0
    if depr_pref:
        rec.tax_preference_items['depreciation_pref'] = depr_pref

    # ISO exercise preference
    iso_amt = float(person.get('iso_amount') or 0.0) if person.get('iso_exercise') else 0.0
    if iso_amt:
        rec.tax_preference_items['iso'] = round(iso_amt, 2)

    # Capital gains included in taxable income but do not directly create AMT preference here
    # Compute AMT taxable base
    pref_total = sum(rec.tax_preference_items.values())
    amt_base = max(0.0, rec.taxable_amt_income + pref_total)

    # Exemption
    status = person.get('filing_status') or person.get('status') or 'single'
    exemption = AMT_EXEMPTIONS.get(status if status in AMT_EXEMPTIONS else status.lower(), AMT_EXEMPTIONS['single'])
    rec.exemption_amount = round(exemption, 2)

    # AMT rate band
    rate = AMT_RATE_LOW if amt_base <= AMT_RATE_BREAKPOINT else AMT_RATE_HIGH
    tentative = max(0.0, (amt_base - rec.exemption_amount) * rate)
    rec.tentative_minimum_tax = round(tentative, 2)

    # AMT liability = max(0, tentative - regular_tax)
    rec.amt_liability = round(max(0.0, rec.tentative_minimum_tax - rec.regular_tax), 2)

    # amt credit allowed from carryovers
    carry = context.get('carryovers', {}) or {}
    amt_credit_carry = float(carry.get('amt_credit') or 0.0)
    rec.amt_credit_allowed = round(min(amt_credit_carry, rec.amt_liability), 2) if amt_credit_carry else 0.0

    rec.amt_due_or_refund = rec.amt_liability - rec.amt_credit_allowed

    # write back to context
    context['amt'] = serialize_6251(rec)
    payments = context.setdefault('payments', {})
    if rec.amt_due_or_refund > 0:
        payments['amt_due'] = rec.amt_due_or_refund
    else:
        payments['amt_due'] = 0.0

    # update carryovers
    if amt_credit_carry and rec.amt_credit_allowed < amt_credit_carry:
        carry['amt_credit'] = round(amt_credit_carry - rec.amt_credit_allowed, 2)
        context['carryovers'] = carry

    return rec


def serialize_6251(rec: Form6251Record) -> Dict[str, Any]:
    try:
        d = asdict(rec)
    except Exception:
        d = dict(getattr(rec, '__dict__', {}))
    out = {}
    for k, v in d.items():
        if isinstance(v, float):
            out[k] = f"{v:.2f}"
        elif v is None:
            out[k] = ''
        else:
            out[k] = v
    return out


def validate_6251(rec: Form6251Record, context: Dict[str, Any]) -> Tuple[bool, List[str]]:
    issues: List[str] = []
    # Basic consistency checks
    if rec.tentative_minimum_tax < 0:
        issues.append('Tentative minimum tax negative')
    if rec.amt_liability < 0:
        issues.append('AMT liability negative')
    # Check amt_due_or_refund correctness
    if abs((rec.amt_liability - rec.amt_credit_allowed) - rec.amt_due_or_refund) > 0.01:
        issues.append('AMT due/refund mismatch')

    ok = len(issues) == 0
    return ok, issues
