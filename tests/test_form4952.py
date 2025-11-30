import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_4952 import compute_4952, serialize_4952, validate_4952

import random


def test_form4952_basic():
    random.seed(1)
    ctx = {
        'person_meta': {'agi': 120000},
        '1099_int': [{'amount': 500.0}],
        '1099_div': [{'ordinary_dividends': 200.0}],
        'investment_interest_paid': 800.0
    }
    rec = compute_4952(2024, ctx)
    ser = serialize_4952(rec)
    ok, issues = validate_4952(rec, ctx)
    assert isinstance(ser, dict)
    assert 'allowed_deduction' in ser
    assert ok

if __name__ == '__main__':
    test_form4952_basic()
    print('test_form4952_basic passed')
