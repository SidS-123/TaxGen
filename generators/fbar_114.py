from dataclasses import dataclass, asdict
from typing import Dict, List
import uuid
import random
from generators.prob_config import PROBS


@dataclass
class FBARAccount:
    institution: str
    account_mask: str
    country: str
    max_balance: float


@dataclass
class FormFBAR:
    id: str
    year: int
    total_max_balance: float
    account_count: int
    report_required: bool
    accounts: List[FBARAccount]
    linked_8938_ids: List[str]
    notes: str


def compute_fbar_114(year: int, context: dict) -> FormFBAR:
    """Gather foreign account max balances and determine FBAR filing requirement.

    Uses `context['foreign']['8938']` entries when available to include accounts.
    If the aggregate max balance across all foreign accounts exceeds $10,000,
    a filing is required. Returns a FormFBAR dataclass and writes a record
    into `context['foreign']['fbar']` for downstream use.
    """
    accounts: List[FBARAccount] = []
    linked_8938_ids = []

    for rec in context.get('foreign', {}).get('8938', []):
        linked_8938_ids.append(rec.get('id'))
        # the stored 8938 record used asdict earlier should contain a
        # `foreign_accounts_list` as a list of dicts when written to context
        for a in rec.get('foreign_accounts_list', []):
            inst = a.get('institution', 'Unknown')
            mask = a.get('account_mask', '****0000')
            country = a.get('country', 'Unknown')
            max_bal = float(a.get('balance', 0.0))
            accounts.append(FBARAccount(institution=inst, account_mask=mask, country=country, max_balance=round(max_bal, 2)))

    # also allow any manually added 'fbar_sources' in context for other pipelines
    for a in context.get('foreign', {}).get('fbar_sources', []):
        accounts.append(FBARAccount(institution=a.get('institution', 'Unknown'), account_mask=a.get('account_mask', '****0000'), country=a.get('country', 'Unknown'), max_balance=round(float(a.get('max_balance', 0.0)), 2)))

    total_max = round(sum(a.max_balance for a in accounts), 2)
    # If no accounts found, occasionally create a small synthetic account to avoid sparse output
    if not accounts and random.random() < PROBS.get('fbar_114', {}).get('fabricate_small_account_prob', 0.10):
        accounts.append(FBARAccount(institution='Bank Small-Gen', account_mask='****1000', country='Canada', max_balance=round(random.uniform(2000.0, 9000.0), 2)))
        total_max = round(sum(a.max_balance for a in accounts), 2)

    report_required = total_max > 10000.0 or any(a.max_balance > 10000.0 for a in accounts)

    result = FormFBAR(id=str(uuid.uuid4()), year=year, total_max_balance=total_max, account_count=len(accounts), report_required=report_required, accounts=accounts, linked_8938_ids=linked_8938_ids, notes='Synthetic FBAR summary')

    # persist to context for UI/ZIP inclusion
    context.setdefault('foreign', {}).setdefault('fbar', []).append(asdict(result))

    # add compliance flag
    if report_required:
        context.setdefault('compliance_flags', {}).setdefault('fbar_required', True)

    return result


def serialize_fbar_114(rec: FormFBAR) -> Dict:
    d = asdict(rec)
    # prepare accounts summary
    accounts = rec.accounts
    d['accounts_summary'] = '; '.join([f"{a.institution} [{a.country}] {a.account_mask}={a.max_balance:.2f}" for a in accounts])
    d['total_max_balance'] = f"{rec.total_max_balance:.2f}"
    d['report_required'] = 'Y' if rec.report_required else 'N'
    d['account_count'] = rec.account_count
    d.pop('accounts', None)
    return d


def validate_fbar_114(rec: FormFBAR, context: dict):
    errs = []
    if rec.total_max_balance < 0:
        errs.append('total_max_balance negative')
    if rec.account_count != len(rec.accounts):
        errs.append('account_count mismatch')
    return (len(errs) == 0, errs)
