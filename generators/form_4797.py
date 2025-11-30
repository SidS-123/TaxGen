from dataclasses import dataclass, asdict, field
from typing import Dict, List
import random

@dataclass
class Form4797Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    gross_sales_price: float = 0.0
    cost_basis: float = 0.0
    depreciation_allowed: float = 0.0
    gain_ordinary: float = 0.0
    gain_1231: float = 0.0
    recapture_1245: float = 0.0
    recapture_1250: float = 0.0
    section179_recap: float = 0.0
    losses: float = 0.0


def compute_4797(year: int, context: Dict) -> Form4797Record:
    rec = Form4797Record()
    rec.year = year
    sold = context.get('business', {}).get('assets_sold') or []
    if not sold:
        return rec

    # For simplicity handle first sale
    s = sold[0]
    rec.gross_sales_price = float(s.get('selling_price', context.get('property', {}).get('selling_price', 0.0)) or 0.0)
    rec.cost_basis = float(s.get('basis', context.get('property', {}).get('basis', 0.0)) or 0.0)
    rec.depreciation_allowed = float(s.get('accum_depr', context.get('property', {}).get('accum_depr', 0.0)) or 0.0)

    adj_basis = max(0.0, rec.cost_basis - rec.depreciation_allowed)
    gain = rec.gross_sales_price - adj_basis
    if gain <= 0:
        rec.losses = abs(gain)
        rec.gain_ordinary = 0.0
        rec.gain_1231 = 0.0
    else:
        # Ordinary gain for equipment up to recapture of depreciation
        rec.recapture_1245 = min(rec.depreciation_allowed, gain)
        remaining = gain - rec.recapture_1245
        rec.gain_1231 = round(remaining, 2)
        rec.gain_ordinary = round(rec.recapture_1245, 2)

    # Section179 recap if applicable
    rec.section179_recap = float(s.get('section179_recap', 0.0) or 0.0)

    # propagate to context for Schedule D and capital gains
    context.setdefault('capital_gains', {})
    context['capital_gains'].setdefault('4797', {})
    context['capital_gains']['4797'] = {
        'gain_ordinary': rec.gain_ordinary,
        'gain_1231': rec.gain_1231,
        'recapture_1245': rec.recapture_1245,
        'recapture_1250': rec.recapture_1250,
    }
    context.setdefault('sched_d', {})
    context['sched_d']['business_asset_gains'] = rec.gain_1231

    return rec


def serialize_4797(rec: Form4797Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_4797(rec: Form4797Record):
    issues = []
    try:
        if rec.gross_sales_price < 0:
            issues.append('price_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
