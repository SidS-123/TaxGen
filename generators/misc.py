from dataclasses import dataclass, field, asdict
import random, json
from generators.common import fake_name, fake_ssn, generate_random_payer, ALL_STATES, compute_state_tax

@dataclass
class MiscRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_rents: float = 0.0
    box2_royalties: float = 0.0
    box3_other_income: float = 0.0
    box4_fed_wh: float = 0.0
    box5_fishing_proceeds: float = 0.0
    box6_medical_healthcare: float = 0.0
    box7_nonemployee_comp: float = 0.0
    box8_substitute_payments: float = 0.0
    box9_direct_sales: float = 0.0
    box10_crop_insurance: float = 0.0
    box11_fees: float = 0.0
    box12_excess_gov_pay: float = 0.0
    box13_state: str = ""
    box14_state_id: str = ""
    box15_state_income: float = 0.0
    box16_state_tax_withheld: float = 0.0


def compute_1099_misc(year: int, payer_name: str, payer_tin: str, recipient_name: str, recipient_tin: str, allow_state=True) -> MiscRecord:
    rec = MiscRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Random amounts
    rec.box1_rents = round(random.uniform(0,20000),2) if random.random()<0.3 else 0
    rec.box2_royalties = round(random.uniform(0,5000),2) if random.random()<0.2 else 0
    rec.box3_other_income = round(random.uniform(0,20000),2) if random.random()<0.4 else 0
    rec.box4_fed_wh = round((rec.box1_rents + rec.box2_royalties + rec.box3_other_income) * random.uniform(0.05,0.15),2) if random.random()<0.05 else 0
    rec.box5_fishing_proceeds = round(random.uniform(0,1000),2) if random.random()<0.05 else 0
    rec.box6_medical_healthcare = round(random.uniform(0,2000),2) if random.random()<0.05 else 0
    rec.box7_nonemployee_comp = round(random.uniform(0,50000),2) if random.random()<0.5 else 0
    rec.box8_substitute_payments = round(random.uniform(0,2000),2) if random.random()<0.02 else 0
    rec.box9_direct_sales = round(random.uniform(0,5000),2) if random.random()<0.01 else 0
    rec.box10_crop_insurance = round(random.uniform(0,5000),2) if random.random()<0.05 else 0
    rec.box11_fees = round(random.uniform(0,3000),2) if random.random()<0.1 else 0
    rec.box12_excess_gov_pay = round(random.uniform(0,1000),2) if random.random()<0.05 else 0

    # State
    state = random.choice(ALL_STATES) if allow_state else ""
    rec.box13_state = state
    rec.box14_state_id = fake_ssn() if allow_state else ""
    taxable_amount = sum([
        rec.box1_rents, rec.box2_royalties, rec.box3_other_income, rec.box5_fishing_proceeds,
        rec.box6_medical_healthcare, rec.box7_nonemployee_comp, rec.box8_substitute_payments,
        rec.box9_direct_sales, rec.box10_crop_insurance, rec.box11_fees, rec.box12_excess_gov_pay
    ])
    rec.box15_state_income = round(taxable_amount,2)
    rec.box16_state_tax_withheld = compute_state_tax(state, taxable_amount) if allow_state else 0.0

    return rec


def serialize_misc(rec: MiscRecord):
    d = asdict(rec)
    # normalize None
    for k,v in d.items():
        if v is None:
            d[k] = ""
    return d
