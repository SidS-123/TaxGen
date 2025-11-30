"""Unit test for form6251 AMT interactions with depreciation and capital gains."""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_6251 import compute_6251, serialize_6251, validate_6251

import random


def test_form6251_depr_and_gains():
    random.seed(2025)
    ctx = {
        'person_meta': {'agi': 200000.0, 'filing_status': 'single'},
        'income_summary': {'taxable_income': 150000.0, 'regular_tax': 22000.0},
        'depreciation': {'total': 40000.0},
        'itemized': {'state_local_taxes': 12000.0},
        'sched_d': {'totals': {'long_term': {'gain_loss': 30000.0}, 'short_term': {'gain_loss': 5000.0}}},
        'carryovers': {'amt_credit': 1000.0}
    }

    rec = compute_6251(2024, ctx)
    ser = serialize_6251(rec)
    ok, issues = validate_6251(rec, ctx)

    assert isinstance(ser, dict)
    assert 'tentative_minimum_tax' in ser
    assert ok, f"Validation failed: {issues}"
    # AMT context should be written
    assert 'amt' in ctx
    # payments should show amt_due key
    assert 'payments' in ctx and 'amt_due' in ctx['payments']

if __name__ == '__main__':
    test_form6251_depr_and_gains()
    print('test_form6251_depr_and_gains passed')
