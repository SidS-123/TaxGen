from dataclasses import dataclass, field, asdict
from typing import Optional
import random
from generators.common import ALL_STATES, fake_ein

@dataclass
class NECRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1_nonemployee_comp: float = 0.0
    box2_direct_sales: bool = False
    box4_federal_withheld: float = 0.0
    box5_state: Optional[str] = None
    box6_state_payer_id: Optional[str] = None
    box7_state_income: Optional[float] = None
    box8_state_tax_withheld: Optional[float] = None


def compute_nec(year, payer_name, payer_tin, recipient_name, recipient_tin, allow_state=True,
                direct_sales_prob=0.02, backup_wh_prob=0.02):
    rec = NECRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # Box 1: ensure many values >= 600 (reporting threshold)
    if random.random() < 0.85:
        amt = random.uniform(600, 80000)
    else:
        amt = random.uniform(50, 599.99)
    rec.box1_nonemployee_comp = round(amt, 2)

    # Box 2: direct sales checkbox (rare ~2%)
    rec.box2_direct_sales = random.random() < direct_sales_prob

    # Box 4: backup withholding (rare ~2%). If set, it's 24% of box1.
    if (not rec.recipient_tin) or (random.random() < (backup_wh_prob/2)) or (random.random() < backup_wh_prob):
        rec.box4_federal_withheld = round(rec.box1_nonemployee_comp * 0.24, 2)
    else:
        rec.box4_federal_withheld = 0.0

    # State reporting optional (~40% of forms)
    if allow_state and random.random() < 0.40:
        state = random.choice(ALL_STATES)
        rec.box5_state = state
        rec.box6_state_payer_id = fake_ein()
        wage_basis = rec.box1_nonemployee_comp
        # for simplicity reuse same STATE_RULES as app-level; caller may accept approximate
        from generators.common import STATE_RULES
        rules = STATE_RULES.get(state, {})
        if "progressive" in rules:
            tax = 0
            for bracket, rate in rules["progressive"]:
                if wage_basis <= bracket:
                    tax = wage_basis * rate
                    break
        elif rules.get("tax_rate") is not None:
            tax = wage_basis * rules["tax_rate"]
        else:
            tax = 0
        rec.box7_state_income = round(wage_basis,2)
        rec.box8_state_tax_withheld = round(tax,2)
    else:
        rec.box5_state = None
        rec.box6_state_payer_id = None
        rec.box7_state_income = None
        rec.box8_state_tax_withheld = None

    return rec


def serialize_nec(rec: NECRecord):
    d = asdict(rec)
    for k,v in d.items():
        if v is None:
            d[k] = ""
    d['box2_direct_sales'] = "TRUE" if rec.box2_direct_sales else "FALSE"
    return d
