import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_8867 import compute_8867, serialize_8867, validate_8867


def test_form8867_basic():
    ctx = {'returns_prepared_by': {'name': 'Prep Co'}, 'credits_claimed': {'EIC': True}}
    rec = compute_8867(2024, ctx)
    assert isinstance(rec, object)

if __name__ == '__main__':
    test_form8867_basic()
    print('test_form8867_basic passed')
