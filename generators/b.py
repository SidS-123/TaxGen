# generators/b.py
from dataclasses import dataclass, field
from typing import Optional
import random, uuid
from datetime import datetime, timedelta

from generators.common import ALL_STATES, weighted_state_choice, fake_name, fake_ssn, generate_random_payer

# ------------------------------
# Dataclass for 1099-B
# ------------------------------
@dataclass
class BRecord:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1a_description: str = ""
    box1b_date_acquired: str = ""
    box1c_date_sold: str = ""
    box1d_proceeds: float = 0.0
    box1e_cost_basis: Optional[float] = None
    box2a_gain_loss_type: str = ""
    box2b_wash_sale_loss: Optional[float] = None
    box3_fed_wh: float = 0.0
    box4_noncovered: bool = False
    box5_market_discount: bool = False
    box6_bond_premium: bool = False
    box7_fatca: bool = False
    box8_state: Optional[str] = None
    box9_state_id: Optional[str] = None
    box10_state_tax_withheld: float = 0.0


# ------------------------------
# Compute synthetic 1099-B
# ------------------------------
def compute_1099_b(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state: bool = True) -> BRecord:
    rec = BRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Random security selection
    securities = ["AAPL", "GOOGL", "TSLA", "AMZN", "MSFT", "VTI", "BND", "GLD", "BTC", "ETH"]
    security = random.choice(securities)
    qty = random.randint(1, 500)
    rec.box1a_description = f"{qty} shares {security}"

    # Acquisition date (1-10 years ago)
    start_acq = datetime(year=year-10, month=1, day=1)
    end_acq = datetime(year=year-1, month=12, day=31)
    acq_date = start_acq + timedelta(days=random.randint(0, (end_acq - start_acq).days))
    rec.box1b_date_acquired = acq_date.strftime("%Y-%m-%d")

    # Sale date (within tax year)
    start_sale = datetime(year=year, month=1, day=1)
    end_sale = datetime(year=year, month=12, day=31)
    sold_date = start_sale + timedelta(days=random.randint(0, (end_sale - start_sale).days))
    rec.box1c_date_sold = sold_date.strftime("%Y-%m-%d")

    # Proceeds and basis
    price_per_share = random.uniform(10, 1500)
    rec.box1d_proceeds = round(qty * price_per_share, 2)

    # Basis (allow +/- random gain/loss)
    gain_loss_factor = random.uniform(0.5, 1.5)
    rec.box1e_cost_basis = round(rec.box1d_proceeds * gain_loss_factor, 2)

    # Short-term vs long-term
    holding_days = (sold_date - acq_date).days
    rec.box2a_gain_loss_type = "Long-term" if holding_days >= 365 else "Short-term"

    # Wash sale (rare, 5%)
    rec.box2b_wash_sale_loss = round(random.uniform(0, rec.box1d_proceeds*0.05), 2) if random.random() < 0.05 else None

    # Federal withholding (rare)
    rec.box3_fed_wh = round(random.uniform(0, rec.box1d_proceeds*0.1), 2) if random.random() < 0.02 else 0.0

    # Optional flags
    rec.box4_noncovered = random.random() < 0.1
    rec.box5_market_discount = random.random() < 0.05
    rec.box6_bond_premium = random.random() < 0.05
    rec.box7_fatca = random.random() < 0.01

    # State handling
    if allow_state:
        rec.box8_state = weighted_state_choice()
        rec.box9_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"
        rec.box10_state_tax_withheld = round(rec.box1d_proceeds * random.uniform(0.0, 0.05), 2) if random.random() < 0.15 else 0.0

    return rec


# ------------------------------
# Serialize 1099-B
# ------------------------------
def serialize_b(rec: BRecord):
    d = rec.__dict__.copy()
    for k, v in d.items():
        if v is None:
            d[k] = ""
    return d
