#!/usr/bin/env python
import sys, os, json, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
from types import SimpleNamespace

# import compute/serialize functions
from generators.sched_1 import compute_schedule_1, serialize_schedule_1
from generators.sched_2 import compute_schedule_2, serialize_schedule_2
from generators.sched_3 import compute_schedule_3, serialize_schedule_3
from generators.sched_a import compute_schedule_a, serialize_schedule_a
from generators.sched_b import compute_schedule_b, serialize_schedule_b
from generators.sched_c import ScheduleCRecord, compute_schedule_c, serialize_schedule_c
from generators.sched_d import compute_schedule_d, serialize_schedule_d
from generators.sched_e import compute_schedule_e, serialize_schedule_e
from generators.sched_eic import compute_schedule_eic, serialize_schedule_eic
from generators.sched_f import compute_schedule_f, serialize_schedule_f
from generators.sched_r import compute_schedule_r, serialize_schedule_r
from generators.sched_se import compute_schedule_se, serialize_schedule_se
from generators.sched_8812 import compute_schedule_8812, serialize_schedule_8812

schedules = [
    ('sched_1', compute_schedule_1, serialize_schedule_1),
    ('sched_2', compute_schedule_2, serialize_schedule_2),
    ('sched_3', compute_schedule_3, serialize_schedule_3),
    ('sched_a', compute_schedule_a, serialize_schedule_a),
    ('sched_b', compute_schedule_b, serialize_schedule_b),
    ('sched_c', compute_schedule_c, serialize_schedule_c),
    ('sched_d', compute_schedule_d, serialize_schedule_d),
    ('sched_e', compute_schedule_e, serialize_schedule_e),
    ('sched_eic', compute_schedule_eic, serialize_schedule_eic),
    ('sched_f', compute_schedule_f, serialize_schedule_f),
    ('sched_r', compute_schedule_r, serialize_schedule_r),
    ('sched_se', compute_schedule_se, serialize_schedule_se),
    ('sched_8812', compute_schedule_8812, serialize_schedule_8812),
]

def is_zero_like(v):
    if v is None:
        return True
    if isinstance(v, (int, float)):
        return float(v) == 0.0
    s = str(v).strip()
    if s in ('', '0', '0.00', '[]', '{}'):
        return True
    # JSON dumps of lists/dicts
    if s.startswith('[') or s.startswith('{'):
        try:
            obj = json.loads(s)
            if isinstance(obj, (list, dict)) and len(obj) == 0:
                return True
        except Exception:
            pass
    return False

runs = 5
results = {name: 0 for name,_,_ in schedules}
per_run_details = []

for run in range(runs):
    # build a varied context
    w2 = SimpleNamespace(box1_wages=random.choice([0,40000,90000]))
    sched_c = ScheduleCRecord()
    sched_c.year = 2024
    sched_c.business_name = "TestBiz"
    sched_c.gross_receipts = 80000.00
    sched_c.cogs = 5000.00
    sched_c.expenses = {"advertising":2000.0, "contract_labor":8000.0, "other":15000.0}
    sched_c.total_expenses = sum(sched_c.expenses.values())
    sched_c.net_profit_or_loss = round(sched_c.gross_receipts - sched_c.cogs - sched_c.total_expenses,2)

    int1 = SimpleNamespace(box1_interest=random.choice([0.0, 500.0]), box8_tax_exempt_interest=0.0, payer_name='Bank A', payer_tin='12345')
    div1 = SimpleNamespace(box1_dividends=random.choice([0.0, 200.0]), box2a_total_capital_gain_distributions=0.0, payer_name='Invest Co', payer_tin='54321')
    b1 = SimpleNamespace(box1d_proceeds=50000.0, box1e_cost_basis=20000.0, box1a_description="Stock")
    dependents = [ {"name":"Child One","age":8}, {"name":"Child Two","age":5} ]

    context = {
        'w2s': [w2],
        'sched_c_list': [sched_c],
        '1099_int': [int1] if random.random() < 0.9 else [],
        '1099_divs': [div1] if random.random() < 0.9 else [],
        '1099_b': [b1] if random.random() < 0.6 else [],
        'k1s': [],
        'person_meta': {'dependents': dependents, 'age': random.choice([30,66])},
        'filing_status': random.choice(['single','married_filing_jointly']),
        'marketplace_insurance': random.random() < 0.4,
        'agi': random.choice([0, 50000, 200000]),
        # Seed farming and rental ownership to exercise sched_f and sched_e consistently
        'farming': True,
        'owns_rental': True,
        'owns_home': random.random() < 0.7,
    }

    run_result = {}
    for name, compute_fn, serialize_fn in schedules:
        try:
            rec = compute_fn(2024, context)
            serialized = serialize_fn(rec)
            # serialized may be JSON string or dict; normalize to dict
            serialized_dict = None
            if serialized is None:
                serialized_dict = {}
            elif isinstance(serialized, str):
                try:
                    serialized_dict = json.loads(serialized)
                except Exception:
                    serialized_dict = { 'value': serialized }
            elif isinstance(serialized, dict):
                serialized_dict = serialized
            else:
                try:
                    serialized_dict = dict(serialized.__dict__)
                except Exception:
                    serialized_dict = {'value': str(serialized)}

            # count non-id/year keys
            keys = [k for k in serialized_dict.keys() if k not in ('id','year')]
            if not keys:
                majority = True
            else:
                zero_count = sum(1 for k in keys if is_zero_like(serialized_dict.get(k)))
                majority = zero_count > (len(keys) / 2.0)
            if majority:
                results[name] += 1
            run_result[name] = {'majority_zero': majority, 'zero_count': zero_count if keys else None, 'total_fields': len(keys)}
        except Exception as e:
            import traceback
            run_result[name] = {'error': str(e), 'traceback': traceback.format_exc()}
    per_run_details.append(run_result)

# summarize
print(json.dumps({'runs': runs, 'schedule_majority_zero_counts': results, 'per_run': per_run_details}, indent=2))
