"""Smoke script to exercise newly added generator modules.
Runs a set of compute_ functions with a minimal context and prints results.
"""
import json
import traceback
import sys
from pathlib import Path

# Ensure repository root is on sys.path so `generators` can be imported
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from generators import form_8962, form_8889, form_5695, form_8936, form_8911, form8949


def make_context():
    return {
        '1040': {'agi': 45000.0, 'tax_payments': 1000.0, 'nonrefundable_credits': 0.0, 'adjustments': 0.0, 'additional_taxes': 0.0},
        '1095a_records': [{'monthly_premiums': [300.0]*12, 'aptc_total': 1800.0}],
        'household': {'size': 2},
        'poverty_guidelines': {'2': 20000.0},
        'hsa': {'5498sa': [{'contributions': 1200.0, 'employer_contributions': 200.0}], 'contributions_manual': 0.0, 'distributions': 100.0},
        'home': {'solar_cost': 8000.0, 'fuel_cell_cost': 0.0, 'ev_charger_cost': 1200.0},
        'vehicles': [{'ev': True, 'make_model': 'Test EV', 'price': 35000.0}],
        '1099_b': [],
        '4797': [],
        'broker_profiles': [{'broker': 'yes'}],
        'person_meta': {'investor': True, 'filing_status': 'joint'},
        '5498_records': [{'traditional_ira_contributions': 2000.0, 'roth_ira_contributions': 500.0}],
    }


def run_one(name, compute_fn, serialize_fn, ctx):
    print('\n=== Running', name, '===')
    try:
        rec = compute_fn(2024, ctx)
        ser = serialize_fn(rec) if serialize_fn else None
        print('Serialized:', json.dumps(ser, indent=2))
    except Exception:
        print('Error running', name)
        traceback.print_exc()


def main():
    ctx = make_context()

    run_one('Form 8962', form_8962.compute_8962, form_8962.serialize_8962, ctx)
    run_one('Form 8889', form_8889.compute_8889, form_8889.serialize_8889, ctx)
    run_one('Form 5695', form_5695.compute_5695, form_5695.serialize_5695, ctx)
    run_one('Form 8936', form_8936.compute_8936, form_8936.serialize_8936, ctx)
    run_one('Form 8911', form_8911.compute_8911, form_8911.serialize_8911, ctx)

    # also exercise the existing 8949 scaffold
    try:
        print('\n=== Running Form 8949 ===')
        r = form8949.compute_8949(2024, ctx)
        print('Form8949 result totals:', json.dumps(ctx.get('sched_d', {}).get('totals', {}), indent=2))
    except Exception:
        print('Error running Form 8949')
        traceback.print_exc()

    print('\n=== Context snapshot keys:')
    keys = sorted(k for k in ctx.keys())
    print(keys)


if __name__ == '__main__':
    main()
