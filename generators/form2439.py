"""Form 2439 (scaffold)
compute_2439, serialize_2439, validate_2439 stubs.
"""
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple, List
import uuid


@dataclass
class Form2439Record:
    id: str = ""
    year: int = 0
    payer_name: str = ""
    box1a_total_distributions: float = 0.0
    box1b_ordinary_dividends: float = 0.0
    box1c_long_term_capital_gain_distributions: float = 0.0
    box2a_taxable_distributions: float = 0.0
    box3_nontaxable_amounts: float = 0.0


def compute_2439(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form2439Record:
    rec = Form2439Record(id=str(uuid.uuid4()), year=year)
    divs = context.get('1099_div') or []
    # aggregate long-term capital gain distributions from dividends
    lt = 0.0
    ord_div = 0.0
    tot = 0.0
    for d in divs:
        lt += float(d.get('long_term_capital_gain_distributions') or d.get('box1c') or 0.0)
        ord_div += float(d.get('ordinary_dividends') or d.get('box1b') or 0.0)
        tot += float(d.get('box1a') or d.get('total_distributions') or 0.0)

    rec.box1a_total_distributions = round(tot, 2)
    rec.box1b_ordinary_dividends = round(ord_div, 2)
    rec.box1c_long_term_capital_gain_distributions = round(lt, 2)
    rec.box2a_taxable_distributions = round(rec.box1b_ordinary_dividends + rec.box1c_long_term_capital_gain_distributions, 2)

    # write back into context only if non-zero
    if rec.box1a_total_distributions > 0:
        context.setdefault('undistributed_gains', {})
        context['undistributed_gains']['form2439'] = serialize_2439(rec)

    return rec


def serialize_2439(rec: Form2439Record) -> Dict[str, Any]:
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


def validate_2439(rec: Form2439Record, context: Dict[str, Any]) -> Tuple[bool, List[str]]:
    issues: List[str] = []
    # simple cross-check: box2a should be <= box1a
    if rec.box2a_taxable_distributions - rec.box1a_total_distributions > 0.01:
        issues.append('Taxable distributions exceed total distributions')
    ok = len(issues) == 0
    return ok, issues
