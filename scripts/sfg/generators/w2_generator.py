from typing import Dict, Any, Optional, List
from datetime import datetime
import random

from sfg.utils.accessor import get_field


def _sum_periods(periods: List[Dict[str, Any]]) -> Dict[str, float]:
    total_gross = 0.0
    total_pre_tax = 0.0
    total_taxable = 0.0
    total_fed = 0.0
    total_social = 0.0
    total_medicare = 0.0

    for p in periods:
        total_gross += float(p.get('gross_pay', 0.0))
        total_pre_tax += float(p.get('pre_tax_deductions', 0.0))
        total_taxable += float(p.get('taxable_wages', 0.0))
        w = p.get('withholdings', {}) or {}
        total_fed += float(w.get('federal', 0.0))
        total_social += float(w.get('social', 0.0))
        total_medicare += float(w.get('medicare', 0.0))

    return {
        'gross': round(total_gross, 2),
        'pre_tax': round(total_pre_tax, 2),
        'taxable': round(total_taxable, 2),
        'federal_withheld': round(total_fed, 2),
        'social_withheld': round(total_social, 2),
        'medicare_withheld': round(total_medicare, 2),
    }


def generate_w2(profile: Any, year: int = None, payroll_periods: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
    """Generate a W-2 dict. If payroll_periods is provided, aggregate them for accuracy.

    payroll_periods: list of per-period dicts produced by PayrollGenerator.generate_periods
    """
    year = year or datetime.now().year
    full_name = get_field(profile, "full_name", "Unknown")
    employer = get_field(profile, "employer", "Employer LLC")
    employer_id = get_field(profile, "employer_id", None) or f"{random.randint(10_000_000,99_999_999)}"

    if payroll_periods:
        sums = _sum_periods(payroll_periods)
        gross_wages = sums['gross']
        taxable = sums['taxable']
        fed = sums['federal_withheld']
        social = sums['social_withheld']
        medicare = sums['medicare_withheld']
    else:
        income = get_field(profile, "income", 40000)
        gross_wages = round(income, 2)
        taxable = gross_wages
        withhold = {
            'federal': round(gross_wages * 0.12, 2),
            'social': round(gross_wages * 0.062, 2),
            'medicare': round(gross_wages * 0.0145, 2),
        }
        fed = withhold['federal']
        social = withhold['social']
        medicare = withhold['medicare']

    # Additional boxes
    retirement_deferrals = get_field(profile, 'retirement_deferrals', 0.0)
    dependent_care = get_field(profile, 'dependent_care', 0.0)

    w2 = {
        "year": year,
        "employer_name": employer,
        "employer_id": employer_id,
        "employee_name": full_name,
        "ssn": get_field(profile, "ssn", "000-00-0000"),
        "wages": gross_wages,
        "taxable_wages": taxable,
        "federal_income_tax_withheld": fed,
        "social_security_wages": gross_wages,
        "social_security_tax_withheld": social,
        "medicare_wages": gross_wages,
        "medicare_tax_withheld": medicare,
        "retirement_deferrals": retirement_deferrals,
        "dependent_care": dependent_care,
        "state": get_field(profile, "state", ""),
        "state_tax_withheld": get_field(profile, 'state_tax_withheld', 0.0),
    }
    return w2


class W2Generator:
    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    def generate(self, profile: Any, year: Optional[int] = None, payroll_periods: Optional[List[Dict[str, Any]]] = None) -> Dict[str, Any]:
        return generate_w2(profile, year=year, payroll_periods=payroll_periods)
