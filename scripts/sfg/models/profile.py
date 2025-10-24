from dataclasses import dataclass, asdict, field
from datetime import datetime
from typing import Optional, List, Dict, Any
import random

from faker import Faker

fake = Faker()


@dataclass
class Account:
    account_id: str
    account_type: str  # 'checking', 'savings', 'credit_card'
    institution: str
    balance: float
    open_date: Optional[datetime] = None
    credit_limit: Optional[float] = None
    currency: str = "USD"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class Transaction:
    txn_id: str
    account_id: str
    date: datetime
    description: str
    category: str
    amount: float
    balance_after: float
    counterparty: Optional[str] = None
    posted_date: Optional[datetime] = None
    time_of_day: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["date"] = self.date.strftime("%Y-%m-%d")
        if self.posted_date:
            d["posted_date"] = self.posted_date.strftime("%Y-%m-%d")
        else:
            d["posted_date"] = d["date"]
        if self.time_of_day:
            d["time_of_day"] = self.time_of_day
        return d


@dataclass
class Profile:
    full_name: str
    address: str
    city: str
    state: str
    zip_code: str
    email: str
    phone: str
    ssn: str
    employer: str
    occupation: str
    income: float
    seed: Optional[int] = None
    accounts: List[Account] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


def generate_profile(income_range=(40000, 120000), seed: Optional[int] = None) -> Profile:
    if seed is not None:
        Faker.seed(seed)
        random.seed(seed)

    return Profile(
        full_name=fake.name(),
        address=fake.street_address(),
        city=fake.city(),
        state=fake.state_abbr(),
        zip_code=fake.zipcode(),
        email=fake.email(),
        phone=fake.phone_number(),
        ssn=fake.ssn(),
        employer=fake.company(),
        occupation=fake.job(),
        income=round(random.uniform(*income_range), 2),
        seed=seed,
    )
