from dataclasses import dataclass, asdict, field
from typing import Dict
import random

@dataclass
class Form4835Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    cash_rent_income: float = 0.0
    crop_share_income: float = 0.0
    expense_feed: float = 0.0
    expense_repairs: float = 0.0
    expense_supplies: float = 0.0
    depreciation: float = 0.0
    net_farm_rental_income: float = 0.0


def compute_4835(year: int, context: Dict) -> Form4835Record:
    rec = Form4835Record()
    rec.year = year
    farm = context.get('farm', {})
    acreage = float(farm.get('acreage', 0.0) or 0.0)
    rent_per = float(farm.get('rent_per_acre', 0.0) or 0.0)
    expenses = float(farm.get('expenses', 0.0) or 0.0)
    crop_share = float(farm.get('crop_share_income', 0.0) or 0.0)

    if acreage <= 0.0 and rent_per <= 0.0 and not crop_share:
        return rec

    rec.cash_rent_income = round(acreage * (rent_per or random.uniform(50.0, 350.0)), 2)
    rec.crop_share_income = round(crop_share, 2)
    # Expenses split
    rec.expense_feed = round((expenses or rec.cash_rent_income * random.uniform(0.05, 0.2)) * random.uniform(0.2, 0.5), 2)
    rec.expense_repairs = round((expenses or rec.cash_rent_income * random.uniform(0.05, 0.2)) * random.uniform(0.1, 0.3), 2)
    rec.expense_supplies = round((expenses or rec.cash_rent_income * random.uniform(0.05, 0.2)) * random.uniform(0.2, 0.5), 2)

    rec.depreciation = round((farm.get('depreciation') or 0.0) or rec.cash_rent_income * random.uniform(0.02, 0.08), 2)
    rec.net_farm_rental_income = round(rec.cash_rent_income + rec.crop_share_income - (rec.expense_feed + rec.expense_repairs + rec.expense_supplies + rec.depreciation), 2)

    context.setdefault('sched_e', {})
    context['sched_e']['farm_rental_income'] = rec.net_farm_rental_income

    return rec


def serialize_4835(rec: Form4835Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_4835(rec: Form4835Record):
    issues = []
    try:
        if rec.cash_rent_income < 0:
            issues.append('cash_rent_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
