"""Form 8615 (Kiddie Tax) scaffold
compute_8615, serialize_8615, validate_8615 stubs.
"""
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple, List
import uuid


@dataclass
class Form8615Record:
    id: str = ""
    year: int = 0
    child_name: str = ""
    child_age: int = 0
    unearned_income_total: float = 0.0
    standard_deduction_child: float = 0.0
    taxable_unearned: float = 0.0
    tax_on_child: float = 0.0


KIDDIE_THRESHOLD = 2300.0


def compute_8615(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form8615Record:
    rec = Form8615Record(id=str(uuid.uuid4()), year=year)
    dependents = context.get('dependents') or context.get('person_meta', {}).get('dependents') or []
    parent_rate = (context.get('income_summary', {}).get('marginal_rate') or 0.22)

    # find first dependent that triggers kiddie tax
    for d in dependents:
        age = int(d.get('age') or d.get('child_age') or 0)
        unearned = float(d.get('unearned_income') or d.get('investment_income') or 0.0)
        if age < 19 or (age < 24 and d.get('student', False)):
            if unearned > KIDDIE_THRESHOLD:
                rec.child_name = d.get('name') or d.get('child_name') or ''
                rec.child_age = age
                rec.unearned_income_total = round(unearned, 2)
                rec.standard_deduction_child = 1100.0
                rec.taxable_unearned = round(max(0.0, rec.unearned_income_total - rec.standard_deduction_child), 2)
                # Simple approach: compute tax at parent's marginal rate
                rec.tax_on_child = round(rec.taxable_unearned * parent_rate, 2)
                # write back
                d.setdefault('kiddie_tax', {})
                d['kiddie_tax']['tax'] = rec.tax_on_child
                context.setdefault('payments', {})
                context['payments']['kiddie_tax_withheld'] = float(d.get('withheld') or 0.0)
                return rec

    return rec


def serialize_8615(rec: Form8615Record) -> Dict[str, Any]:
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


def validate_8615(rec: Form8615Record, context: Dict[str, Any]) -> Tuple[bool, List[str]]:
    issues: List[str] = []
    if rec.unearned_income_total and rec.tax_on_child <= 0:
        issues.append('Computed tax is zero while unearned income exists')
    ok = len(issues) == 0
    return ok, issues
