# generators/sched_3.py
from dataclasses import dataclass, field, asdict
import random, json
from typing import List
from generators.common import INVESTMENT_INCOME_LIMIT_BY_YEAR

@dataclass
class Schedule3Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    credits: dict = field(default_factory=dict)  # e.g., foreign_tax_credit, education_credit, savers_credit
    total_credits: float = 0.0

def compute_schedule_3(year:int, context:dict) -> Schedule3Record:
    rec = Schedule3Record(year=year)
    credits = {}

    # Compute investment proxy (dividends + cap gains + interest)
    investment = context.get('investment_income', 0.0)
    if not investment:
        inv = 0.0
        for x in context.get('1099_divs', []):
            inv += getattr(x, 'box1_dividends', 0.0) + getattr(x, 'box2a_total_capital_gain_distributions', 0.0)
        for b in context.get('1099_b', []):
            inv += max(0.0, getattr(b, 'box1d_proceeds', 0.0) - getattr(b, 'box1e_cost_basis', 0.0))
        for i in context.get('1099_int', []):
            inv += getattr(i, 'box1_interest', 0.0) + getattr(i, 'box8_tax_exempt_interest', 0.0)
        investment = round(inv,2)

    agi = context.get('agi', 0.0)

    # Foreign tax credit: look for explicit foreign tax paid fields or approximate from dividends
    foreign_paid = context.get('foreign_tax_paid', 0.0)
    if not foreign_paid:
        fp = 0.0
        for d in context.get('1099_divs', []):
            fp += getattr(d, 'foreign_tax_paid', 0.0)
        foreign_paid = round(fp,2)
    if foreign_paid > 0 or investment > 2000:
        ftc = min(foreign_paid if foreign_paid>0 else investment * 0.05, foreign_paid + investment * 0.03)
        credits['foreign_tax_credit'] = round(max(20.0, ftc),2)

    # Education credits: prefer 1098-T tuition or context 'tuition_paid'
    tuition = context.get('tuition_paid', 0.0)
    for t in context.get('1098_t', []):
        tuition += getattr(t, 'box1_payments_received', 0.0)
    meta = context.get('person_meta', {})
    dependents = meta.get('dependents', []) if meta else context.get('dependents', [])
    student_count = sum(1 for d in dependents if (17 <= d.get('age',99) <= 24) or d.get('student', False))
    if student_count == 0 and context.get('student', False):
        student_count = 1
    if tuition > 0 or student_count > 0:
        aotc_per_student = min(2500.0, tuition * 0.5 if tuition>0 else 1500.0)
        phaseout_start = 80000.0 if context.get('filing_status','single') == 'single' else 160000.0
        reduction = 0.0
        if agi > phaseout_start:
            reduction = (agi - phaseout_start) * 0.05
        total_aotc = max(0.0, (aotc_per_student * student_count) - reduction)
        if total_aotc > 0:
            credits['education_credit'] = round(total_aotc,2)

    # Retirement savers credit (simplified)
    contributions = context.get('retirement_contributions', 0.0)
    for b in context.get('w2_box12_list', []):
        if isinstance(b, dict):
            contributions += float(b.get('D', 0.0))
    if contributions > 0:
        if agi <= 20000:
            rate = 0.5
        elif agi <= 40000:
            rate = 0.2
        elif agi <= 70000:
            rate = 0.1
        else:
            rate = 0.0
        rsc = min(2000.0, contributions * rate)
        if rsc > 0:
            credits['retirement_savers_credit'] = round(rsc,2)

    # Child and dependent care passthrough
    sched2441 = context.get('sched_2441', None)
    if sched2441 and getattr(sched2441, 'credit_amount', 0.0):
        credits['child_and_dependent_care_credit'] = round(getattr(sched2441, 'credit_amount', 0.0),2)
    else:
        childcare = context.get('childcare_expenses', 0.0)
        if childcare > 0 and dependents:
            cdc = min(6000.0, childcare * 0.2)
            credits['child_and_dependent_care_credit'] = round(cdc,2)

    # Misc small credits
    if random.random() < 0.08:
        credits['energy_credit'] = round(random.uniform(100,1000),2)

    if sum(credits.values()) <= 0:
        credits['misc_credit'] = round(random.uniform(20,300),2)

    rec.credits = credits
    rec.total_credits = round(sum(credits.values()),2)
    return rec

def serialize_schedule_3(rec:Schedule3Record):
    d = asdict(rec)
    d['credits'] = json.dumps(rec.credits)
    for k,v in d.items():
        if v is None: d[k] = ""
        elif isinstance(v,float): d[k] = f"{v:.2f}"
    return d
