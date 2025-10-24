from datetime import datetime, timedelta
import random
from typing import List, Optional, Dict, Any
import pandas as pd

from sfg.models.profile import Profile, Transaction


class Merchant:
    def __init__(self, name: str, category: str, typical_amount: float, volatility: float = 0.3):
        self.name = name
        self.category = category
        self.typical_amount = typical_amount
        self.volatility = volatility


class MerchantPool:
    """Simple merchant pool for sampling merchant transactions deterministically."""

    def __init__(self, merchants: List[Merchant], rng: random.Random):
        self.merchants = merchants
        self.rng = rng

    def sample(self) -> Merchant:
        # weight by typical_amount to get more spend at larger merchants
        weights = [m.typical_amount for m in self.merchants]
        total = sum(weights) or 1.0
        pick = self.rng.random() * total
        upto = 0.0
        for m, w in zip(self.merchants, weights):
            upto += w
            if pick <= upto:
                return m
        return self.merchants[-1]


def _default_merchant_pool(rng: random.Random) -> MerchantPool:
    merchants = [
        Merchant("Starbucks", "coffee", 6.0),
        Merchant("Amazon", "shopping", 45.0),
        Merchant("Uber", "transportation", 18.0),
        Merchant("Whole Foods", "groceries", 75.0),
        Merchant("Walmart", "groceries", 55.0),
        Merchant("Netflix", "subscriptions", 12.99),
        Merchant("Acme Payroll", "payroll", 2000.0),
    ]
    return MerchantPool(merchants, rng)


def generate_transactions_for_account(
    profile: Profile,
    account_id: str,
    start_date: datetime,
    num_transactions: int = 120,
    seed: Optional[int] = None,
) -> List[Transaction]:
    """Generate deterministic transactions including recurring items and merchant sampling.

    - recurring: monthly rent, monthly subscription
    - merchant sampling for day-to-day spend
    - payroll deposit every 14 days (if profile.income exists)
    """
    rng = random.Random(seed or getattr(profile, "seed", 0) or 0)
    pool = _default_merchant_pool(rng)
    txs: List[Transaction] = []
    running = 0.0

    # recurring templates: (name, category, amount, cadence_days, start_offset_days)
    recurring: List[Dict[str, Any]] = []
    # rent (monthly)
    recurring.append({"name": "Rent", "category": "housing", "amount": -1200.0, "cadence": 30, "offset": 0})
    # subscription (monthly)
    recurring.append({"name": "Streaming", "category": "subscriptions", "amount": -12.99, "cadence": 30, "offset": 3})

    # payroll (biweekly deposit) if income present
    income = getattr(profile, "income", None)
    if income:
        recurring.append({"name": "Payroll", "category": "payroll", "amount": round(income / 26.0, 2), "cadence": 14, "offset": 7})

    day = 0
    txn_counter = 1
    # generate num_transactions spread across days (one per day approx)
    while len(txs) < num_transactions:
        date = start_date + timedelta(days=day)

        # insert any recurring items scheduled for this day
        for item in recurring:
            if (day - item["offset"]) >= 0 and (day - item["offset"]) % item["cadence"] == 0:
                amt = round(item["amount"], 2)
                running = round(running + amt, 2)
                # generate a random time-of-day for the recurring transaction
                tod = f"{rng.randint(6,22):02d}:{rng.randint(0,59):02d}"
                posted_offset = rng.randint(0, 2)
                posted = date + timedelta(days=posted_offset)
                txs.append(
                    Transaction(
                        txn_id=f"T{txn_counter:08d}",
                        account_id=account_id,
                        date=date,
                        posted_date=posted,
                        time_of_day=tod,
                        description=item["name"],
                        category=item["category"],
                        amount=amt,
                        balance_after=running,
                    )
                )
                txn_counter += 1
                if len(txs) >= num_transactions:
                    break

        if len(txs) >= num_transactions:
            break

        # sample a merchant transaction some days
        if rng.random() < 0.6:  # 60% chance of a merchant spend on a given day
            m = pool.sample()
            # amount around typical_amount with volatility
            variation = rng.uniform(-m.volatility, m.volatility)
            amt = round(m.typical_amount * (1.0 + variation), 2)
            # make most merchant amounts negative (spend) except payroll
            if m.category == "payroll":
                amt = abs(amt)
            else:
                amt = -abs(amt)
            running = round(running + amt, 2)
            tod = f"{rng.randint(6,22):02d}:{rng.randint(0,59):02d}"
            posted_offset = rng.randint(0, 2)
            posted = date + timedelta(days=posted_offset)
            txs.append(
                Transaction(
                    txn_id=f"T{txn_counter:08d}",
                    account_id=account_id,
                    date=date,
                    posted_date=posted,
                    time_of_day=tod,
                    description=m.name,
                    category=m.category,
                    amount=amt,
                    balance_after=running,
                )
            )
            txn_counter += 1

        # occasional transfer between accounts (create paired transactions)
        if rng.random() < 0.03:  # 3% chance per day
            # simulate a transfer to a savings account
            transfer_amt = round(abs(rng.uniform(50.0, 1000.0)), 2)
            # create outgoing transfer on this account
            running = round(running - transfer_amt, 2)
            tod = f"{rng.randint(6,22):02d}:{rng.randint(0,59):02d}"
            posted_offset = rng.randint(0, 2)
            posted = date + timedelta(days=posted_offset)
            txs.append(
                Transaction(
                    txn_id=f"T{txn_counter:08d}",
                    account_id=account_id,
                    date=date,
                    posted_date=posted,
                    time_of_day=tod,
                    description="Transfer Out",
                    category="transfer",
                    amount=-transfer_amt,
                    balance_after=running,
                )
            )
            txn_counter += 1
            # Note: we do not append the incoming side for the other account to this
            # account's transaction list. The target account would have its own feed.

        # occasional refund: pick a prior merchant charge and add a matching positive refund
        if rng.random() < 0.02 and len(txs) > 5:
            # choose a recent prior charge (non-payroll, negative amount)
            candidates = [t for t in txs if t.amount < 0 and t.category != "payroll"]
            if candidates:
                orig = rng.choice(candidates)
                refund_amt = round(abs(orig.amount) * rng.uniform(0.3, 1.0), 2)
                running = round(running + refund_amt, 2)
                tod = f"{rng.randint(6,22):02d}:{rng.randint(0,59):02d}"
                posted_offset = rng.randint(0, 2)
                posted = date + timedelta(days=posted_offset)
                txs.append(
                    Transaction(
                        txn_id=f"T{txn_counter:08d}",
                        account_id=account_id,
                        date=date,
                        posted_date=posted,
                        time_of_day=tod,
                        description=f"Refund {orig.description}",
                        category="refund",
                        amount=refund_amt,
                        balance_after=running,
                    )
                )
                txn_counter += 1

        day += 1

    return txs


class TransactionGenerator:
    """Convenience wrapper that returns a pandas.DataFrame of transactions.

    Usage: TransactionGenerator(profile=Profile(...), rng_seed=123).generate_transactions(120)
    """

    def __init__(self, profile: Optional[Profile] = None, rng_seed: Optional[int] = None):
        self.profile = profile
        self.rng_seed = rng_seed

    def generate_transactions(self, num_transactions: int = 120, start: Optional[datetime] = None) -> pd.DataFrame:
        profile = (
            self.profile
            or Profile(
                full_name="Demo",
                address="",
                city="",
                state="",
                zip_code="00000",
                email="",
                phone="",
                ssn="000-00-0000",
                employer="Acme",
                occupation="Dev",
                income=50000,
                seed=self.rng_seed,
            )
        )
        account_id = profile.accounts[0].account_id if getattr(profile, "accounts", None) else "ACCT-1"
        start_date = start or datetime(2024, 1, 1)
        txs = generate_transactions_for_account(profile, account_id, start_date, num_transactions=num_transactions, seed=self.rng_seed)
        rows = [t.to_dict() for t in txs]
        return pd.DataFrame(rows)

