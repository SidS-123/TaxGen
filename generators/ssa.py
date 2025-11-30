from dataclasses import dataclass, field, asdict
import random
from generators.common import ALL_STATES, compute_state_tax

@dataclass
class SSARecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = "Social Security Admin"
    payer_tin: str = ""  # SSA doesn't use payer EIN the same way, leave blank or simulated
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_total_social_security_benefits: float = 0.0
    box2_total_medicare_premiums: float = 0.0
    box3_net_benefit: float = 0.0
    box4_fed_wh: float = 0.0
    box5_state_tax_withheld: float = 0.0
    box6_state_id: str = ""
    box7_state_income: float = 0.0


def compute_ssa(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state=True) -> SSARecord:
    rec = SSARecord()
    rec.year = year
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Total Social Security benefits
    rec.box1_total_social_security_benefits = round(random.uniform(500, 30000), 2)
    # Medicare premiums (optional)
    rec.box2_total_medicare_premiums = round(random.uniform(0, 5000), 2) if random.random() < 0.3 else 0.0
    # Net benefit
    rec.box3_net_benefit = round(rec.box1_total_social_security_benefits - rec.box2_total_medicare_premiums, 2)

    # Federal withholding (rare)
    if rec.box3_net_benefit > 0 and random.random() < 0.02:
        rec.box4_fed_wh = round(rec.box3_net_benefit * random.uniform(0.05, 0.2), 2)

    # State withholding (optional)
    if allow_state and random.random() < 0.25:
        state = random.choice(ALL_STATES)
        rec.box6_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"
        rec.box7_state_income = rec.box3_net_benefit
        rec.box5_state_tax_withheld = compute_state_tax(state, rec.box7_state_income)

    return rec


def serialize_ssa(rec: SSARecord):
    d = asdict(rec)
    for k, v in d.items():
        if v is None:
            d[k] = ""
        elif isinstance(v, float):
            d[k] = f"{v:.2f}"  # consistent formatting for CSV or JSON
    return d
