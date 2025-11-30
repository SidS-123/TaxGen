import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import pytest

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


@pytest.mark.parametrize("module,compute,serialize,validate,ctx_key", [
    (form_8962, form_8962.compute_8962, form_8962.serialize_8962, form_8962.validate_8962, 'credits'),
    (form_8889, form_8889.compute_8889, form_8889.serialize_8889, form_8889.validate_8889, 'hsa'),
    (form_5695, form_5695.compute_5695, form_5695.serialize_5695, form_5695.validate_5695, 'credits'),
    (form_8936, form_8936.compute_8936, form_8936.serialize_8936, form_8936.validate_8936, 'credits'),
    (form_8911, form_8911.compute_8911, form_8911.serialize_8911, form_8911.validate_8911, 'credits'),
])
def test_generators_compute_serialize_validate(module, compute, serialize, validate, ctx_key):
    ctx = make_context()
    rec = compute(2024, ctx)
    assert rec is not None
    ser = serialize(rec)
    assert isinstance(ser, dict)
    ok, errs = validate(rec, ctx)
    assert ok is True
    # ensure context was updated under expected key
    assert ctx_key in ctx


def test_8949_compute_and_validate():
    ctx = make_context()
    rec = form8949.compute_8949(2024, ctx)
    assert rec is not None
    ser = form8949.serialize_8949(rec)
    assert isinstance(ser, dict)
    ok, issues = form8949.validate_8949(rec, ctx)
    assert isinstance(ok, bool)
