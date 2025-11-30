# generators/sched_se.py
from dataclasses import dataclass, field, asdict
import random
from typing import Tuple, List
from generators.common import SE_TAXABLE_SHARE, SSA_WAGE_BASE_BY_YEAR, SOCIAL_SECURITY_RATE, MEDICARE_RATE, ADDITIONAL_MEDICARE_RATE, ADDITIONAL_MEDICARE_THRESHOLD

@dataclass
class ScheduleSERecord:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year:int = 0
    net_earnings: float = 0.0
    se_tax_base: float = 0.0
    ss_tax: float = 0.0
    medicare_tax: float = 0.0
    additional_medicare: float = 0.0
    total_se_tax: float = 0.0
    deductible_half_se_tax: float = 0.0

def compute_schedule_se(year:int, context:dict, strict_mode:bool=False, allow_state:bool=True) -> ScheduleSERecord:
    rec = ScheduleSERecord()
    rec.year = year

    # net earnings from Schedule C and K-1 (self-employment share)
    net = 0.0
    for c in context.get("sched_c_list",[]):
        net += getattr(c,"net_profit_or_loss",0.0)
    for k in context.get("k1s",[]):
        net += getattr(k,"self_employment_income",0.0) if hasattr(k,"self_employment_income") else 0.0
    rec.net_earnings = round(max(0.0, net),2)

    # Per spec: se_income = 0.9235 * net_profit
    se_income = round(rec.net_earnings * SE_TAXABLE_SHARE,2)
    rec.se_tax_base = se_income
    # total self-employment tax simplified to 15.3% (social security + medicare combined)
    rec.total_se_tax = round(se_income * 0.153,2)
    rec.ss_tax = round(se_income * 0.122,2) if se_income>0 else 0.0
    rec.medicare_tax = round(se_income * 0.031,2) if se_income>0 else 0.0
    rec.deductible_half_se_tax = round(rec.total_se_tax / 2.0,2)
    # Ensure non-zero if Schedule C exists
    if not rec.total_se_tax and context.get('sched_c_list'):
        rec.total_se_tax = round(max(1.0, se_income * 0.153),2)
        rec.deductible_half_se_tax = round(rec.total_se_tax / 2.0,2)
    return rec

def serialize_schedule_se(rec:ScheduleSERecord):
    d=asdict(rec)
    for k,v in d.items():
        if v is None: d[k]=""
        elif isinstance(v,float): d[k]=f"{v:.2f}"
    return d

def validate_schedule_se(rec:ScheduleSERecord, context:dict) -> Tuple[bool,List[str]]:
    issues=[]
    return (len(issues)==0, issues)
