from dataclasses import dataclass, asdict
from typing import List, Dict
import random
import uuid
from generators.prob_config import PROBS


@dataclass
class TrustDistribution:
    institution: str
    country: str
    distribution_amount: float


@dataclass
class Form8891_8901:
    id: str
    year: int
    trust_count: int
    total_distributions: float
    retirement_contributions: float
    distributions: List[TrustDistribution]
    notes: str


def compute_8891_8901(year: int, context: dict) -> Form8891_8901:
    # Simulate foreign trust distributions and foreign retirement activity
    trust_entries = context.get('foreign', {}).get('8938', [])
    distributions: List[TrustDistribution] = []
    total_distributions = 0.0

    # Use some 8938 accounts as trust proxies
    for rec in trust_entries:
        for a in rec.get('foreign_accounts_list', []):
            if a.get('country') in ('Luxembourg', 'Switzerland') and random.random() < PROBS.get('form_8891_8901', {}).get('trust_dist_prob', 0.6):
                amt = round(random.uniform(1000.0, min(50000.0, float(a.get('balance', 0))*0.1)), 2)
                distributions.append(TrustDistribution(institution=a.get('institution', 'Foreign Trust'), country=a.get('country', 'Unknown'), distribution_amount=amt))
                total_distributions += amt

    # Retirement contributions: some filers contribute to foreign plans
    retirement_contributions = round(random.uniform(0.0, 10000.0) if random.random() < PROBS.get('form_8891_8901', {}).get('retirement_contrib_prob', 0.35) else 0.0, 2)

    # If no distributions found, occasionally fabricate a small trust distribution
    if not distributions and random.random() < PROBS.get('form_8891_8901', {}).get('fabricate_small_dist_prob', 0.15):
        amt = round(random.uniform(500.0, 5000.0), 2)
        distributions.append(TrustDistribution(institution='Synthetic Trust', country='Luxembourg', distribution_amount=amt))
        total_distributions += amt

    rec = Form8891_8901(id=str(uuid.uuid4()), year=year, trust_count=len(distributions), total_distributions=round(total_distributions, 2), retirement_contributions=retirement_contributions, distributions=distributions, notes='Synthetic 8891/8901')

    # persist to context
    context.setdefault('foreign', {}).setdefault('trusts', []).append(asdict(rec))
    return rec


def serialize_8891_8901(rec: Form8891_8901) -> Dict:
    d = asdict(rec)
    d['total_distributions'] = f"{rec.total_distributions:.2f}"
    d['retirement_contributions'] = f"{rec.retirement_contributions:.2f}"
    d['distributions_summary'] = '; '.join([f"{d.institution}[{d.country}]={d.distribution_amount:.2f}" for d in rec.distributions])
    d.pop('distributions', None)
    return d


def validate_8891_8901(rec: Form8891_8901, context: dict):
    errs = []
    if rec.total_distributions < 0:
        errs.append('total_distributions negative')
    return (len(errs) == 0, errs)
