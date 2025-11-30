import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from generators import fbar_114, form_8938


def make_8938_entry(id='e1', balance=15000.0, country='UK'):
    return {
        'id': id,
        'year': 2024,
        'asset_count': 1,
        'max_asset_value': balance,
        'average_asset_value': balance,
        'total_asset_value': balance,
        'foreign_accounts_list': [
            {'institution': 'Bank X', 'account_mask': '****1234', 'country': country, 'balance': balance}
        ],
        'foreign_stock_value': 0.0,
        'foreign_trust_value': 0.0,
        'notes': 'test 8938'
    }


def test_fbar_triggers_when_8938_over_threshold():
    ctx = {'1040': {'agi': 100000.0}, 'foreign': {}}
    # place a synthetic 8938 entry with one account > $10k
    ctx['foreign']['8938'] = [make_8938_entry(id='t1', balance=20000.0, country='Switzerland')]

    rec = fbar_114.compute_fbar_114(2024, ctx)
    assert rec is not None
    assert rec.report_required is True
    # context should now contain persisted fbar record
    assert 'fbar' in ctx['foreign']
    assert ctx.get('compliance_flags', {}).get('fbar_required', False) is True

    ser = fbar_114.serialize_fbar_114(rec)
    assert isinstance(ser, dict)
    assert ser['report_required'] == 'Y'
    assert 'Bank X' in ser['accounts_summary']


def test_fbar_not_required_for_small_accounts():
    ctx = {'1040': {'agi': 50000.0}, 'foreign': {}}
    ctx['foreign']['8938'] = [make_8938_entry(id='t2', balance=5000.0, country='Canada')]

    rec = fbar_114.compute_fbar_114(2024, ctx)
    assert rec is not None
    assert rec.report_required is False
    ser = fbar_114.serialize_fbar_114(rec)
    assert ser['report_required'] == 'N'
    # ensure no compliance flag set
    assert ctx.get('compliance_flags', {}).get('fbar_required', False) is False
