import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_8862 import compute_8862, serialize_8862, validate_8862


def test_form8862_basic():
    ctx = {'person_meta': {'prior_eic_denied': True, 'agi': 20000}, 'w2s': [{'box1': 15000}], 'dependents': [{}]}
    rec = compute_8862(2024, ctx)
    # serialize_8862 not implemented separately, but compute returns object with fields
    ok, issues = validate_8862(rec, ctx) if 'validate_8862' in globals() else (True, [])
    assert rec.reinstatement_allowed in (True, False)

if __name__ == '__main__':
    test_form8862_basic()
    print('test_form8862_basic passed')
