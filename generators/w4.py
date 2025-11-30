# generators/w4.py
from dataclasses import dataclass, field, asdict
from typing import Optional, Dict
import random
from datetime import date, timedelta
from generators.common import fake_ssn, fake_ein

@dataclass
class W4Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    first_name: str = ""
    last_name: str = ""
    ssn: str = ""
    address: Dict[str,str] = field(default_factory=dict)
    filing_status: str = "single"  # single, married, head_of_household, married_separately
    multiple_jobs: bool = False
    dependents_claimed: float = 0.0
    other_income: float = 0.0
    deductions: float = 0.0
    extra_withholding: float = 0.0
    employer_name: str = ""
    employer_ein: str = ""
    hire_date: str = ""  # YYYY-MM-DD

def generate_w4() -> W4Record:
    rec = W4Record()
    names = __import__('generators.common').common.fake_name() if False else "John Doe".split()
    rec.first_name = random.choice(["Alex","Taylor","Jamie","Casey","Jordan","Morgan"])
    rec.last_name = random.choice(["Smith","Johnson","Williams","Brown","Jones"])
    rec.ssn = fake_ssn()
    rec.address = {
        "street": f"{random.randint(1,9999)} Work St",
        "city": random.choice(["Los Angeles","Chicago","Houston","Miami","Boston"]),
        "state": random.choice(["CA","IL","TX","FL","MA"]),
        "zip": f"{random.randint(10000,99999)}"
    }

    rec.filing_status = random.choices(
        ["single","married","head_of_household","married_separately"],
        weights=[0.54,0.29,0.14,0.03], k=1
    )[0]

    # multiple jobs: higher for married households
    rec.multiple_jobs = random.random() < (0.45 if rec.filing_status == "married" else 0.30)

    # dependents claimed
    if rec.filing_status in ("married","head_of_household"):
        rec.dependents_claimed = round(random.uniform(2000,12000),2)
    else:
        rec.dependents_claimed = round(random.uniform(0,4000),2) if random.random() < 0.6 else 0.0

    # step 4a other income
    rec.other_income = round(random.uniform(0,18000),2) if random.random() < 0.45 else 0.0

    # step 4b deductions (itemizers)
    if random.random() < 0.20:
        rec.deductions = round(random.uniform(2000,28000),2)
    else:
        rec.deductions = 0.0

    # extra withholding
    rec.extra_withholding = round(random.uniform(5,150),2) if random.random() < 0.25 else 0.0

    # employer
    rec.employer_name = random.choice(["Acme Testing Inc.","Summit Solutions LLC","SilverStar Retail Group"])
    rec.employer_ein = fake_ein()
    # hire date last 0-5 years
    days_back = random.randint(0, 5*365)
    hire_dt = date.today() - timedelta(days=days_back)
    rec.hire_date = hire_dt.strftime("%Y-%m-%d")

    # adjust dependents if multiple_jobs true
    if rec.multiple_jobs and rec.dependents_claimed > 0:
        rec.dependents_claimed = round(rec.dependents_claimed * 0.7, 2)  # reduce ~30%

    # cap dependents by filing status
    max_deps = 2 if rec.filing_status == "single" else 5
    if rec.dependents_claimed > max_deps * 2000:
        rec.dependents_claimed = round(max_deps * 2000 * random.uniform(0.6,1.0),2)

    return rec

def serialize_w4(rec: W4Record) -> Dict[str,str]:
    d = asdict(rec)
    # normalize types and format floats
    # flatten address
    addr = d.get('address') or {}
    if isinstance(addr, dict):
        d['address'] = f"{addr.get('street','')}, {addr.get('city','')}, {addr.get('state','')}, {addr.get('zip','')}"

    for k,v in list(d.items()):
        if v is None:
            d[k] = ""
        # booleans -> Y/N
        if isinstance(v, bool):
            d[k] = "Y" if v else "N"
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    # ensure SSN formatted NNN-NN-NNNN
    if isinstance(d.get('ssn'), str):
        s = d['ssn']
        digits = ''.join([c for c in s if c.isdigit()])
        if len(digits) == 9:
            d['ssn'] = f"{digits[0:3]}-{digits[3:5]}-{digits[5:9]}"
    return d

def validate_w4(rec: W4Record):
    errors = []
    # multiple_jobs should reduce dependents at generation time; we enforce caps below
    if rec.extra_withholding < 0:
        errors.append("extra_withholding negative")
    # basic SSN format check
    if not isinstance(rec.ssn, str) or len(''.join([c for c in rec.ssn if c.isdigit()])) != 9:
        errors.append("ssn format unexpected")
    # cap dependents by filing status (monetary cap = number_of_deps * 2000)
    max_deps = 2 if rec.filing_status == "single" else 5
    if rec.dependents_claimed > max_deps * 2000:
        errors.append("dependents_claimed exceeds allowed cap for filing status")
    return (len(errors) == 0, errors)
