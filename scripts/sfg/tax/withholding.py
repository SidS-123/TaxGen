from typing import List, Tuple

Bracket = Tuple[float, float]  # (upper_bound, rate)


def _default_single_filer_brackets() -> List[Bracket]:
    # Simplified 2024-like brackets (upper bound, marginal rate)
    # Note: these are approximate and for synthetic withholding only.
    return [
        (11000, 0.10),
        (44725, 0.12),
        (95375, 0.22),
        (182100, 0.24),
        (231250, 0.32),
        (578125, 0.35),
        (float('inf'), 0.37),
    ]


def annual_tax_from_taxable(annual_taxable: float, brackets: List[Bracket] = None) -> float:
    brackets = brackets or _default_single_filer_brackets()
    tax = 0.0
    lower = 0.0
    remaining = annual_taxable
    for upper, rate in brackets:
        band = upper - lower
        if annual_taxable > upper:
            taxable_in_band = band
        else:
            taxable_in_band = max(0.0, annual_taxable - lower)
        if taxable_in_band > 0:
            tax += taxable_in_band * rate
        lower = upper
        if annual_taxable <= upper:
            break
    return round(tax, 2)


def per_period_withholding(taxable_period_amount: float, periods_per_year: int = 26, brackets: List[Bracket] = None) -> float:
    """Estimate per-period federal withholding by annualizing the taxable amount and dividing the annual tax into periods.

    This is a common employer approach: annualize current pay to estimate annual tax, then prorate.
    """
    annualized = taxable_period_amount * periods_per_year
    annual_tax = annual_tax_from_taxable(annualized, brackets=brackets)
    per_period = round(annual_tax / periods_per_year, 2)
    return per_period
