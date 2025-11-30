from dataclasses import dataclass, field, asdict
import random
from datetime import datetime, timedelta
from generators.common import ALL_STATES, compute_state_tax

@dataclass
class CRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_cancellation_of_debt: float = 0.0
    box2_interest: float = 0.0
    box3_date_of_cancellation: str = ""
    box4_identification_of_lender: str = ""
    box5_fed_wh: float = 0.0
    box6_state_tax_withheld: float = 0.0
    box7_state_id: str = ""
    box8_state_income: float = 0.0


def compute_1099_c(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state=True) -> CRecord:
    rec = CRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Cancellation amount
    rec.box1_cancellation_of_debt = round(random.uniform(500, 200000), 2)
    # interest accrued until cancellation
    rec.box2_interest = round(rec.box1_cancellation_of_debt * random.uniform(0.0, 0.06), 2) if random.random() < 0.4 else 0.0

    # date of cancellation within the tax year
    start = datetime(year=year, month=1, day=1)
    end = datetime(year=year, month=12, day=31)
    rec.box3_date_of_cancellation = (start + timedelta(days=random.randint(0, (end-start).days))).strftime("%Y-%m-%d")
    rec.box4_identification_of_lender = random.choice(["Bank of Tests","Acme Collections","National Lenders Co."])

    if random.random() < 0.03:
        rec.box5_fed_wh = round(rec.box1_cancellation_of_debt * random.uniform(0.05, 0.25), 2)

    if allow_state and random.random() < 0.2:
        state = random.choice(ALL_STATES)
        rec.box7_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"
        rec.box8_state_income = rec.box1_cancellation_of_debt
        rec.box6_state_tax_withheld = compute_state_tax(state, rec.box8_state_income)

    return rec


def serialize_c(rec: CRecord):
    d = asdict(rec)
    for k, v in d.items():
        if v is None:
            d[k] = ""
    return d
