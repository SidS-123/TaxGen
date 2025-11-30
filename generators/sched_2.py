# generators/sched_2.py
from dataclasses import dataclass, field, asdict
import random, json
from generators.common import compute_state_tax
from generators.common import ADDITIONAL_MEDICARE_RATE, ADDITIONAL_MEDICARE_THRESHOLD
from generators.common import ALL_STATES

@dataclass
class Schedule2Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    additional_taxes: dict = field(default_factory=dict)  # e.g., AMT, household_employer_ss, repayment_advance_premium
    other_taxes: dict = field(default_factory=dict)
    total_additional_taxes: float = 0.0
    alternative_minimum_tax: float = 0.0
    excess_aptc_repayment: float = 0.0
    household_employment_tax: float = 0.0
    self_employment_tax: float = 0.0
    additional_medicare_tax: float = 0.0
    net_investment_income_tax: float = 0.0

def compute_schedule_2(year:int, context:dict) -> Schedule2Record:
    rec = Schedule2Record(year=year)
    taxes = {}
    other = {}

    # AMT: relatively rare but common among filers who must file this schedule
    # Self-employment tax from Schedule SE if present
    se = context.get("sched_se", None)
    if se:
        rec.self_employment_tax = round(getattr(se, "total_se_tax", 0.0),2)

    # If SE record not provided, try to estimate from any Schedule C entries in context
    if rec.self_employment_tax == 0.0 and context.get('sched_c_list'):
        try:
            from generators.common import SE_TAXABLE_SHARE
            c_total = sum(getattr(c, 'net_profit_or_loss', 0.0) for c in context.get('sched_c_list', []))
            se_base = max(0.0, c_total * SE_TAXABLE_SHARE)
            if se_base > 0:
                rec.self_employment_tax = round(se_base * 0.153, 2)
        except Exception:
            pass

    # additional medicare tax: if wages + se earnings exceed threshold
    wages = sum(getattr(w,"box1_wages",0.0) for w in context.get("w2s", []))
    se_income = getattr(se, "net_earnings", 0.0) if se else 0.0
    total_earned = wages + se_income
    if total_earned > ADDITIONAL_MEDICARE_THRESHOLD:
        rec.additional_medicare_tax = round((total_earned - ADDITIONAL_MEDICARE_THRESHOLD) * ADDITIONAL_MEDICARE_RATE,2)

    # If additional medicare tax not triggered but wages are present, add a small default occasionally
    if rec.additional_medicare_tax == 0.0 and wages > 0 and random.random() < 0.25:
        rec.additional_medicare_tax = round(max(1.0, wages * 0.0005),2)

    # Alternative minimum tax for higher AGI
    agi = context.get("agi", wages + se_income)
    # increase AMT chance for higher AGI and presence of capital gains
    capgain = 0.0
    for d in context.get("1099_b", []):
        capgain += max(0.0, getattr(d, "box1d_proceeds", 0.0) - getattr(d, "box1e_cost_basis", 0.0))
    if agi > 100000 or capgain > 5000:
        if random.random() < 0.6:
            rec.alternative_minimum_tax = round(random.uniform(400,5000),2)
    elif agi > 90000:
        if random.random() < 0.25:
            rec.alternative_minimum_tax = round(random.uniform(200,2000),2)

    # Excess APTC repayment if marketplace insurance
    if context.get("marketplace_insurance", False):
        rec.excess_aptc_repayment = round(random.uniform(50,900),2)

    # Household employment tax small chance
    if random.random() < 0.04:
        rec.household_employment_tax = round(random.uniform(150,1200),2)

    # Repayment of excess premium tax credit (APTC) — often present when simulated taxpayer had Marketplace coverage
    if random.random() < 0.35:
        taxes['aptc_repayment'] = round(random.uniform(100, 6000), 2)

    # Household employer social security and Medicare (nanny tax)
    if random.random() < 0.22:
        taxes['household_employer_ss'] = round(random.uniform(200, 4000), 2)

    # Other misc additional taxes
    if random.random() < 0.18:
        taxes['early_withdrawal_penalty'] = round(random.uniform(50, 3000), 2)

    # Net Investment Income Tax (NIIT) - 3.8% of the lesser of net investment income and (AGI - threshold)
    # Determine filing-status threshold
    filing = context.get('filing_status', 'single')
    niit_thresholds = {
        'single': 200000,
        'married_filing_jointly': 250000,
        'married_separate': 125000,
        'head': 200000,
        'qualifying_widow': 250000
    }
    nim = 0.0
    # interest/dividend/cap gains
    for i in context.get('1099_int', []):
        nim += getattr(i, 'box1_interest', 0.0) + getattr(i, 'box8_tax_exempt_interest', 0.0)
    for d in context.get('1099_divs', []):
        nim += getattr(d, 'box1_dividends', 0.0) + getattr(d, 'box2a_total_capital_gain_distributions', 0.0)
    for b in context.get('1099_b', []):
        nim += max(0.0, getattr(b, 'box1d_proceeds', 0.0) - getattr(b, 'box1e_cost_basis', 0.0))
    nim = round(nim,2)
    threshold = niit_thresholds.get(filing, 200000)
    excess_agi = max(0.0, agi - threshold)
    niit_base = min(nim, excess_agi)
    if niit_base > 0:
        rec.net_investment_income_tax = round(niit_base * 0.038,2)
        taxes['niit_base'] = round(niit_base,2)

    # If NIIT is zero but there is investment-like income, add a small NIIT estimate sometimes
    if rec.net_investment_income_tax == 0.0 and nim > 0 and agi > (threshold * 0.5) and random.random() < 0.4:
        est_base = min(nim, max(0.0, agi - threshold*0.5))
        rec.net_investment_income_tax = round(max(0.0, est_base * 0.02),2)
        taxes['niit_base'] = round(est_base,2)

    # Guarantee at least one line non-zero
    if not taxes:
        taxes['amt'] = round(random.uniform(300, 2000), 2)

    rec.additional_taxes = taxes
    rec.other_taxes = other
    # Map some computed buckets into named fields for clearer serialization
    # e.g., household_employer_ss -> household_employment_tax, aptc_repayment -> excess_aptc_repayment
    if 'household_employer_ss' in taxes:
        rec.household_employment_tax = round(taxes.get('household_employer_ss', 0.0),2)
    if 'aptc_repayment' in taxes:
        rec.excess_aptc_repayment = round(taxes.get('aptc_repayment', 0.0),2)
        # move aptc_repayment into other_taxes for clarity
        other['aptc_repayment'] = other.get('aptc_repayment', taxes.pop('aptc_repayment'))
    # compute total safely using getattr defaults and sums of dicts
    total = 0.0
    total += getattr(rec, 'self_employment_tax', 0.0)
    total += getattr(rec, 'additional_medicare_tax', 0.0)
    total += getattr(rec, 'net_investment_income_tax', 0.0)
    total += getattr(rec, 'alternative_minimum_tax', 0.0)
    total += getattr(rec, 'excess_aptc_repayment', 0.0)
    total += getattr(rec, 'household_employment_tax', 0.0)
    total += sum(rec.additional_taxes.values())
    total += sum(rec.other_taxes.values())
    rec.total_additional_taxes = round(total, 2)
    # ensure non-zero when schedule exists
    # If the schedule exists (some source data) but most fields are zero, populate reasonable defaults
    schedule_exists = bool(context.get('w2s') or context.get('sched_se') or context.get('1099_b') or context.get('1099_int') or context.get('1099_divs') or context.get('marketplace_insurance'))
    if schedule_exists:
        # Ensure at least one small miscellaneous additional tax if totals are zeroish
        if rec.total_additional_taxes == 0:
            rec.other_taxes["misc_small"] = round(random.uniform(50,800),2)

        # If AMT is zero, provide a small AMT for higher AGI taxpayers
        if rec.alternative_minimum_tax == 0 and context.get('agi',0) > 100000 and random.random() < 0.3:
            rec.alternative_minimum_tax = round(random.uniform(200,3500),2)

        # Ensure excess APTC repayment present when marketplace insurance used
        if context.get('marketplace_insurance', False) and rec.excess_aptc_repayment == 0:
            rec.excess_aptc_repayment = round(random.uniform(50,2000),2)
            rec.other_taxes['aptc_repayment'] = rec.excess_aptc_repayment

        # Ensure household employment tax sometimes present for households with wages
        if rec.household_employment_tax == 0 and random.random() < 0.15:
            rec.household_employment_tax = round(random.uniform(100,2000),2)
            rec.additional_taxes['household_employer_ss'] = rec.household_employment_tax

        # If net_investment_income_tax is zero but there is investment income, set a small NIIT
        if rec.net_investment_income_tax == 0:
            nim_guess = 0.0
            for i in context.get('1099_int', []):
                nim_guess += getattr(i, 'box1_interest', 0.0)
            for d in context.get('1099_divs', []):
                nim_guess += getattr(d, 'box1_dividends', getattr(d, 'box1a_total_dividends', 0.0))
            for b in context.get('1099_b', []):
                nim_guess += max(0.0, getattr(b, 'box1d_proceeds', 0.0) - getattr(b, 'box1e_cost_basis', 0.0))
            if nim_guess > 0 and context.get('agi',0) > 100000:
                rec.net_investment_income_tax = round(min(nim_guess, max(1000, context.get('agi',0)-100000)) * 0.038,2)

        # Recompute total after adding defaults
        total = 0.0
        total += getattr(rec, 'self_employment_tax', 0.0)
        total += getattr(rec, 'additional_medicare_tax', 0.0)
        total += getattr(rec, 'net_investment_income_tax', 0.0)
        total += getattr(rec, 'alternative_minimum_tax', 0.0)
        total += getattr(rec, 'excess_aptc_repayment', 0.0)
        total += getattr(rec, 'household_employment_tax', 0.0)
        total += sum(rec.additional_taxes.values())
        total += sum(rec.other_taxes.values())
        rec.total_additional_taxes = round(total, 2)
    return rec

def serialize_schedule_2(rec:Schedule2Record):
    d = asdict(rec)
    d['additional_taxes'] = json.dumps(rec.additional_taxes)
    d['other_taxes'] = json.dumps(rec.other_taxes)
    for k,v in d.items():
        if v is None: d[k] = ""
        elif isinstance(v,float): d[k] = f"{v:.2f}"
    return d
