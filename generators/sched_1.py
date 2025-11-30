# generators/sched_1.py
from dataclasses import dataclass, field, asdict
from typing import List, Dict, Any
import random, json
from generators.common import compute_state_tax

@dataclass
class Schedule1Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0

    # Part I — Additional Income
    other_income: List[Dict[str, Any]] = field(default_factory=list)
    taxable_refunds: float = 0.0
    business_income_or_loss: float = 0.0
    capital_gains: float = 0.0
    rental_royalty: float = 0.0
    unemployment_comp: float = 0.0

    # Part II — Adjustments
    adjustments: Dict[str, float] = field(default_factory=dict)
    adjustments_total: float = 0.0


def compute_schedule_1(year: int, context: dict) -> Schedule1Record:
    rec = Schedule1Record(year=year)

    # -------- PART I: ADDITIONAL INCOME --------

    income_sources = []

    # 1. Other income (IRS data: most common filler item)
    if random.random() < 0.70:  # 70% of Schedule 1 filers
        count = random.randint(1, 3)
        for _ in range(count):
            amt = round(random.uniform(150, 6000), 2)
            label = random.choice(["Prizes", "Jury Duty", "Gambling", "Cancellation of debt", "Other"])
            rec.other_income.append({"label": label, "amount": amt})
            income_sources.append(amt)

    # 2. Taxable state refunds (common if itemized last year)
    if random.random() < 0.40:
        rec.taxable_refunds = round(random.uniform(100, 4500), 2)
        income_sources.append(rec.taxable_refunds)

    # 3. Business income (Schedule C)
    if random.random() < 0.55:
        profit = round(random.uniform(-5000, 40000), 2)
        rec.business_income_or_loss = profit
        income_sources.append(profit)

    # 4. Capital gains
    if random.random() < 0.60:
        gain = round(random.uniform(-2000, 15000), 2)
        rec.capital_gains = gain
        income_sources.append(gain)

    # 5. Rental income
    if random.random() < 0.25:
        rental = round(random.uniform(-5000, 25000), 2)
        rec.rental_royalty = rental
        income_sources.append(rental)

    # 6. Unemployment compensation
    if random.random() < 0.20:
        rec.unemployment_comp = round(random.uniform(500, 18000), 2)
        income_sources.append(rec.unemployment_comp)

    # -------- GUARANTEE NONZERO INCOME --------
    if sum(income_sources) == 0:
        # Force a realistic fallback
        rec.other_income.append({"label": "Other", "amount": 1200.00})

    # -------- PART II — ADJUSTMENTS --------
    adj = {}

    # 1. IRA deduction
    if random.random() < 0.40:
        adj["ira_deduction"] = round(random.uniform(500, 6500), 2)

    # 2. Student loan interest (max $2,500)
    if random.random() < 0.25:
        adj["student_loan_interest"] = round(random.uniform(200, 2500), 2)

    # 3. Self-employment half-tax
    if "sched_se" in context and context["sched_se"]:
        half = getattr(context["sched_se"], "deductible_half_se_tax", 0.0)
        if half > 0:
            adj["half_se_tax"] = round(half, 2)
    elif random.random() < 0.20:
        # simulate standalone SE adjustment
        adj["half_se_tax"] = round(random.uniform(300, 4500), 2)

    # 4. Educator expenses
    if random.random() < 0.10:
        adj["educator_expenses"] = round(random.uniform(50, 300), 2)

    rec.adjustments = adj

    # guarantee at least 1 adjustment
    if len(rec.adjustments) == 0:
        rec.adjustments["ira_deduction"] = 1200.00

    rec.adjustments_total = round(sum(rec.adjustments.values()), 2)

    return rec


def serialize_schedule_1(rec: Schedule1Record):
    d = asdict(rec)
    d["other_income"] = json.dumps(rec.other_income)
    for k, v in d.items():
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d
