# generators/k.py
from dataclasses import dataclass, field, asdict
import random
from generators.common import fake_name, fake_ssn, generate_random_payer, ALL_STATES, compute_state_tax

@dataclass
class KRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1a_gross: float = 0.0
    box1b_gross: float = 0.0
    box2_merchant_category_code: str = ""
    box3_number_of_transactions: int = 0
    box4_fed_wh: float = 0.0
    box5_state: str = ""
    box6_state_id: str = ""
    box7_state_tax_withheld: float = 0.0

def compute_1099_k(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state=True) -> KRecord:
    rec = KRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    rec.box1a_gross = round(random.uniform(600, 150000),2)
    rec.box1b_gross = rec.box1a_gross if random.random()<0.5 else 0.0
    rec.box2_merchant_category_code = str(random.randint(1000, 9999)) if random.random()<0.2 else ""
    rec.box3_number_of_transactions = random.randint(1,500) if random.random()<0.5 else 0
    rec.box4_fed_wh = round(rec.box1a_gross * random.uniform(0.01,0.05),2) if random.random()<0.02 else 0

    if allow_state:
        state = random.choice(ALL_STATES)
        rec.box5_state = state
        rec.box6_state_id = fake_ssn()
        rec.box7_state_tax_withheld = compute_state_tax(state, rec.box1a_gross)
    return rec

def serialize_k(rec: KRecord):
    d = asdict(rec)
    # normalize None
    for k,v in d.items():
        if v is None:
            d[k] = ""
    return d
