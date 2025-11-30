import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_972 import compute_972, serialize_972, validate_972


def test_form972_basic():
    ctx = {'person_meta': {'state': 'CA', 'filing_status': 'Married Filing Jointly'}, 'w2s': [{'box1': 60000}]}
    rec = compute_972(2024, ctx)
    assert hasattr(rec, 'amount_allocated_to_spouse')

if __name__ == '__main__':
    test_form972_basic()
    print('test_form972_basic passed')
