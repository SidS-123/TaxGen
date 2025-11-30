import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_8615 import compute_8615, serialize_8615, validate_8615


def test_form8615_basic():
    ctx = {'dependents': [{'name': 'Junior', 'age': 16, 'unearned_income': 3000.0, 'withheld': 0.0}], 'income_summary': {'marginal_rate': 0.22}}
    rec = compute_8615(2024, ctx)
    ser = serialize_8615(rec)
    ok, issues = validate_8615(rec, ctx)
    assert isinstance(ser, dict)
    assert rec.tax_on_child >= 0
    assert ok

if __name__ == '__main__':
    test_form8615_basic()
    print('test_form8615_basic passed')
