from dataclasses import dataclass, asdict
from typing import Dict, List
import random
import uuid
from generators.prob_config import PROBS


@dataclass
class PFICDistribution:
    year: int
    ordinary_amount: float
    qualified_dividend: float
    excess_distribution: float
    tax_on_distribution: float


@dataclass
class Form8621:
    id: str
    year: int
    pfic_found: bool
    candidate_sources: List[Dict]
    distributions: List[PFICDistribution]
    total_excess_tax: float
    total_interest: float
    total_tax: float
    notes: str


def compute_8621(year: int, context: dict) -> Form8621:
    candidates = list(context.get('pfic_candidates', []))
    # also scan 8938 entries for large foreign_stock_value
    for entry in context.get('foreign', {}).get('8938', []):
        if entry.get('foreign_stock_value', 0) and entry['foreign_stock_value'] > PROBS.get('form_8621', {}).get('scan_threshold', 10000.0):
            candidates.append({'source': '8938', 'stock_value': entry['foreign_stock_value']})

    # If still no explicit candidates, occasionally fabricate a candidate to avoid sparse outputs
    if not candidates:
        import random
        if random.random() < PROBS.get('form_8621', {}).get('fabricate_candidate_prob', 0.05):
            # create a small synthetic candidate
            synth_val = round(random.uniform(5000.0, 30000.0), 2)
            candidates.append({'source': 'synthetic', 'stock_value': synth_val})

    if not candidates:
        rec = Form8621(id=str(uuid.uuid4()), year=year, pfic_found=False, candidate_sources=[], distributions=[], total_excess_tax=0.0, total_interest=0.0, total_tax=0.0, notes='No PFIC candidates detected')
        # store placeholder
        context.setdefault('foreign', {}).setdefault('8621', []).append(asdict(rec))
        return rec

    distributions = []
    total_excess_tax = 0.0
    total_interest = 0.0
    total_tax = 0.0

    # Marginal tax rate approximation
    agi = context.get('1040', {}).get('agi', 60000.0)
    if agi < 40000:
        mtr = 0.12
    elif agi < 100000:
        mtr = 0.22
    else:
        mtr = 0.28

    for c in candidates:
        stock_val = float(c.get('stock_value', c.get('stock_value', 0.0)))
        # simulate a small distribution event relative to holding
        ordinary = round(random.uniform(0.02, 0.06) * stock_val, 2) if stock_val > 0 else round(random.uniform(50.0, 500.0), 2)
        qualified = round(ordinary * random.choice([0.0, 0.15, 0.25]), 2)
        # Excess distribution that triggers the PFIC regime (simplified)
        excess = round(max(0.0, ordinary - (stock_val * 0.01)), 2)

        # Tax and deemed-paid computations (simplified):
        tax_on_distribution = round((ordinary - qualified) * mtr + qualified * 0.15, 2)
        excess_tax = round(excess * 0.15, 2)
        interest = round(excess_tax * 0.05, 2)

        total_excess_tax += excess_tax
        total_interest += interest
        total_tax += tax_on_distribution + excess_tax + interest

        distributions.append(PFICDistribution(year=year, ordinary_amount=ordinary, qualified_dividend=qualified, excess_distribution=excess, tax_on_distribution=tax_on_distribution))

    # update context with computed PFIC burden
    context.setdefault('foreign', {}).setdefault('8621', []).append(asdict(Form8621(id=str(uuid.uuid4()), year=year, pfic_found=True, candidate_sources=candidates, distributions=[asdict(d) for d in distributions], total_excess_tax=round(total_excess_tax,2), total_interest=round(total_interest,2), total_tax=round(total_tax,2), notes='Synthetic PFIC computations')))

    # add to 1040 additional taxes
    context.setdefault('1040', {}).setdefault('additional_taxes', 0.0)
    context['1040']['additional_taxes'] += round(total_tax,2)

    result = Form8621(id=str(uuid.uuid4()), year=year, pfic_found=True, candidate_sources=candidates, distributions=distributions, total_excess_tax=round(total_excess_tax,2), total_interest=round(total_interest,2), total_tax=round(total_tax,2), notes='Synthetic PFIC computations')
    return result


def serialize_8621(rec: Form8621) -> Dict:
    d = asdict(rec)
    # stringify numeric values for CSVs
    for k, v in list(d.items()):
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
        if isinstance(v, list) and k == 'distributions':
            # create a compact summary
            d[k] = "; ".join([f"yr{d['year']} ord={d['ordinary_amount']:.2f} qual={d['qualified_dividend']:.2f} excess={d['excess_distribution']:.2f} tax={d['tax_on_distribution']:.2f}" for d in v])
    return d


def validate_8621(rec: Form8621, context: dict):
    errs = []
    if rec.total_tax < 0:
        errs.append('total_tax negative')
    if rec.total_excess_tax < 0:
        errs.append('total_excess_tax negative')
    return (len(errs) == 0, errs)
