"""Generate and validate 1040-series records using available generators.
"""
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import random
import json
from generators.form_1040 import compute_1040, serialize_1040, validate_1040
from generators.form_1040_nr import compute_1040_nr, serialize_1040_nr, validate_1040_nr
from generators.form_1040_x import compute_1040_x, serialize_1040_x, validate_1040_x
from generators.form_1040_es import compute_1040_es, serialize_1040_es, validate_1040_es


def make_sample_context():
    # Minimal synthetic context with a few W-2 style dicts and withholdings
    ctx = {}
    ctx['w2s'] = [
        {'box1_wages': 52000.00},
        {'box1_wages': 30000.00},
    ]
    ctx['1099_divs'] = []
    ctx['1099_r'] = []
    ctx['1099_int'] = []
    ctx['1099_b'] = []
    ctx['other_income'] = 0.0
    ctx['withholdings'] = [4500.00]
    ctx['federal_withholding'] = 4500.00
    ctx['standard_deduction_claimed'] = True
    ctx['ctc'] = 0.0
    ctx['eic'] = 0.0
    ctx['actc'] = 0.0
    return ctx


def main():
    random.seed(42)
    year = 2024
    ctx = make_sample_context()

    print('--- Computing Form 1040 ---')
    rec1040 = compute_1040(year, ctx)
    ok, issues = validate_1040(rec1040)
    print('Valid:', ok, 'Issues:', issues)
    print('Serialized:', json.dumps(serialize_1040(rec1040), indent=2))

    print('\n--- Computing Form 1040-NR ---')
    rec_nr = compute_1040_nr(year, ctx)
    ok, issues = validate_1040_nr(rec_nr)
    print('Valid:', ok, 'Issues:', issues)
    print('Serialized:', json.dumps(serialize_1040_nr(rec_nr), indent=2))

    print('\n--- Computing Form 1040-ES ---')
    rec_es = compute_1040_es(year, ctx)
    ok, issues = validate_1040_es(rec_es)
    print('Valid:', ok, 'Issues:', issues)
    print('Serialized:', json.dumps(serialize_1040_es(rec_es), indent=2))

    print('\n--- Computing Form 1040-X (amendment) ---')
    # create an amended version by tweaking AGI
    amended_ctx = dict(ctx)
    amended_ctx['other_income'] = 5000.0
    amended = compute_1040(year, amended_ctx)
    # pass original and amended into context for 1040-x
    xctx = {'original_1040': rec1040, 'amended_1040': amended, 'amend_reason': 'Correction: report additional freelance income.'}
    rec_x = compute_1040_x(year, xctx)
    ok, issues = validate_1040_x(rec_x)
    print('Valid:', ok, 'Issues:', issues)
    print('Serialized:', json.dumps(serialize_1040_x(rec_x), indent=2))


if __name__ == '__main__':
    main()
