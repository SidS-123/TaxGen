import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_2441 import compute_2441, serialize_2441, validate_2441


def test_form2441_basic():
    ctx = {'person_meta': {'dependents': [{'age': 4}] , 'agi': 30000}, 'childcare_payments': 2500.0, 'w2s': [{'box10': 200.0}]}
    rec = compute_2441(2024, ctx)
    ser = serialize_2441(rec)
    ok, issues = validate_2441(rec, ctx)
    assert isinstance(ser, dict)
    assert 'credit_amount_allowed' in ser
    assert ok

if __name__ == '__main__':
    test_form2441_basic()
    print('test_form2441_basic passed')
