from dataclasses import dataclass, asdict, field
from typing import Dict
import random

@dataclass
class Form6252Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    selling_price: float = 0.0
    contract_price: float = 0.0
    basis: float = 0.0
    gross_profit: float = 0.0
    gross_profit_ratio: float = 0.0
    payments_this_year: float = 0.0
    taxable_profit_this_year: float = 0.0
    interest_income: float = 0.0
    remaining_balance: float = 0.0


def compute_6252(year: int, context: Dict) -> Form6252Record:
    rec = Form6252Record()
    rec.year = year
    sale = context.get('installment_sale') or {}
    if not sale:
        return rec

    rec.selling_price = float(sale.get('selling_price', 0.0) or 0.0)
    rec.basis = float(sale.get('basis', 0.0) or 0.0)
    rec.contract_price = rec.selling_price
    gross_profit = max(0.0, rec.selling_price - rec.basis)
    rec.gross_profit = round(gross_profit, 2)
    rec.gross_profit_ratio = round((gross_profit / rec.selling_price) if rec.selling_price > 0 else 0.0, 4)

    payments = float(sum(sale.get('payments_received', []) or [])) if isinstance(sale.get('payments_received', []), list) else float(sale.get('payments_received', 0.0) or 0.0)
    rec.payments_this_year = round(payments, 2)
    rec.taxable_profit_this_year = round(rec.gross_profit_ratio * rec.payments_this_year, 2)
    # Interest portion always non-zero (2-9%) on outstanding balance
    outstanding = float(sale.get('remaining_balance', max(0.0, rec.selling_price - rec.payments_this_year)))
    rec.interest_income = round(outstanding * random.uniform(0.02, 0.09), 2)
    rec.remaining_balance = round(outstanding - rec.payments_this_year, 2) if outstanding else 0.0

    # write into context for Capital Gains and Schedule B
    context.setdefault('capital_gains', {})
    context['capital_gains']['installment'] = {'taxable_profit_this_year': rec.taxable_profit_this_year}
    context.setdefault('sched_b', {})
    context['sched_b']['interest_from_installment'] = rec.interest_income

    return rec


def serialize_6252(rec: Form6252Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_6252(rec: Form6252Record):
    issues = []
    try:
        if rec.selling_price < 0:
            issues.append('selling_price_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
