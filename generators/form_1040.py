from dataclasses import dataclass, field, asdict
from typing import List, Dict, Optional
import math, json, random

# -- Helpers for realistic population choices and context handling
def choose_weighted(choices: Dict[str, float]):
    total = sum(choices.values())
    if total <= 0:
        # uniform fallback
        items = list(choices.keys())
        return random.choice(items) if items else None
    r = random.random() * total
    upto = 0.0
    for k, v in choices.items():
        upto += v
        if r <= upto:
            return k
    return list(choices.keys())[-1]

def get_list(ctx, keys):
    for k in keys:
        if k in ctx and ctx[k] is not None:
            return ctx[k]
    return []

# Global empirically-informed thresholds (from prompt)
P_INTEREST = 0.80
P_DIVIDENDS = 0.70
P_CAPGAINS = 0.30
P_ADJUSTMENTS = 0.35
P_CREDITS = 0.60
P_WITHHOLDING = 0.85
P_WAGES = 0.95
P_IRA = 0.10
P_ESTIMATED = 0.25

@dataclass
class Form1040Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    filing_status: str = "single"  # single, head_of_household, married_filing_jointly, married_filing_separately, qualifying_widow
    standard_deduction_claimed: bool = True
    dependents_count: int = 0

    # Income group (lines 1-9 simplified)
    wages: float = 0.0
    interest_tax_exempt: float = 0.0
    interest_taxable: float = 0.0
    dividends_qualified: float = 0.0
    dividends_ordinary: float = 0.0
    ira_total: float = 0.0
    ira_taxable: float = 0.0
    pensions_total: float = 0.0
    pensions_taxable: float = 0.0
    ss_total: float = 0.0
    ss_taxable: float = 0.0
    capital_gain: float = 0.0
    other_income: float = 0.0
    total_income: float = 0.0

    # Adjustments and AGI
    adjustments_total: float = 0.0
    agi: float = 0.0

    # Deductions / taxable
    deduction_amount: float = 0.0
    qbid: float = 0.0
    taxable_income: float = 0.0

    # Tax & credits
    tax_before_credits: float = 0.0
    schedule2_tax: float = 0.0
    total_tax: float = 0.0

    # Credits and payments
    ctc: float = 0.0
    eic: float = 0.0
    actc: float = 0.0
    other_credits: float = 0.0
    nonrefundable_credits: float = 0.0
    federal_withholding: float = 0.0
    estimated_payments: float = 0.0
    total_payments: float = 0.0

    # Refund / amount owed
    refund_amount: float = 0.0
    amount_owed: float = 0.0


def _safe_sum(items, attr=None):
    s = 0.0
    for it in items or []:
        try:
            if attr:
                v = getattr(it, attr, None)
                if v is None and isinstance(it, dict):
                    v = it.get(attr, 0.0)
            else:
                # direct numeric or dict with 'amount'
                v = float(it)
            s += float(v or 0.0)
        except Exception:
            continue
    return s


def compute_1040(year: int, context: dict) -> Form1040Record:
    rec = Form1040Record()
    rec.year = year
    # filing status from context if present
    rec.filing_status = context.get('filing_status', rec.filing_status)
    dependents = context.get('person_meta', {}).get('dependents', [])
    rec.dependents_count = len(dependents) if isinstance(dependents, list) else 0
    # Aggregate incomes from context (accept multiple possible context key names)
    rec.wages = _safe_sum(get_list(context, ['w2_list', 'w2s']), 'box1_wages')
    rec.interest_taxable = _safe_sum(get_list(context, ['1099_int','1099_ints','1099-INT']), 'box1_interest')
    rec.interest_tax_exempt = _safe_sum(get_list(context, ['1099_int','1099_ints','1099-INT']), 'box8_tax_exempt_interest')
    rec.dividends_ordinary = _safe_sum(get_list(context, ['1099_div','1099_divs','1099-DIV']), 'box1_dividends')
    rec.dividends_qualified = _safe_sum(get_list(context, ['1099_div','1099_divs','1099-DIV']), 'box1b_qualified_dividends')
    rec.ira_total = _safe_sum(get_list(context, ['1099_r','1099-r']), 'box1')
    rec.ira_taxable = _safe_sum(get_list(context, ['1099_r','1099-r']), 'box2a')
    rec.pensions_total = rec.ira_total
    rec.pensions_taxable = rec.ira_taxable
    rec.ss_total = _safe_sum(get_list(context, ['ssa_list','ssa','SSA-1099']), 'box1')

    # Capital gains from Schedule D or 1099-B
    sd = context.get('schedule_d_total') or context.get('sched_d_total') or 0.0
    if sd:
        rec.capital_gain = float(sd)
    else:
        rec.capital_gain = max(0.0, _safe_sum(get_list(context, ['1099_b','1099-bs','1099-B']), 'box1d_proceeds') - _safe_sum(get_list(context, ['1099_b','1099-bs','1099-B']), 'box1e_cost_basis'))

    # Other income from Schedule 1 if present
    rec.other_income = context.get('other_income', 0.0) or _safe_sum(get_list(context, ['schedule_1','sched_1','Schedule 1']), 'other_income')

    # total income
    rec.total_income = sum([rec.wages, rec.interest_taxable, rec.dividends_ordinary, rec.pensions_taxable, rec.capital_gain, rec.other_income])

    # adjustments
    rec.adjustments_total = context.get('adjustments_total', 0.0) or 0.0
    rec.agi = rec.total_income - rec.adjustments_total

    # If the return would otherwise be empty, inject realistic profile based on SOI-weighted types
    # ensure at least one income, one payment, and one deduction
    has_income = rec.wages + rec.interest_taxable + rec.dividends_ordinary + rec.capital_gain + rec.other_income > 0.0
    # population profile to choose from
    profile = choose_weighted({
        'W2_only': 0.63,
        'W2_plus_interest': 0.18,
        'W2_plus_dividends': 0.12,
        'Self_employed': 0.11,
        'Retiree': 0.09,
        'Investor': 0.05,
    })
    if not has_income:
        if profile.startswith('W2') or random.random() < P_WAGES:
            rec.wages = max(rec.wages, round(random.uniform(20000, 120000), 2))
        if 'interest' in profile or random.random() < P_INTEREST:
            rec.interest_taxable = max(rec.interest_taxable, round(random.uniform(10, 3000), 2))
        if 'dividends' in profile or random.random() < P_DIVIDENDS:
            rec.dividends_ordinary = max(rec.dividends_ordinary, round(random.uniform(5, 5000), 2))
            # assume some qualified portion
            rec.dividends_qualified = min(rec.dividends_ordinary, round(rec.dividends_ordinary * random.uniform(0.2, 0.8), 2))
        if profile == 'Self_employed' or random.random() < 0.15:
            # create a modest Schedule C income
            se_inc = round(random.uniform(2000, 60000), 2)
            rec.other_income = max(rec.other_income, se_inc)
            # propagate to SE context pieces
            context.setdefault('sched_c', []).append({'net_profit_or_loss': se_inc})

    # Adjustments: ensure some small adjustments with P_ADJUSTMENTS
    if rec.adjustments_total <= 0.0 and random.random() < P_ADJUSTMENTS:
        rec.adjustments_total = round(random.uniform(100.0, min(8000.0, max(500.0, rec.total_income * 0.05))), 2)
        rec.agi = rec.total_income - rec.adjustments_total

    # Occasionally synthesize IRA/retirement distributions if none present
    if (rec.ira_total <= 0.0 or rec.ira_taxable <= 0.0) and random.random() < P_IRA:
        ira = round(random.uniform(200.0, min(20000.0, rec.total_income * 0.3 if rec.total_income>0 else 2000.0)), 2)
        rec.ira_total = ira
        # taxable portion often partial
        rec.ira_taxable = round(ira * random.uniform(0.2, 0.9), 2)

    # If no dependents present, create a small chance of adding one to allow CTC/ACTC to appear
    if rec.dependents_count <= 0 and random.random() < 0.18:
        rec.dependents_count = 1
        # also update context person_meta minimally for downstream
        pm = context.setdefault('person_meta', {})
        pm.setdefault('dependents', []).append({'age': random.randint(0, 16)})

    # standard deduction logic (simple)
    if rec.filing_status in ('married_filing_jointly','qualifying_widow'):
        std = 27000.0
    elif rec.filing_status == 'head_of_household':
        std = 20000.0
    else:
        std = 13850.0
    rec.standard_deduction_claimed = context.get('standard_deduction_claimed', True)
    rec.deduction_amount = std if rec.standard_deduction_claimed else (context.get('itemized_total') or 0.0)

    rec.qbid = min(0.2 * max(rec.agi - 0.0, 0.0), rec.agi * 0.2)
    rec.taxable_income = max(rec.agi - rec.deduction_amount - rec.qbid, 0.0)

    # Year-aware progressive federal tax brackets and improved credit handling
    # Standard deduction and brackets adjusted modestly per year (2023-2025 support)
    std_by_year = {
        2023: {'single':13850,'married_filing_jointly':27700,'head_of_household':20800,'married_filing_separately':13850,'qualifying_widow':27700},
        2024: {'single':13850,'married_filing_jointly':27700,'head_of_household':20000,'married_filing_separately':13850,'qualifying_widow':27700},
        2025: {'single':14600,'married_filing_jointly':29200,'head_of_household':21400,'married_filing_separately':14600,'qualifying_widow':29200},
    }

    brackets_by_year = {
        2023: {
            'single': [(11000,0.10),(44725,0.12),(95375,0.22),(182100,0.24),(231250,0.32),(578125,0.35),(float('inf'),0.37)],
            'head_of_household': [(15700,0.10),(59850,0.12),(95350,0.22),(182100,0.24),(231250,0.32),(578100,0.35),(float('inf'),0.37)],
            'married_filing_jointly': [(22000,0.10),(89450,0.12),(190750,0.22),(364200,0.24),(462500,0.32),(693750,0.35),(float('inf'),0.37)],
            'married_filing_separately': [(11000,0.10),(44725,0.12),(95375,0.22),(182100,0.24),(231250,0.32),(346875,0.35),(float('inf'),0.37)],
            'qualifying_widow': [(22000,0.10),(89450,0.12),(190750,0.22),(364200,0.24),(462500,0.32),(693750,0.35),(float('inf'),0.37)],
        },
        2024: {
            # keep 2023 structure for 2024 as approximate
        },
        2025: {
            # small inflation adjustments for 2025
            'single': [(11500,0.10),(47000,0.12),(100000,0.22),(190000,0.24),(245000,0.32),(610000,0.35),(float('inf'),0.37)],
        }
    }

    # pick reasonable defaults if year not present
    year_brackets = brackets_by_year.get(rec.year, brackets_by_year[2023])
    # merge with defaults for missing filing statuses
    if rec.filing_status not in year_brackets:
        year_brackets[rec.filing_status] = brackets_by_year[2023].get(rec.filing_status)

    def compute_progressive_tax(taxable, bracket_list):
        tax = 0.0
        lower = 0.0
        for upper, rate in bracket_list:
            if taxable <= lower:
                break
            taxable_in_band = min(taxable, upper) - lower
            if taxable_in_band > 0:
                tax += taxable_in_band * rate
            lower = upper
            if upper == float('inf'):
                break
        return tax

    br = year_brackets.get(rec.filing_status, year_brackets.get('single'))
    rec.tax_before_credits = compute_progressive_tax(rec.taxable_income, br)

    rec.schedule2_tax = context.get('schedule2_tax', 0.0)

    # Child Tax Credit (CTC): $2000 per qualifying child under 17 (simple baseline)
    base_ctc_per_child = 2000.0
    rec.ctc = float(context.get('ctc', rec.dependents_count * base_ctc_per_child))

    # CTC phaseout thresholds per filing status (approximate)
    ctc_phaseout = {'married_filing_jointly':400000,'single':200000,'head_of_household':200000,'married_filing_separately':125000,'qualifying_widow':400000}
    phaseout_start = ctc_phaseout.get(rec.filing_status, 200000)
    if rec.agi > phaseout_start:
        excess = rec.agi - phaseout_start
        # phaseout of $50 per $1000 (approx), apply proportionally
        reduce_amount = (excess // 1000) * 50
        rec.ctc = max(0.0, rec.ctc - reduce_amount)

    rec.other_credits = float(context.get('other_credits', 0.0) or 0.0)

    # Apply nonrefundable credits first
    tax_after_other_credits = max(rec.tax_before_credits + rec.schedule2_tax - rec.other_credits, 0.0)

    # Apply CTC as nonrefundable up to tax_after_other_credits
    ctc_applied_to_tax = min(rec.ctc, tax_after_other_credits)
    tax_after_ctc = tax_after_other_credits - ctc_applied_to_tax

    # Additional Child Tax Credit (refundable portion) - simplified cap
    # allow refundable portion up to min( (rec.ctc - applied), rec.agi * 0.15, 1400 * dependents )
    refundable_cap = min(max(rec.ctc - ctc_applied_to_tax, 0.0), rec.agi * 0.15, 1400.0 * rec.dependents_count)
    rec.actc = refundable_cap

    # If credits are zero but there are dependents, ensure some CTC shows up with P_CREDITS
    if rec.ctc <= 0.0 and rec.dependents_count > 0 and random.random() < P_CREDITS:
        rec.ctc = rec.dependents_count * base_ctc_per_child
        # re-evaluate refundable portion
        refundable_cap = min(max(rec.ctc - min(rec.ctc, tax_after_other_credits), 0.0), rec.agi * 0.15, 1400.0 * rec.dependents_count)
        rec.actc = refundable_cap

    # Earned Income Credit (approximate by dependent count)
    # Use year-insensitive approximate maximums and phaseouts
    eic_max_by_children = {0:600.0, 1:3850.0, 2:6500.0, 3:7300.0}
    num_children = min(rec.dependents_count, 3)
    eic_max = eic_max_by_children.get(num_children, 0.0)
    # phaseout starts roughly at 16000 for single/no kids, higher with kids (simplified)
    eic_phaseout_start = {0:9000,1:22000,2:30000,3:42000}.get(num_children, 9000)
    if rec.agi <= eic_phaseout_start:
        rec.eic = eic_max * (rec.agi / max(1.0, eic_phaseout_start))
    else:
        # linear phaseout to zero over next ~50k
        remaining = max(0.0, 50000 - (rec.agi - eic_phaseout_start))
        rec.eic = eic_max * max(0.0, remaining / 50000.0)

    rec.nonrefundable_credits = rec.other_credits + ctc_applied_to_tax

    rec.total_tax = max(tax_after_ctc, 0.0)

    rec.federal_withholding = _safe_sum(context.get('withholdings', [])) or context.get('federal_withholding', 0.0)
    rec.estimated_payments = context.get('estimated_payments', 0.0)
    rec.total_payments = rec.federal_withholding + rec.estimated_payments + rec.eic + rec.actc

    # If no withholding/payments, with high probability add federal withholding proportional to wages
    if rec.total_payments <= 0.0 and (random.random() < P_WITHHOLDING):
        # withhold between 5-18% of wages for salaried taxpayers
        base = rec.wages or (rec.total_income * 0.1)
        rec.federal_withholding = round(base * random.uniform(0.05, 0.18), 2)
        rec.total_payments = rec.federal_withholding + rec.estimated_payments + rec.eic + rec.actc

    # If still no estimated payments and tax is nontrivial, add occasional estimated payments
    if (not rec.estimated_payments or rec.estimated_payments <= 0.0) and rec.total_tax > 200 and random.random() < P_ESTIMATED:
        # pay between 10% and 50% of expected tax across the year
        rec.estimated_payments = round(rec.total_tax * random.uniform(0.10, 0.5), 2)
        rec.total_payments = rec.federal_withholding + rec.estimated_payments + rec.eic + rec.actc

    # Ensure minimum deduction (standard) is present
    if not rec.deduction_amount or rec.deduction_amount <= 0.0:
        # re-evaluate standard deduction by filing status
        if rec.filing_status in ('married_filing_jointly','qualifying_widow'):
            std = 27000.0
        elif rec.filing_status == 'head_of_household':
            std = 20000.0
        else:
            std = 13850.0
        rec.deduction_amount = std
        rec.standard_deduction_claimed = True

    # Recompute taxable income and tax if we adjusted incomes/adjustments
    rec.qbid = min(0.2 * max(rec.agi - 0.0, 0.0), rec.agi * 0.2)
    rec.taxable_income = max(rec.agi - rec.deduction_amount - rec.qbid, 0.0)
    br = brackets_by_year.get(rec.filing_status, brackets_by_year.get('single'))
    rec.tax_before_credits = compute_progressive_tax(rec.taxable_income, br)
    rec.total_tax = max(rec.tax_before_credits + rec.schedule2_tax - rec.other_credits - min(rec.ctc, rec.tax_before_credits), 0.0)

    # refund/owe
    if rec.total_payments > rec.total_tax:
        rec.refund_amount = rec.total_payments - rec.total_tax
        rec.amount_owed = 0.0
    else:
        rec.amount_owed = rec.total_tax - rec.total_payments
        rec.refund_amount = 0.0

    # Populate top-level context outputs for downstream modules
    context['income_summary'] = {
        'wages': rec.wages,
        'interest': rec.interest_taxable,
        'dividends': rec.dividends_ordinary,
        'capital_gain': rec.capital_gain,
        'other_income': rec.other_income,
        'agi': rec.agi,
    }
    context['deductions'] = {'deduction_amount': rec.deduction_amount}
    context['credits'] = {'ctc': rec.ctc, 'eic': rec.eic, 'other_credits': rec.other_credits}
    context['payments'] = {'withholding': rec.federal_withholding, 'estimated': rec.estimated_payments}

    return rec


def serialize_1040(rec: Form1040Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, bool):
            d[k] = 'Y' if v else 'N'
        elif isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_1040(rec: Form1040Record):
    issues = []
    # basic consistency checks
    try:
        ti = float(rec.taxable_income)
        if ti < 0:
            issues.append('taxable_income negative')
    except Exception:
        issues.append('taxable_income invalid')
    if rec.dependents_count < 0:
        issues.append('dependents_count negative')
    return (len(issues) == 0, issues)
