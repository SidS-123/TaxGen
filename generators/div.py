from dataclasses import dataclass, field, asdict
import random
from typing import Optional
from generators.common import ALL_STATES, compute_state_tax

@dataclass
class DIVRecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    payer_name: str = ""
    payer_tin: str = ""
    recipient_name: str = ""
    recipient_tin: str = ""
    box1a_total_dividends: float = 0.0
    box1b_qualified_dividends: float = 0.0
    box2a_total_capital_gain_distributions: float = 0.0
    box2b_unrecaptured_sec1250_gain: float = 0.0
    box2c_section1202_gain: float = 0.0
    box2d_collectibles_gain_28pct: float = 0.0
    box3_nondividend_distributions: float = 0.0
    box4_fed_wh: float = 0.0
    box5_investment_expenses: float = 0.0
    box6_foreign_tax: float = 0.0
    box7_foreign_country: str = ""
    box8_cash_liquidation: float = 0.0
    box9_non_cash_liquidation: float = 0.0
    box10_state_tax_withheld: float = 0.0
    box11_state_id: str = ""
    box12_state_income: float = 0.0

def compute_1099_div(year: int, payer_name: str, payer_tin: str,
                     recipient_name: str, recipient_tin: str,
                     allow_state=True) -> DIVRecord:
    rec = DIVRecord()
    rec.year = year
    rec.payer_name = payer_name
    rec.payer_tin = payer_tin
    rec.recipient_name = recipient_name
    rec.recipient_tin = recipient_tin

    # --- Dividends ---
    rec.box1a_total_dividends = round(random.uniform(0, 50000), 2) if random.random() < 0.6 else 0.0
    # Qualified dividends typically 60-80% of total
    rec.box1b_qualified_dividends = round(rec.box1a_total_dividends * random.uniform(0.6, 0.8), 2) if rec.box1a_total_dividends > 0 else 0.0

    # --- Capital Gains ---
    rec.box2a_total_capital_gain_distributions = round(random.uniform(0, 40000), 2) if random.random() < 0.2 else 0.0
    rec.box2b_unrecaptured_sec1250_gain = round(random.uniform(0, 2000), 2) if random.random() < 0.05 else 0.0
    rec.box2c_section1202_gain = round(random.uniform(0, 5000), 2) if random.random() < 0.03 else 0.0
    rec.box2d_collectibles_gain_28pct = round(random.uniform(0, 1000), 2) if random.random() < 0.02 else 0.0
    # Clamp: 2b-2d <= 2a
    total_gain_boxes = rec.box2b_unrecaptured_sec1250_gain + rec.box2c_section1202_gain + rec.box2d_collectibles_gain_28pct
    if total_gain_boxes > rec.box2a_total_capital_gain_distributions:
        scale = rec.box2a_total_capital_gain_distributions / total_gain_boxes if total_gain_boxes > 0 else 0
        rec.box2b_unrecaptured_sec1250_gain *= scale
        rec.box2c_section1202_gain *= scale
        rec.box2d_collectibles_gain_28pct *= scale

    # --- Nondividend Distributions ---
    rec.box3_nondividend_distributions = round(random.uniform(0, 2000), 2) if random.random() < 0.1 else 0.0

    # --- Federal Withholding ---
    if random.random() < 0.05:
        base = rec.box1a_total_dividends + rec.box2a_total_capital_gain_distributions
        rec.box4_fed_wh = round(base * random.uniform(0.05, 0.25), 2) if base > 0 else 0.0

    # --- Investment Expenses ---
    rec.box5_investment_expenses = round(random.uniform(0, 200), 2) if random.random() < 0.1 else 0.0

    # --- Foreign Tax ---
    if random.random() < 0.06:
        base = rec.box1a_total_dividends + rec.box2a_total_capital_gain_distributions
        rec.box6_foreign_tax = round(base * random.uniform(0.01, 0.05), 2)
        rec.box7_foreign_country = random.choice(["Canada","United Kingdom","Germany","Japan","Various"])

    # --- Liquidations ---
    rec.box8_cash_liquidation = round(random.uniform(0, 10000), 2) if random.random() < 0.03 else 0.0
    rec.box9_non_cash_liquidation = round(random.uniform(0, 20000), 2) if random.random() < 0.02 else 0.0

    # --- State Income & Withholding ---
    if allow_state and random.random() < 0.35:
        state = random.choice(ALL_STATES)
        # Taxable state income = sum of dividends + capital gains + cash liquidation
        taxable = rec.box1a_total_dividends + rec.box2a_total_capital_gain_distributions + rec.box8_cash_liquidation
        rec.box12_state_income = round(taxable, 2)
        rec.box10_state_tax_withheld = compute_state_tax(state, taxable)
        rec.box11_state_id = f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"

    return rec

def serialize_div(rec: DIVRecord):
    d = asdict(rec)
    for k, v in d.items():
        if v is None:
            d[k] = ""
        elif isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d
