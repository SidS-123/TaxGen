from dataclasses import dataclass, asdict
from typing import Dict
import random


@dataclass
class Form8889:
    id: str
    year: int
    hsa_contributions: float
    employer_contributions: float
    deductible_contributions: float
    distributions_total: float
    taxable_distributions: float
    additional_tax: float
    notes: str


def compute_8889(year: int, context: dict) -> Form8889:
    # Collect contributions from HSA 5498-SA records if present
    hsa_section = context.setdefault('hsa', {})
    contribs = 0.0
    employer = 0.0
    for r in hsa_section.get('5498sa', []) or []:
        contribs += float(r.get('contributions', 0.0) or 0.0)
        employer += float(r.get('employer_contributions', 0.0) or 0.0)

    # Also look for any synthetic deposits placed directly in context
    contribs += float(hsa_section.get('contributions_manual', 0.0) or 0.0)
    employer += float(hsa_section.get('employer_manual', 0.0) or 0.0)

    # Distributions (withdrawals) reported elsewhere
    distributions = float(hsa_section.get('distributions', 0.0) or 0.0)

    # Simplified rules to determine taxable distributions: assume most are qualified
    # but a random small portion may be nonqualified to simulate taxable events.
    nonqualified_share = min(0.05, max(0.0, (distributions / (contribs + 1e-6)) * 0.02))
    taxable = round(distributions * nonqualified_share, 2)

    # Additional tax on nonqualified distributions (e.g., 20%) unless over 65/disabled
    # We don't have age here; assume 20% penalty for simulation
    additional_tax = round(taxable * 0.20, 2)

    # Deductible contributions: contributions minus employer contributions
    deductible = max(0.0, round(contribs - employer, 2))

    rec = Form8889(id=str(random.randint(1000000, 9999999)), year=year, hsa_contributions=round(contribs, 2), employer_contributions=round(employer, 2), deductible_contributions=deductible, distributions_total=round(distributions,2), taxable_distributions=taxable, additional_tax=additional_tax, notes='Synthetic 8889')

    # Write into context per conventions
    hsa_section.setdefault('8889', []).append(asdict(rec))
    # register adjustment (deductible HSA contributions reduce AGI)
    context.setdefault('1040', {}).setdefault('adjustments', 0.0)
    context['1040']['adjustments'] = round(context['1040']['adjustments'] + deductible, 2)

    # Also register additional taxes if any
    context.setdefault('1040', {}).setdefault('additional_taxes', 0.0)
    context['1040']['additional_taxes'] = round(context['1040']['additional_taxes'] + additional_tax, 2)

    return rec


def serialize_8889(rec: Form8889) -> Dict:
    d = asdict(rec)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


def validate_8889(rec: Form8889, context: dict):
    errs = []
    if rec.hsa_contributions < 0:
        errs.append('hsa_contributions negative')
    if rec.deductible_contributions < 0:
        errs.append('deductible_contributions negative')
    return (len(errs) == 0, errs)
