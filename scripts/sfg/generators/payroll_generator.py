from typing import Any, Dict, List, Optional
from datetime import date, datetime, timedelta
import random

from sfg.utils.accessor import get_field
from sfg.tax.withholding import per_period_withholding


def _prorate_annual(annual: float, pay_frequency: str) -> float:
    # pay_frequency: 'monthly', 'semimonthly', 'biweekly', 'weekly'
    if pay_frequency == 'monthly':
        periods = 12
    elif pay_frequency == 'semimonthly':
        periods = 24
    elif pay_frequency == 'biweekly':
        periods = 26
    elif pay_frequency == 'weekly':
        periods = 52
    else:
        periods = 12
    return round(annual / periods, 2)


def _estimate_withholding_per_period(gross: float, pre_tax: float, tax_rate: float) -> Dict[str, float]:
    # Very small per-period withholding estimate: apply marginal rate to taxable wages
    taxable = max(0.0, gross - pre_tax)
    federal = round(taxable * tax_rate, 2)
    social = round(taxable * 0.062, 2)
    medicare = round(taxable * 0.0145, 2)
    return {"federal": federal, "social": social, "medicare": medicare}


def generate_pay_periods(profile: Any, year: int = None, pay_frequency: str = 'biweekly') -> List[Dict[str, Any]]:
    """Generate a list of payroll period dicts for the given profile.

    Each dict contains: period_start, period_end, gross_pay, pre_tax_deductions, taxable_wages, withholdings, net_pay
    """
    year = year or datetime.now().year
    annual = get_field(profile, 'income', 40000)
    dependents = get_field(profile, 'dependents', 0)
    pay_stub_count = {'monthly': 12, 'semimonthly': 24, 'biweekly': 26, 'weekly': 52}.get(pay_frequency, 26)

    per_period_gross = _prorate_annual(annual, pay_frequency)

    # Simple pre-tax deductions: retirement (401k) and health premium
    # Use profile hints if present
    retirement_pct = get_field(profile, 'retirement_pct', 0.05)  # default 5%
    health_pretax = get_field(profile, 'health_pretax', 75.0)  # per period fixed
    retirement_amt = round(per_period_gross * retirement_pct, 2)
    # prefer explicit federal tax rate only as a fallback; by default use marginal estimator
    tax_rate = get_field(profile, 'federal_tax_rate', None)

    periods = []
    start = date(year, 1, 1)
    delta = timedelta(days=14) if pay_frequency == 'biweekly' else timedelta(days=30)

    for i in range(pay_stub_count):
        period_start = start + i * delta
        period_end = period_start + delta - timedelta(days=1)
        pre_tax = round(retirement_amt + health_pretax, 2)
        taxable_est = max(0.0, per_period_gross - pre_tax)
        if tax_rate is None:
            # estimate using marginal brackets by annualizing taxable_est
            periods_per_year = {'monthly': 12, 'semimonthly': 24, 'biweekly': 26, 'weekly': 52}.get(pay_frequency, 26)
            fed = per_period_withholding(taxable_est, periods_per_year)
        else:
            fed = round(taxable_est * tax_rate, 2)

        withhold = _estimate_withholding_per_period(per_period_gross, pre_tax, tax_rate or 0.0)
        # replace federal component with marginal estimate
        withhold['federal'] = fed
        taxable = round(max(0.0, per_period_gross - pre_tax), 2)
        net = round(per_period_gross - pre_tax - withhold['federal'] - withhold['social'] - withhold['medicare'], 2)

        periods.append({
            'period_index': i + 1,
            'period_start': period_start,
            'period_end': period_end,
            'gross_pay': per_period_gross,
            'pre_tax_deductions': pre_tax,
            'taxable_wages': taxable,
            'withholdings': withhold,
            'net_pay': net,
        })

    return periods


class PayrollGenerator:
    def __init__(self, seed: Optional[int] = None):
        if seed is not None:
            random.seed(seed)

    def generate_periods(self, profile: Any, year: Optional[int] = None, pay_frequency: str = 'biweekly'):
        return generate_pay_periods(profile, year=year, pay_frequency=pay_frequency)
