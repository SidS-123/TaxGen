from dataclasses import dataclass, field, asdict
import random
from generators.common import ALL_STATES, compute_state_tax

@dataclass
class RRB_R_Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = "Railroad Retirement Board"
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_gross_distribution: float = 0.0
    box2a_taxable_amount: float = 0.0
    box4_fed_wh: float = 0.0
    box6_distribution_code: str = ""
    box8_state_tax_withheld: float = 0.0
    box9_state_id: str = ""
    box10_state_distribution: float = 0.0


def compute_rrb_r(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state=True) -> RRB_R_Record:
    rec = RRB_R_Record()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Gross distribution
    rec.box1_gross_distribution = round(random.uniform(0, 120000), 2)

    # Taxable amount (realistic bias: usually high proportion is taxable)
    rec.box2a_taxable_amount = round(rec.box1_gross_distribution * random.uniform(0.5, 1.0), 2)

    # Federal withholding (only if taxable amount > 0)
    if rec.box2a_taxable_amount > 0 and random.random() < 0.04:
        rec.box4_fed_wh = round(rec.box2a_taxable_amount * random.uniform(0.05, 0.2), 2)

    # Distribution code (common RRB codes)
    rec.box6_distribution_code = random.choice(['A','B','G','H','J','P','R'])

    # State withholding
    if allow_state and random.random() < 0.25:
        state = random.choice(ALL_STATES)
        rec.box9_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"
        rec.box10_state_distribution = rec.box2a_taxable_amount
        rec.box8_state_tax_withheld = compute_state_tax(state, rec.box10_state_distribution)

    return rec


def serialize_rrb_r(rec: RRB_R_Record):
    d = asdict(rec)
    for k, v in d.items():
        if v is None:
            d[k] = ""
        elif isinstance(v, float):
            d[k] = f"{v:.2f}"  # consistent float formatting for CSV
    return d
