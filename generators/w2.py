from dataclasses import dataclass, field, asdict
from typing import Optional
import random, json
from generators.common import SSA_WAGE_BASE_BY_YEAR, SOCIAL_SECURITY_RATE, MEDICARE_RATE, ADDITIONAL_MEDICARE_RATE, ADDITIONAL_MEDICARE_THRESHOLD, ELECTIVE_DEFERRAL_LIMIT_BY_YEAR, STATE_RULES, ALL_STATES, fake_ssn, fake_name

@dataclass
class W2Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    employee_name: str = ""
    ssn: str = ""
    employer_ein: str = ""
    employer_name: str = ""
    box1_wages: float = 0.0
    box2_federal_income_tax_withheld: float = 0.0
    box3_ss_wages: float = 0.0
    box4_ss_tax_withheld: float = 0.0
    box5_medicare_wages: float = 0.0
    box6_medicare_tax_withheld: float = 0.0
    box7_social_security_tips: float = 0.0
    box8_allocated_tips: float = 0.0
    box10_dependent_care: float = 0.0
    box11_nonqualified_deferral: float = 0.0
    box12_codes: dict = field(default_factory=dict)
    box13_retirement_plan: bool = False
    box13_statutory_employee: bool = False
    box13_third_party_sick_pay: bool = False
    box14_other: Optional[str] = None
    box15_state: Optional[str] = None
    box16_state_wages: Optional[float] = None
    box17_state_income_tax: Optional[float] = None


def enforce_strict_limits(year, gross, elected_401k, dep_care, hsa, health, nonq):
    limit = ELECTIVE_DEFERRAL_LIMIT_BY_YEAR.get(year, list(ELECTIVE_DEFERRAL_LIMIT_BY_YEAR.values())[-1])
    elected_401k = min(elected_401k, limit)
    dep_care = min(dep_care, 5000)
    hsa = min(hsa, 8300)
    nonq = min(nonq, gross * 0.5)
    return elected_401k, dep_care, hsa, health, nonq


def compute_w2(year, gross, elected_401k, dep_care, hsa, health, tips, allocated, nonq, state, payer_name, payer_tin):
    rec = W2Record()
    rec.year = year
    rec.employee_name = fake_name()
    rec.ssn = fake_ssn()
    rec.employer_ein = payer_tin
    rec.employer_name = payer_name

    ss_cap = SSA_WAGE_BASE_BY_YEAR.get(year, list(SSA_WAGE_BASE_BY_YEAR.values())[-1])
    rec.box3_ss_wages = round(min(gross, ss_cap),2)
    rec.box4_ss_tax_withheld = round(rec.box3_ss_wages * SOCIAL_SECURITY_RATE, 2)

    rec.box5_medicare_wages = round(gross + tips,2)
    med_tax = rec.box5_medicare_wages * MEDICARE_RATE
    if gross > ADDITIONAL_MEDICARE_THRESHOLD:
        med_tax += (gross - ADDITIONAL_MEDICARE_THRESHOLD) * ADDITIONAL_MEDICARE_RATE
    rec.box6_medicare_tax_withheld = round(med_tax,2)

    rec.box1_wages = round(gross - elected_401k - dep_care,2)
    rec.box2_federal_income_tax_withheld = round(rec.box1_wages * random.uniform(0.10, 0.20), 2)

    rec.box7_social_security_tips = round(tips,2)
    rec.box8_allocated_tips = round(allocated,2)
    rec.box10_dependent_care = round(dep_care,2)
    rec.box11_nonqualified_deferral = round(nonq,2)

    # Box 12 basic codes
    codes = {}
    if elected_401k > 0:
        codes["D"] = round(elected_401k,2)
        rec.box13_retirement_plan = True
    if health > 0:
        codes["DD"] = round(health,2)
    if hsa > 0:
        codes["W"] = round(hsa,2)

    # Box 13 extras (rare)
    rec.box13_statutory_employee = random.random() < 0.01
    rec.box13_third_party_sick_pay = random.random() < 0.03

    # State handling (single state)
    rec.box15_state = state
    rules = STATE_RULES.get(state, {})
    rec.box16_state_wages = rec.box1_wages if rules.get("wage_rule","box1") == "box1" else rec.box5_medicare_wages

    if "progressive" in rules:
        tax = 0
        for bracket, rate in rules["progressive"]:
            if rec.box16_state_wages <= bracket:
                tax = rec.box16_state_wages * rate
                break
        rec.box17_state_income_tax = round(tax,2)
    elif rules.get("tax_rate") is not None:
        rec.box17_state_income_tax = round(rec.box16_state_wages * rules["tax_rate"],2)
    else:
        rec.box17_state_income_tax = 0

    # Box 14 items
    box14_items = []
    if state == "CA":
        box14_items.append(f"CA SDI {round(min(rec.box1_wages, rules.get('sdi_cap',0)) * rules.get('sdi_rate',0),2)}")
    if state == "NY":
        box14_items.append(f"NY SDI {rules.get('sdi_fixed',0)}")
    if state in ("PA", "OH", "KY"):
        local_amt = round(rec.box16_state_wages * random.uniform(0.001, 0.03), 2)
        if local_amt > 0:
            box14_items.append(f"Local tax {local_amt}")
    if random.random() < 0.20:
        extras = ["Union dues","Employer educational assistance","Uniform fees"]
        box14_items.extend(random.sample(extras, k=random.randint(0,1)))
    rec.box14_other = ", ".join(box14_items) if box14_items else None

    return rec


def serialize_w2(rec: W2Record):
    d = asdict(rec)
    d['box12_codes'] = json.dumps(rec.box12_codes)
    d['box14_other'] = rec.box14_other or ""
    # normalize None
    for k,v in d.items():
        if v is None:
            d[k] = ""
    return d
