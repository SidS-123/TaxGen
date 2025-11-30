from dataclasses import dataclass, field, asdict
import random
from generators.common import ALL_STATES, compute_state_tax

@dataclass
class SARecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_distributions: float = 0.0
    box2_earnings_on_excess_contributions: float = 0.0
    box3_fed_wh: float = 0.0
    box4_medical_expenses: float = 0.0
    box5_state_tax_withheld: float = 0.0
    box6_state_id: str = ""
    box7_state_income: float = 0.0


def compute_1099_sa(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state=True) -> SARecord:
    rec = SARecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Distributions
    rec.box1_distributions = round(random.uniform(0, 30000), 2) if random.random() < 0.6 else 0.0
    # Earnings on excess contributions
    rec.box2_earnings_on_excess_contributions = round(random.uniform(0, 2000), 2) if random.random() < 0.2 else 0.0
    # Medical expenses reported
    rec.box4_medical_expenses = round(random.uniform(0, 10000), 2) if random.random() < 0.1 else 0.0

    # Federal withholding (rare)
    total_taxable = rec.box1_distributions + rec.box2_earnings_on_excess_contributions
    if total_taxable > 0 and random.random() < 0.04:
        rec.box3_fed_wh = round(total_taxable * random.uniform(0.05, 0.2), 2)

    # State withholding (optional)
    if allow_state and random.random() < 0.3:
        state = random.choice(ALL_STATES)
        rec.box6_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"
        rec.box7_state_income = round(total_taxable, 2)
        rec.box5_state_tax_withheld = compute_state_tax(state, rec.box7_state_income)

    return rec


def serialize_sa(rec: SARecord):
    d = asdict(rec)
    for k, v in d.items():
        if v is None:
            d[k] = ""
        elif isinstance(v, float):
            d[k] = f"{v:.2f}"  # consistent formatting
    return d
