from dataclasses import dataclass, field, asdict
import random
from generators.common import ALL_STATES, compute_state_tax

@dataclass
class RRBRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = "Railroad Retirement Board"
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_total_annuities: float = 0.0
    box2_medicare_premiums: float = 0.0
    box3_taxable_amount: float = 0.0
    box4_fed_wh: float = 0.0
    box5_state_tax_withheld: float = 0.0
    box6_state_id: str = ""
    box7_state_income: float = 0.0


def compute_rrb(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state=True) -> RRBRecord:
    rec = RRBRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Total annuities, realistic range
    rec.box1_total_annuities = round(random.uniform(1000, 40000), 2)

    # Medicare premiums (optional)
    rec.box2_medicare_premiums = round(random.uniform(0, 3000), 2) if random.random() < 0.3 else 0.0

    # Taxable amount is annuities minus premiums, biased toward realistic fraction
    net_income = max(0.0, rec.box1_total_annuities - rec.box2_medicare_premiums)
    rec.box3_taxable_amount = round(net_income * random.uniform(0.5, 1.0), 2)

    # Federal withholding (rare)
    if rec.box3_taxable_amount > 0 and random.random() < 0.03:
        rec.box4_fed_wh = round(rec.box3_taxable_amount * random.uniform(0.05, 0.2), 2)

    # State withholding
    if allow_state and random.random() < 0.25:
        state = random.choice(ALL_STATES)
        rec.box6_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"
        rec.box7_state_income = rec.box3_taxable_amount
        rec.box5_state_tax_withheld = compute_state_tax(state, rec.box7_state_income)

    return rec


def serialize_rrb(rec: RRBRecord):
    d = asdict(rec)
    for k, v in d.items():
        if v is None:
            d[k] = ""
        elif isinstance(v, float):
            d[k] = f"{v:.2f}"  # consistent float formatting
    return d
