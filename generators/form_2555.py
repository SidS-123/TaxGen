from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form2555:
    id: str
    year: int
    foreign_employer_name: str
    foreign_employer_country: str
    foreign_wages: float
    foreign_housing_expenses: float
    foreign_housing_limit: float
    exclusion_amount: float
    housing_exclusion: float
    bona_fide_residence_test_passed: bool
    physical_presence_days: int
    foreign_address: str
    tax_home_country: str


def compute_2555(year: int, context: dict) -> Form2555:
    # Decide probabilistically whether this taxpayer has foreign wages
    if random.random() > 0.07:  # 7% prevalence
        # no foreign income; return a minimal placeholder
        rec = Form2555(id=str(random.randint(1000000, 9999999)), year=year, foreign_employer_name='', foreign_employer_country='', foreign_wages=0.0, foreign_housing_expenses=0.0, foreign_housing_limit=0.0, exclusion_amount=0.0, housing_exclusion=0.0, bona_fide_residence_test_passed=False, physical_presence_days=0, foreign_address='', tax_home_country='')
        return rec

    # realistic ranges
    wages = round(random.uniform(25000.0, 180000.0), 2)
    housing = round(random.uniform(0.0, wages * 0.15), 2)
    # FEIE limit — for simulation, use 2024 ~120k cap (approx)
    feie_limit = float(context.get('policy', {}).get('feie_limit', 120000.0))
    exclusion = round(min(wages, feie_limit), 2)
    housing_limit = round(min(housing, wages * 0.15), 2)
    housing_excl = round(min(housing, housing_limit), 2)

    # physical presence test - 330 days normally
    physical_days = 330 if random.random() < 0.9 else random.randint(180, 330)
    bona_fide = physical_days >= 330 and random.random() < 0.95

    employer = context.get('foreign_employer', {}) or {}
    employer_name = employer.get('name') or f"Foreign Employer {random.randint(1,999)}"
    country = employer.get('country') or random.choice(['Canada', 'UK', 'Germany', 'Australia', 'India'])
    address = employer.get('address') or f"1 {country} St"

    rec = Form2555(id=str(random.randint(1000000, 9999999)), year=year, foreign_employer_name=employer_name, foreign_employer_country=country, foreign_wages=round(wages,2), foreign_housing_expenses=housing, foreign_housing_limit=housing_limit, exclusion_amount=exclusion, housing_exclusion=housing_excl, bona_fide_residence_test_passed=bona_fide, physical_presence_days=physical_days, foreign_address=address, tax_home_country=country)

    # write into context: reduce AGI by exclusion and record housing exclusion
    ctx1040 = context.setdefault('1040', {})
    ctx1040['other_income_adjustments'] = round(ctx1040.get('other_income_adjustments', 0.0) - exclusion, 2)
    ctx1040['agi'] = round((ctx1040.get('agi', 0.0) or 0.0) - exclusion, 2)
    # also provide detail for foreign tax credit calculation
    context.setdefault('foreign', {})['2555'] = asdict(rec)

    return rec


def serialize_2555(rec: Form2555) -> Dict:
    d = asdict(rec)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


def validate_2555(rec: Form2555, context: dict):
    errs = []
    if rec.foreign_wages < 0:
        errs.append('foreign_wages negative')
    if rec.exclusion_amount < 0:
        errs.append('exclusion_amount negative')
    return (len(errs) == 0, errs)
