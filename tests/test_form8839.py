import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_8839 import compute_8839, serialize_8839, validate_8839


def test_form8839_basic():
    ctx = {'adoption_events': [True], 'adoption_expenses': 8000.0, 'person_meta': {'agi': 100000}}
    rec = compute_8839(2024, ctx)
    ser = serialize_8839(rec)
    ok, issues = validate_8839(rec, ctx) if 'validate_8839' in globals() else (True, [])
    assert isinstance(ser, dict)

if __name__ == '__main__':
    test_form8839_basic()
    print('test_form8839_basic passed')
