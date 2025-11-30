from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form8962:
    id: str
    year: int
    household_income: float
    advance_premium_tax_credit: float
    final_premium_tax_credit: float
    reconciliation_amount: float
    notes: str


def _sum_aptc_from_context(context: dict) -> float:
    total = 0.0
    # common places to look for APTC amounts
    for r in context.get('1095a_records', []) or []:
        # records may supply a monthly total or total_aptc
        total += float(r.get('aptc_total', 0.0) or r.get('aptc', 0.0) or 0.0)
    # also check a top-level insurance/aptc key
    total += float(context.get('insurance', {}).get('aptc_paid', 0.0) or 0.0)
    # fallback to any direct key
    total += float(context.get('aptc_paid', 0.0) or 0.0)
    return round(total, 2)


def compute_8962(year: int, context: dict) -> Form8962:
    # Household income - use AGI as proxy
    household_income = float(context.get('1040', {}).get('agi', 0.0) or 0.0)

    aptc = _sum_aptc_from_context(context)

    # Household size and poverty guideline (FPL)
    household_size = int(context.get('household', {}).get('size') or context.get('person_meta', {}).get('household_size') or 1)
    # Use provided poverty guideline if present, else approximate per-person FPL
    fpl = float(context.get('poverty_guideline') or context.get('poverty_guidelines', {}).get(str(household_size)) or (15000.0 * household_size))

    # Compute income as multiple of FPL
    ipf = household_income / max(1.0, fpl)

    # Build a simple applicable percentage function based on ipf bands
    def applicable_pct_from_ipf(ipf_val: float) -> float:
        # This is a simplified sliding scale for toy simulation
        if ipf_val <= 1.33:
            return 0.02
        if ipf_val <= 1.5:
            return 0.03
        if ipf_val <= 2.0:
            return 0.05
        if ipf_val <= 2.5:
            return 0.07
        if ipf_val <= 3.0:
            return 0.09
        return 0.12

    # Gather monthly premiums list from 1095-A records. Expect either 'monthly_premiums' list or 'monthly_premium' number.
    monthly_premiums = []
    for r in context.get('1095a_records', []) or []:
        if 'monthly_premiums' in r and isinstance(r['monthly_premiums'], (list, tuple)):
            monthly_premiums.extend([float(x or 0.0) for x in r['monthly_premiums']])
        elif 'monthly_premium' in r:
            # assume this is a total or per-month value; if > 1000 treat as total and split
            val = float(r.get('monthly_premium') or 0.0)
            if val > 2000.0:
                # treat as annual total -> distribute evenly
                monthly_premiums.extend([round(val / 12.0, 2)] * 12)
            else:
                monthly_premiums.extend([val] * 12)

    # If still empty, approximate monthly premium as a percent of income
    if not monthly_premiums:
        approx_annual_premium = household_income * 0.06
        monthly_premiums = [round(approx_annual_premium / 12.0, 2)] * 12

    # Ensure we have 12 months (truncate or repeat last)
    if len(monthly_premiums) < 12:
        last = monthly_premiums[-1] if monthly_premiums else (household_income * 0.06 / 12.0)
        monthly_premiums = monthly_premiums + [last] * (12 - len(monthly_premiums))
    elif len(monthly_premiums) > 12:
        monthly_premiums = monthly_premiums[:12]

    # Determine applicable percentage (for simplicity apply same pct every month based on annual ipf)
    appl_pct = applicable_pct_from_ipf(ipf)

    # Expected monthly contribution
    expected_monthly = (household_income * appl_pct) / 12.0

    # Compute monthly PTC and sum
    monthly_credits = [max(0.0, round(p - expected_monthly, 2)) for p in monthly_premiums]
    calculated_credit = round(sum(monthly_credits), 2)

    # Final premium tax credit is capped at total APTC
    final_credit = round(min(calculated_credit, aptc), 2)

    # Reconciliation: positive => taxpayer must repay (APTC > final_credit)
    reconciliation = round(aptc - final_credit, 2)

    rec = Form8962(id=str(random.randint(1000000, 9999999)), year=year, household_income=round(household_income,2), advance_premium_tax_credit=aptc, final_premium_tax_credit=final_credit, reconciliation_amount=reconciliation, notes='Synthetic 8962')

    # Write into context

    context.setdefault('credits', {}).setdefault('ptc', []).append(asdict(rec))

    # Also update 1040.tax_payments to reflect reconciliation: if reconciliation>0 taxpayer owes, so increase net tax due (we subtract from payments)
    context.setdefault('1040', {}).setdefault('tax_payments', 0.0)
    context['1040']['tax_payments'] = round(context['1040']['tax_payments'] - reconciliation, 2)

    # Store the raw reconciliation number and details for clarity
    context['1040']['ptc_reconciliation'] = reconciliation
    context['1040']['ptc_details'] = {
        'appl_pct': appl_pct,
        'expected_annual_contribution': round(expected_monthly * 12.0, 2),
        'calculated_credit': calculated_credit,
        'monthly_credits': monthly_credits,
    }

    return rec


def serialize_8962(rec: Form8962) -> Dict:
    d = asdict(rec)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


def validate_8962(rec: Form8962, context: dict):
    errs = []
    if rec.advance_premium_tax_credit < 0:
        errs.append('advance_premium_tax_credit negative')
    if rec.final_premium_tax_credit < 0:
        errs.append('final_premium_tax_credit negative')
    return (len(errs) == 0, errs)
