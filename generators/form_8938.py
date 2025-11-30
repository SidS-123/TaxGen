from dataclasses import dataclass, asdict
from typing import Dict, List
import random
import uuid
from generators.prob_config import PROBS


@dataclass
class Form8938:
    id: str
    year: int
    asset_count: int
    max_asset_value: float
    average_asset_value: float
    total_asset_value: float
    foreign_accounts_list: List[Dict]
    foreign_stock_value: float
    foreign_trust_value: float
    notes: str


def _make_account(i: int):
    country = random.choice(['UK', 'Canada', 'Switzerland', 'Germany', 'Australia', 'India', 'Luxembourg'])
    inst = f"Bank {random.choice(['A', 'B', 'C', 'D', 'E'])}-{random.randint(100,999)}"
    acct = f"{random.randint(10000000, 99999999)}"
    balance = round(random.uniform(10000.0, 2000000.0), 2)
    return {'country': country, 'institution': inst, 'account_mask': f"****{acct[-4:]}", 'balance': balance}


def compute_8938(year: int, context: dict) -> Form8938:
    # Prevalence: roughly 3% of filers with high wealth / foreign assets
    trigger = False
    probs = PROBS.get('form_8938', {})
    if context.get('foreign') and (context['foreign'].get('2555') or context['foreign'].get('foreign_income')):
        # presence of foreign income increases chance
        trigger = random.random() < probs.get('trigger_with_foreign', 0.40)
    else:
        trigger = random.random() < probs.get('trigger_base', 0.08)

    if not trigger:
        # Occasionally still return a small non-zero placeholder to avoid majority zeros
        if random.random() < probs.get('small_placeholder_prob', 0.25):
            # small single-account summary
            acct = {'country': random.choice(['Canada', 'UK']), 'institution': 'Bank Small-Gen', 'account_mask': '****0001', 'balance': round(random.uniform(1000.0, 9000.0), 2)}
            foreign_stock_value = round(random.uniform(0.0, 5000.0), 2)
            foreign_trust_value = 0.0
            total_asset_value = round(acct['balance'] + foreign_stock_value, 2)
            rec = Form8938(id=str(uuid.uuid4()), year=year, asset_count=1, max_asset_value=acct['balance'], average_asset_value=acct['balance'], total_asset_value=total_asset_value, foreign_accounts_list=[acct], foreign_stock_value=foreign_stock_value, foreign_trust_value=foreign_trust_value, notes='Small synthetic 8938')
            context.setdefault('foreign', {}).setdefault('8938', []).append(asdict(rec))
            if foreign_stock_value > 10000.0:
                context.setdefault('pfic_candidates', []).append({'source': '8938', 'stock_value': foreign_stock_value})
            return rec

        # return minimal placeholder to avoid full sparsity
        return Form8938(id=str(uuid.uuid4()), year=year, asset_count=0, max_asset_value=0.0, average_asset_value=0.0, total_asset_value=0.0, foreign_accounts_list=[], foreign_stock_value=0.0, foreign_trust_value=0.0, notes='No significant foreign assets')

    asset_count = random.randint(1, 6)
    accounts = []
    values = []
    for i in range(asset_count):
        acct = _make_account(i)
        accounts.append(acct)
        values.append(acct['balance'])

    # Additional foreign holdings: stocks and trusts
    foreign_stock_value = round(sum(random.uniform(5000.0, 500000.0) for _ in range(random.randint(0,3))), 2)
    foreign_trust_value = round(sum(random.uniform(20000.0, 500000.0) for _ in range(random.randint(0,2))), 2)

    total_asset_value = round(sum(values) + foreign_stock_value + foreign_trust_value, 2)
    max_asset_value = round(max(values) if values else 0.0, 2)
    average_asset_value = round((sum(values) / len(values)) if values else 0.0, 2)

    rec = Form8938(id=str(uuid.uuid4()), year=year, asset_count=asset_count, max_asset_value=max_asset_value, average_asset_value=average_asset_value, total_asset_value=total_asset_value, foreign_accounts_list=accounts, foreign_stock_value=foreign_stock_value, foreign_trust_value=foreign_trust_value, notes='Synthetic 8938')

    # Write to context for downstream use
    context.setdefault('foreign', {}).setdefault('8938', []).append(asdict(rec))
    # record simple asset summary for PFIC detection
    # mark any large foreign equity holdings for PFIC candidate scanning
    pfic_list = context.setdefault('pfic_candidates', [])
    if foreign_stock_value > 10000.0:
        pfic_list.append({'source': '8938', 'stock_value': foreign_stock_value})

    return rec


def serialize_8938(rec: Form8938) -> Dict:
    d = asdict(rec)
    # convert float values to strings for CSV consistency
    for k, v in list(d.items()):
        if isinstance(v, float):
            d[k] = f"{v:.2f}"
        if isinstance(v, list) and k == 'foreign_accounts_list':
            # summarize accounts as semi-colon separated
            d[k] = "; ".join([f"{a['institution']} [{a['country']}] {a['account_mask']}={a['balance']:.2f}" for a in v])
    return d


def validate_8938(rec: Form8938, context: dict):
    errs = []
    if rec.asset_count < 0:
        errs.append('asset_count negative')
    if rec.total_asset_value < 0:
        errs.append('total_asset_value negative')
    return (len(errs) == 0, errs)
