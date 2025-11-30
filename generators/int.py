from dataclasses import dataclass, field, asdict
from typing import Optional
import random
from generators.common import STATE_RULES, fake_ein, PAYER_NAMES

COUNTRY_POOL = ["Canada","United Kingdom","Germany","Ireland","Japan","Mexico","Various"]

@dataclass
class INTRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_interest: float = 0.0
    box2_early_withdrawal: float = 0.0
    box3_savings_treasury: float = 0.0
    box4_fed_wh: float = 0.0
    box5_investment_expenses: float = 0.0
    box6_foreign_tax: float = 0.0
    box7_foreign_country: str = ""
    box8_tax_exempt_interest: float = 0.0
    box9_private_activity: float = 0.0
    box10_market_discount: float = 0.0
    box11_bond_premium_taxable: float = 0.0
    box12_bond_premium_exempt: float = 0.0
    box13_bond_premium_treasury: float = 0.0
    box14_cusip: str = ""
    box15_state: str = ""
    box16_state_id: str = ""
    box17_state_tax_withheld: float = 0.0
    required_by_irs: bool = False
    notes: str = ""


def generate_random_payer():
    name = random.choice(PAYER_NAMES)
    ein = fake_ein()
    return name, ein


def compute_1099_int(year, payer_name, payer_tin, recipient_name, recipient_tin,
                     *,
                     interest_profile="bank",  # "bank", "broker", "treasury"
                     early_withdrawal_prob=0.03,
                     treasury_prob=0.08,
                     backup_wh_prob=0.015,
                     foreign_tax_prob=0.02,
                     tax_exempt_prob=0.12,
                     private_activity_prob=0.02,
                     investor_mode=False,
                     allow_state=True):
    rec = INTRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin or ""

    # Determine base Box1 distribution by profile
    if interest_profile == "treasury":
        box1 = max(0.0, random.gauss(1200, 1800))
    elif interest_profile == "broker":
        box1 = max(0.0, random.gauss(9000, 20000))
    else:  # bank retail
        box1 = max(0.0, random.gauss(1100, 2500))
    box1 = round(min(max(box1, 0.0), 500000), 2)
    rec.box1_interest = box1

    # Box3: savings bonds / treasury interest
    if random.random() < treasury_prob or interest_profile == "treasury":
        b3 = round(box1 * random.uniform(0.2, 0.9), 2)
        rec.box3_savings_treasury = b3
    else:
        rec.box3_savings_treasury = 0.0

    # Box2: early withdrawal penalty (small chance)
    if random.random() < early_withdrawal_prob:
        rec.box2_early_withdrawal = round(min(rec.box1_interest, random.uniform(1, rec.box1_interest * 0.05)), 2)
    else:
        rec.box2_early_withdrawal = 0.0

    # Box8: tax-exempt interest (muni bonds)
    if random.random() < tax_exempt_prob or (investor_mode and random.random() < 0.25):
        te = round(random.uniform(50, min(20000, rec.box1_interest * 2 + 5000)), 2)
        rec.box8_tax_exempt_interest = te
        if random.random() < private_activity_prob:
            pa = round(min(te, random.uniform(1, te)), 2)
            rec.box9_private_activity = pa
        else:
            rec.box9_private_activity = 0.0
    else:
        rec.box8_tax_exempt_interest = 0.0
        rec.box9_private_activity = 0.0

    # Boxes 10-13 market discount / bond premium: rare unless investor_mode
    if investor_mode and random.random() < 0.08:
        rec.box10_market_discount = round(random.uniform(1, min(5000, rec.box1_interest * 0.2)), 2)
        rec.box11_bond_premium_taxable = round(random.uniform(0, min(3000, rec.box1_interest * 0.1)), 2)
    else:
        rec.box10_market_discount = 0.0
        rec.box11_bond_premium_taxable = 0.0
    rec.box12_bond_premium_exempt = 0.0
    rec.box13_bond_premium_treasury = 0.0

    # Box6/7 foreign tax and country
    if random.random() < foreign_tax_prob:
        rec.box6_foreign_tax = round(min(rec.box1_interest * random.uniform(0.01, 0.1), rec.box1_interest), 2)
        rec.box7_foreign_country = random.choice(COUNTRY_POOL)
    else:
        rec.box6_foreign_tax = 0.0
        rec.box7_foreign_country = ""

    # Box4 backup withholding
    tin_bad = (not rec.recipient_tin) or (random.random() < (backup_wh_prob/2))
    if tin_bad or (random.random() < backup_wh_prob):
        rec.box4_fed_wh = round(rec.box1_interest * 0.24, 2)
        rec.notes = "Backup withholding (simulated)"
    else:
        rec.box4_fed_wh = 0.0

    # Box14 CUSIP
    if (rec.box3_savings_treasury > 0) or (rec.box8_tax_exempt_interest > 0 and random.random() < 0.25) or investor_mode:
        chars = '0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ'
        rec.box14_cusip = ''.join(random.choice(chars) for _ in range(9))
    else:
        rec.box14_cusip = ""

    # State reporting (15-17)
    if allow_state and random.random() < 0.35:
        from generators.common import weighted_state_choice
        state = weighted_state_choice()
        rec.box15_state = state
        rec.box16_state_id = fake_ein()
        taxable_basis = rec.box1_interest
        rules = STATE_RULES.get(state, {})
        if "progressive" in rules:
            tax = 0
            for bracket, rate in rules["progressive"]:
                if taxable_basis <= bracket:
                    tax = taxable_basis * rate
                    break
        elif rules.get("tax_rate") is not None:
            tax = taxable_basis * rules["tax_rate"]
        else:
            tax = 0.0
        if rec.box3_savings_treasury > 0 and interest_profile == "treasury":
            rec.box17_state_tax_withheld = 0.0
        else:
            rec.box17_state_tax_withheld = round(min(tax, taxable_basis), 2)
    else:
        rec.box15_state = ""
        rec.box16_state_id = ""
        rec.box17_state_tax_withheld = 0.0

    rec.required_by_irs = (rec.box1_interest >= 10.0) or (rec.box3_savings_treasury >= 10.0) or (rec.box8_tax_exempt_interest >= 10.0) or (rec.box4_fed_wh > 0)

    if rec.box9_private_activity > 0 and rec.box8_tax_exempt_interest < rec.box9_private_activity:
        rec.box9_private_activity = rec.box8_tax_exempt_interest
    if rec.box6_foreign_tax > 0 and not rec.box7_foreign_country:
        rec.box7_foreign_country = "Various"

    return rec


def serialize_int(rec: INTRecord):
    d = asdict(rec)
    for k,v in d.items():
        if v is None:
            d[k] = ""
        if isinstance(v, bool):
            d[k] = "TRUE" if v else "FALSE"
    return d
