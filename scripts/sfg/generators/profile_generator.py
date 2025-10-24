import random
from typing import Optional, Tuple, List

from faker import Faker

from sfg.models.profile import Profile, Account


fake = Faker()


def generate_profile(
    income_range: Tuple[int, int] = (40000, 120000),
    seed: Optional[int] = None,
    occupation: Optional[str] = None,
    employer: Optional[str] = None,
) -> Profile:
    """Generate a single synthetic Profile instance.

    Args:
        income_range: min/max annual income to sample from.
        seed: optional RNG seed for determinism.
        occupation: optional override for job title.
        employer: optional override for employer name.

    Returns:
        Profile: populated Profile dataclass instance.
    """
    if seed is not None:
        # Seed both random and Faker for reproducible output
        random.seed(seed)
        Faker.seed(seed)

    full_name = fake.name()
    address = fake.street_address()
    city = fake.city()
    state = fake.state_abbr()
    zip_code = fake.zipcode()
    email = fake.email()
    phone = fake.phone_number()
    ssn = fake.ssn()

    if occupation is None:
        occupation = fake.job()
    if employer is None:
        employer = fake.company()

    income = round(random.uniform(*income_range), 2)

    profile = Profile(
        full_name=full_name,
        address=address,
        city=city,
        state=state,
        zip_code=zip_code,
        email=email,
        phone=phone,
        ssn=ssn,
        employer=employer,
        occupation=occupation,
        income=income,
        seed=seed,
    )

    # Add a default checking account
    acct = Account(
        account_id="ACCT-1",
        account_type="checking",
        institution="Sample Bank",
        balance=round(random.uniform(1000.0, 5000.0), 2),
    )
    profile.accounts.append(acct)

    return profile


def generate_profiles(
    n: int = 1, income_range: Tuple[int, int] = (40000, 120000), seed: Optional[int] = None
) -> List[Profile]:
    """Generate multiple profiles.

    Each profile gets a slightly perturbed seed when a base seed is provided to improve variety while keeping
    deterministic output overall.
    """
    profiles: List[Profile] = []
    for i in range(n):
        sub_seed = seed + i if seed is not None else None
        profiles.append(generate_profile(income_range=income_range, seed=sub_seed))
    return profiles


class ProfileGenerator:
    """Small helper wrapper used by the Streamlit app/tests.

    Usage:
        pg = ProfileGenerator(seed=42)
        p = pg.generate()
    """

    def __init__(self, income_range: Tuple[int, int] = (40000, 120000), seed: Optional[int] = None):
        self.income_range = income_range
        self.seed = seed

    def generate(self) -> Profile:
        return generate_profile(income_range=self.income_range, seed=self.seed)
