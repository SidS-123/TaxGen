# generators/w7.py
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional
import random, json
from datetime import datetime, timedelta, date
from generators.common import fake_name, fake_ssn

# ------------------------------
# W-7: ITIN Application (simulated)
# ------------------------------
REASON_CODES = {
    "A": "Nonresident alien required to get ITIN to claim tax treaty benefit",
    "B": "Nonresident filing U.S. tax return",
    "C": "Dependent/spouse of U.S. citizen",
    "D": "Dependent/spouse of resident alien",
    "E": "Nonresident student/teacher",
    "F": "Dependent of nonresident student",
    "G": "Other (explain)"
}

ID_DOC_TYPES = ["Passport", "National ID", "Birth Certificate", "Foreign Driver License", "Visa", "Consular ID"]

@dataclass
class W7Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    tax_year: int = 0
    first_name: str = ""
    middle_name: Optional[str] = ""
    last_name: str = ""
    date_of_birth: str = ""  # YYYY-MM-DD
    country_of_birth: str = ""
    country_of_citizenship: str = ""
    foreign_address: Dict[str,str] = field(default_factory=dict)
    us_address: Optional[Dict[str,str]] = None
    reason_primary: str = ""  # A-G
    reason_secondary: Optional[str] = None
    reason_explain: Optional[str] = None
    id_documents: List[Dict[str,str]] = field(default_factory=list)
    first_entry_date_us: Optional[str] = None
    visa_type: Optional[str] = None
    foreign_tax_id_number: Optional[str] = None
    us_tax_form_attached: Optional[str] = None
    is_renewal_request: bool = False
    # Additional fields required by rules
    tax_treaty_country: Optional[str] = None
    tax_treaty_article_number: Optional[str] = None
    relative_ssn: Optional[str] = None
    relative_relationship: Optional[str] = None

def _random_date_between(start_year, end_year):
    start = datetime(start_year, 1, 1)
    end = datetime(end_year, 12, 31)
    return (start + timedelta(days=random.randint(0, (end - start).days))).date()

def generate_w7(tax_year:int, prefer_passport=True) -> W7Record:
    rec = W7Record()
    rec.tax_year = tax_year

    # name +DOB
    rec.first_name = fake_name().split()[0]
    rec.last_name = fake_name().split()[-1]
    # ensure non-US birthplace & citizenship in most cases
    countries = ["Mexico","Canada","India","China","Philippines","United Kingdom","Germany","Brazil","Nigeria","Japan","France"]
    rec.country_of_birth = random.choice(countries)
    rec.country_of_citizenship = rec.country_of_birth if random.random() < 0.9 else random.choice(countries)

    # DOB: age 1..58 typical ITIN
    age = random.randint(1,58)
    dob_year = tax_year - age
    dob = _random_date_between(dob_year, dob_year)
    rec.date_of_birth = dob.strftime("%Y-%m-%d")

    # addresses (foreign required)
    rec.foreign_address = {
        "street": f"{random.randint(1,999)} Example St",
        "city": "City",
        "region": "Region",
        "postal_code": f"{random.randint(10000,99999)}",
        "country": rec.country_of_birth
    }
    # US address optional (30% chance)
    if random.random() < 0.3:
        rec.us_address = {
            "street": f"{random.randint(1,9999)} Main St",
            "city": "Somewhere",
            "state": random.choice(["NY","CA","TX","FL","IL"]),
            "zip": f"{random.randint(10000,99999)}"
        }

    # reason codes weighted realistically
    primary = random.choices(
        population=["A","B","C","D","E","F","G"],
        weights=[0.12,0.25,0.18,0.08,0.12,0.05,0.20],
        k=1
    )[0]
    rec.reason_primary = primary
    if random.random() < 0.15:
        secondary = random.choice([c for c in REASON_CODES.keys() if c != primary])
        rec.reason_secondary = secondary
    if primary == "G" or rec.reason_secondary == "G":
        rec.reason_explain = random.choice([
            "Claiming treaty for scholarship", "Clerical use", "Other unusual tax filing need"
        ])

    # ID documents: always include passport OR national id
    docs = []
    if prefer_passport or random.random() < 0.8:
        # ensure passport expiration is after the tax year end
        exp_dt = _random_date_between(tax_year+1, tax_year+10)
        docs.append({
            "doc_type": "Passport",
            "issuing_country": rec.country_of_citizenship,
            "id_number": f"P{random.randint(1000000,9999999)}",
            "expiration_date": exp_dt.strftime("%Y-%m-%d")
        })
    else:
        docs.append({
            "doc_type": "National ID",
            "issuing_country": rec.country_of_citizenship,
            "id_number": f"N{random.randint(1000000,9999999)}",
            "expiration_date": (_random_date_between(tax_year, tax_year+5)).strftime("%Y-%m-%d")
        })
    # optionally add 0-2 more docs
    extra_count = random.choices([0,1,2], weights=[0.6,0.3,0.1], k=1)[0]
    for _ in range(extra_count):
        dt = random.choice([d for d in ID_DOC_TYPES if d != docs[0]["doc_type"]])
        docs.append({
            "doc_type": dt,
            "issuing_country": rec.country_of_citizenship,
            "id_number": f"{dt[:2].upper()}{random.randint(1000,999999)}",
            "expiration_date": (_random_date_between(tax_year, tax_year+8)).strftime("%Y-%m-%d")
        })
    rec.id_documents = docs

    # supporting info
    if random.random() < 0.25:
        rec.first_entry_date_us = (_random_date_between(max(1900, tax_year-40), tax_year)).strftime("%Y-%m-%d")
    if primary in ("E","F"):
        rec.visa_type = random.choice(["F-1","J-1","M-1"])
        rec.us_tax_form_attached = "1040-NR"
    if primary == "B":
        rec.us_tax_form_attached = "1040-NR"
    if primary == "A":
        # treaty country and article
        treaty_countries = [c for c in countries]
        rec.tax_treaty_country = random.choice(treaty_countries)
        rec.tax_treaty_article_number = f"Art. {random.randint(1,30)}"
    if primary in ("C","D"):
        # attach relative SSN and relationship per rules for dependent/spouse
        rec.relative_ssn = fake_ssn()
        rec.relative_relationship = random.choice(["spouse","parent","child"])
        rec.foreign_tax_id_number = None
        rec.is_renewal_request = random.random() < 0.15
    if random.random() < 0.15:
        rec.foreign_tax_id_number = f"{random.randint(1000000000,9999999999)}"

    return rec

def serialize_w7(rec: W7Record) -> Dict[str,str]:
    d = asdict(rec)
    # id_documents and addresses -> JSON to keep CSV-safe
    d["id_documents"] = json.dumps(rec.id_documents)
    d["foreign_address"] = json.dumps(rec.foreign_address)
    d["us_address"] = json.dumps(rec.us_address) if rec.us_address else ""
    # normalize None
    for k,v in d.items():
        if v is None:
            d[k] = ""
        # booleans -> Y/N
        if isinstance(v, bool):
            d[k] = "Y" if v else "N"
    return d

def validate_w7(rec: W7Record):
    issues = []
    if not rec.id_documents or len(rec.id_documents) == 0:
        issues.append("no identification documents provided")
    if rec.reason_primary not in REASON_CODES:
        issues.append("invalid reason code")
    # must not be US citizen and birthplace must be non-US
    if (rec.country_of_citizenship or "").strip().lower() == "united states":
        issues.append("applicant appears to be U.S. citizen — W-7 requires non-U.S. citizen")
    if (rec.country_of_birth or "").strip().lower() == "united states":
        issues.append("country_of_birth must be non-U.S. for W-7")
    # passport expiration check (if passport present)
    for doc in rec.id_documents:
        if doc.get("doc_type") == "Passport":
            try:
                exp = datetime.strptime(doc.get("expiration_date"), "%Y-%m-%d").date()
                # passport must be valid through the tax year
                if exp < date(rec.tax_year, 12, 31):
                    issues.append("passport expired for tax year")
            except Exception:
                issues.append("invalid passport expiration format")
    # reason-specific checks
    if rec.reason_primary == "B" or rec.reason_primary == "E":
        if not rec.us_tax_form_attached or "1040" not in (rec.us_tax_form_attached or ""):
            issues.append("reason requires attaching 1040-NR or equivalent")
    if rec.reason_primary == "A":
        if not rec.tax_treaty_country or not rec.tax_treaty_article_number:
            issues.append("reason A requires tax_treaty_country and article number")
    if rec.reason_primary in ("C","D"):
        if not rec.relative_ssn or not rec.relative_relationship:
            issues.append("dependent/spouse reason requires U.S. resident relative SSN and relationship")
    return (len(issues) == 0, issues)
