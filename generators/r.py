from dataclasses import dataclass, field, asdict
import random
from typing import Optional
from generators.common import ALL_STATES, compute_state_tax

@dataclass
class RRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_gross_distribution: float = 0.0
    box2a_taxable_amount: float = 0.0
    box2b_fed_wh: float = 0.0
    box4_fed_wh: float = 0.0
    box5_employee_contributions: float = 0.0
    box6a_distribution_code: str = ""
    box7_fed_wh: float = 0.0
    box8_state_tax_withheld: float = 0.0
    box9_state_id: str = ""
    box10_state_distribution: float = 0.0

def compute_1099_r(year: int, payer_name: str, payer_tin: str,
                    recipient_name: str, recipient_tin: str,
                    allow_state=True) -> RRecord:
    rec = RRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # --- Gross Distribution ---
    rec.box1_gross_distribution = round(random.uniform(500, 150000), 2)

    # --- Taxable Amount (Box 2a) ---
    if random.random() < 0.8:
        rec.box2a_taxable_amount = round(rec.box1_gross_distribution * random.uniform(0.3, 1.0), 2)
    else:
        rec.box2a_taxable_amount = 0.0

    # --- Federal Withholding ---
    if rec.box2a_taxable_amount > 0 and random.random() < 0.06:
        rec.box2b_fed_wh = round(rec.box2a_taxable_amount * random.uniform(0.05, 0.25), 2)

    # --- Distribution Codes ---
    # Common IRS codes for 1099-R
    codes = ['A','B','G','H','J','L','P','Q','R','S','T']
    rec.box6a_distribution_code = random.choice(codes)

    # Rare extra federal withholding
    if random.random() < 0.03:
        rec.box4_fed_wh = round(rec.box1_gross_distribution * random.uniform(0.01, 0.1), 2)

    # Employee contributions (Box 5)
    rec.box5_employee_contributions = round(random.uniform(0, 20000), 2) if random.random() < 0.2 else 0.0

    # --- State Tax ---
    if allow_state and random.random() < 0.35:
        state = random.choice(ALL_STATES)
        rec.box9_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"
        rec.box10_state_distribution = rec.box2a_taxable_amount
        rec.box8_state_tax_withheld = compute_state_tax(state, rec.box10_state_distribution)

    return rec

def serialize_r(rec: RRecord):
    d = asdict(rec)
    for k, v in d.items():
        if v is None:
            d[k] = ""
        elif isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d
