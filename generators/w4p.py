# generators/w4p.py
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict
import random
from generators.common import fake_ssn, fake_ein

@dataclass
class W4PRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    employee_name: str = ""
    ssn: str = ""
    address: Dict[str,str] = field(default_factory=dict)
    filing_status: str = "single"   # single, married, head_of_household, married_separately
    dependents_amount: float = 0.0
    other_income: float = 0.0      # annual other income used for withholding calc
    deductions_exceed_standard: float = 0.0
    extra_withholding_per_payment: float = 0.0
    claim_exempt: bool = False
    multiple_pensions: bool = False
    withholding_percentage: Optional[float] = None
    reduce_withholding_reason: Optional[str] = None

def generate_w4p() -> W4PRecord:
    rec = W4PRecord()
    rec.employee_name = __import__('generators.common').common.fake_name() if False else " ".join([__import__('random').choice(["Alex","Taylor","Jordan","Casey"]), __import__('random').choice(["Smith","Jones","Taylor"])])
    rec.ssn = fake_ssn()

    rec.address = {
        "street": f"{random.randint(1,9999)} Retirement Rd",
        "city": random.choice(["Sun City","Palm Beach","Austin","Seattle"]),
        "state": random.choice(["FL","AZ","CA","TX","NC"]),
        "zip": f"{random.randint(10000,99999)}"
    }

    # filing status weights
    rec.filing_status = random.choices(
        ["single","married","head_of_household","married_separately"],
        weights=[0.50,0.35,0.10,0.05], k=1
    )[0]

    # dependents / credits
    if rec.filing_status in ("married","head_of_household"):
        rec.dependents_amount = round(random.uniform(2000,8000),2) if random.random() < 0.6 else 0.0
    else:
        rec.dependents_amount = round(random.uniform(0,4000),2) if random.random() < 0.4 else 0.0

    # other income (social security, investments, wages)
    rec.other_income = round(random.uniform(0,25000),2) if random.random() < 0.6 else 0.0

    # deductions
    if random.random() < 0.25:
        rec.deductions_exceed_standard = round(random.uniform(1000,20000),2)

    # multiple pensions
    rec.multiple_pensions = random.random() < 0.2

    # extra withholding per payment
    if random.random() < 0.30:
        rec.extra_withholding_per_payment = round(random.uniform(10,400),2)

    # withholding percentage mode (some employers)
    if random.random() < 0.12 and not rec.claim_exempt:
        rec.withholding_percentage = round(random.uniform(5.0,25.0),2)
        # payrolls with percent mode typically do not allow per-payment extras
        rec.extra_withholding_per_payment = 0.0

    # claim exempt (rare, obey conditions)
    if random.random() < 0.05 and rec.other_income < 5000:
        rec.claim_exempt = True
        rec.extra_withholding_per_payment = 0.0
        rec.withholding_percentage = None

    # reduce reason
    if rec.withholding_percentage and random.random() < 0.4:
        rec.reduce_withholding_reason = random.choice(["Low income", "Pension below threshold", "Married filing jointly"])

    return rec

def serialize_w4p(rec: W4PRecord) -> Dict[str,str]:
    d = asdict(rec)
    # normalize None -> empty string
    # flatten address
    addr = d.get('address') or {}
    if isinstance(addr, dict):
        d['address'] = f"{addr.get('street','')}, {addr.get('city','')}, {addr.get('state','')}, {addr.get('zip','')}"

    for k,v in list(d.items()):
        if v is None:
            d[k] = ""
        # booleans and numbers to clear formats
        if isinstance(v, bool):
            d[k] = "Y" if v else "N"
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d

def validate_w4p(rec: W4PRecord):
    errors = []
    if rec.claim_exempt and rec.other_income > 5000:
        errors.append("claim_exempt true while other_income > 5000")
    if rec.withholding_percentage is not None and rec.extra_withholding_per_payment > 0:
        # payrolls typically do not allow percentage mode with extra per-payment
        errors.append("withholding_percentage present and extra_withholding_per_payment > 0 — incompatible")
    return (len(errors) == 0, errors)
