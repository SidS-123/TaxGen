import sys, os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from generators.form_2439 import compute_2439, serialize_2439, validate_2439


def test_form2439_basic():
    ctx = {'1099_div': [{'box1a': 100.0, 'box1b': 80.0, 'box1c': 20.0}]}
    rec = compute_2439(2024, ctx)
    ser = serialize_2439(rec)
    ok, issues = validate_2439(rec, ctx)
    assert isinstance(ser, dict)
    assert float(ser.get('box1a_total_distributions', 0)) >= 0
    assert ok

if __name__ == '__main__':
    test_form2439_basic()
    print('test_form2439_basic passed')
