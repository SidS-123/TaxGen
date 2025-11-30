#!/usr/bin/env python
import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from types import SimpleNamespace

# import schedule compute/serialize functions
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

# Build rich context
w2 = SimpleNamespace(box1_wages=40000.00)
# Create a Schedule C record manually with a positive net profit
sched_c = ScheduleCRecord()
sched_c.year = 2024
sched_c.business_name = "TestBiz"
sched_c.gross_receipts = 80000.00
sched_c.cogs = 5000.00
sched_c.expenses = {"advertising":2000.0, "contract_labor":8000.0, "other":15000.0}
sched_c.total_expenses = sum(sched_c.expenses.values())
sched_c.net_profit_or_loss = round(sched_c.gross_receipts - sched_c.cogs - sched_c.total_expenses,2)

int1 = SimpleNamespace(box1_interest=500.0, box8_tax_exempt_interest=0.0)
div1 = SimpleNamespace(box1_dividends=200.0, box2a_total_capital_gain_distributions=0.0)
# 1099-B with capital gain
b1 = SimpleNamespace(box1d_proceeds=50000.0, box1e_cost_basis=20000.0, box1a_description="Stock")

# dependents list
dependents = [ {"name":"Child One","age":8}, {"name":"Child Two","age":5} ]

context = {
    'w2s': [w2],
    'sched_c_list': [sched_c],
    '1099_int': [int1],
    '1099_divs': [div1],
    '1099_b': [b1],
    'k1s': [],
    'person_meta': {'dependents': dependents},
    'filing_status': 'single',
    'marketplace_insurance': True,
    'agi': 250000.0,
    # enable farming to force Schedule F generation in the seed
    'farming': True
}

schedules = [
    ('sched_1', compute_schedule_1, serialize_schedule_1),
    ('sched_c', compute_schedule_c, serialize_schedule_c),
    ('sched_se', compute_schedule_se, serialize_schedule_se),
    ('sched_2', compute_schedule_2, serialize_schedule_2),
    ('sched_3', compute_schedule_3, serialize_schedule_3),
    ('sched_a', compute_schedule_a, serialize_schedule_a),
    ('sched_b', compute_schedule_b, serialize_schedule_b),
    ('sched_d', compute_schedule_d, serialize_schedule_d),
    ('sched_e', compute_schedule_e, serialize_schedule_e),
    ('sched_eic', compute_schedule_eic, serialize_schedule_eic),
    ('sched_8812', compute_schedule_8812, serialize_schedule_8812),
    ('sched_f', compute_schedule_f, serialize_schedule_f),
    ('sched_r', compute_schedule_r, serialize_schedule_r),
]

results = {}
for name, compute_fn, serialize_fn in schedules:
    try:
        # Special-case: if context already contains a seeded ScheduleCRecord, use it instead of recomputing
        if name == 'sched_c' and context.get('sched_c_list'):
            # take the first seeded ScheduleCRecord
            seeded = context['sched_c_list'][0]
            rec = seeded
        else:
            rec = compute_fn(2024, context)

        # inject the computed or seeded record back into context so dependent schedules can use it
        context[name] = rec
        # also set alternate keys used elsewhere
        if name == 'sched_c':
            # ensure sched_c_list contains the record
            if 'sched_c_list' not in context:
                context['sched_c_list'] = [rec]
            else:
                # ensure our seeded rec is in the list
                if rec not in context['sched_c_list']:
                    context['sched_c_list'].insert(0, rec)
            context['sched_c'] = rec
        if name == 'sched_se':
            context['sched_se'] = rec

        # store serialized output
        results[name] = serialize_fn(rec)
    except Exception as e:
        results[name] = {"error": str(e)}

print(json.dumps(results, indent=2))
