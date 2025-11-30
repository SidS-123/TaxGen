"""Simple unit test for form8949 compute/validate behavior.
This script can be run directly: `python tests/test_form8949.py`.
"""
import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_8949 import compute_8949, serialize_8949, validate_8949
import random


def test_form8949_with_1099b():
    random.seed(12345)
    ctx = {
        '1099_b': [
            {'proceeds': 15000.00, 'cost_basis': 10000.00, 'date_acquired': '2023-01-15', 'date_sold': '2023-07-01', 'covered': True, 'wash_sale': False, 'cusip': 'ABC123', 'description': 'Test sale 1'},
            {'proceeds': 5000.00, 'cost_basis': 7000.00, 'date_acquired': '2021-03-10', 'date_sold': '2024-05-20', 'covered': True, 'wash_sale': True, 'cusip': 'XYZ789', 'description': 'Test sale 2'},
        ],
        'person_meta': {'investor': True}
    }

    rec = compute_8949(2024, ctx)
    ser = serialize_8949(rec)
    ok, issues = validate_8949(rec, ctx)

    # basic assertions
    assert isinstance(ser, dict)
    assert 'transactions' in ser
    assert len(ser['transactions']) >= 1
    # at least one transaction should have non-zero proceeds
    assert any(float(t.get('proceeds') or 0) > 0 for t in ser['transactions'])
    assert ok, f"Validation failed: {issues}"


if __name__ == '__main__':
    test_form8949_with_1099b()
    print('test_form8949_with_1099b passed')
