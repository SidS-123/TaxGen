#!/usr/bin/env python
# Quick validator to exercise new business/rental generators
import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))
import json
from generators.form_8829 import compute_8829, serialize_8829
from generators.form_4562 import compute_4562, serialize_4562
from generators.form_3800 import compute_3800, serialize_3800
from generators.form_3468 import compute_3468, serialize_3468
from generators.form_8582 import compute_8582, serialize_8582
from generators.form_4835 import compute_4835, serialize_4835
from generators.form_4797 import compute_4797, serialize_4797
from generators.form_4684 import compute_4684, serialize_4684
from generators.form_6252 import compute_6252, serialize_6252

ctx = {}
# Schedule C trigger
ctx['sched_c'] = [{'gross_income': 60000.0, 'assets': [{'basis':10000,'class_life':7}]}]
ctx['business'] = {'sqft_total':1800,'sqft_office':150,'mortgage_interest':8000,'utilities':2400,'repairs':500,'insurance':1200,'home_value':300000,'startup_expenses':3000,'energy_investments':15000,'research_expenses':2000,'assets_sold':[{'selling_price':50000,'basis':20000,'accum_depr':5000}],'solar_investment':12000}
ctx['property'] = {'improvements':[{'basis':20000}], 'basis':20000, 'accum_depr':5000, 'selling_price':50000}
ctx['person_meta'] = {'agi':70000,'dependents':[]} 
ctx['sched_e'] = {'rental_income':0.0,'rental_losses':0.0}
ctx['farm'] = {'acreage':10,'rent_per_acre':150,'expenses':2000,'crop_share_income':500}
ctx['installment_sale'] = {'selling_price':100000,'basis':60000,'payments_received':[10000,5000],'remaining_balance':85000}
ctx['property']['casualty_events'] = [{'fmv_before':200000,'fmv_after':150000,'disaster':True}]
ctx['business']['vehicle'] = {'type':'truck'}

print('Running generators on synthetic context...')
import traceback

gens = [
    ('8829', compute_8829, serialize_8829),
    ('4562', compute_4562, serialize_4562),
    ('3800', compute_3800, serialize_3800),
    ('3468', compute_3468, serialize_3468),
    ('8582', compute_8582, serialize_8582),
    ('4835', compute_4835, serialize_4835),
    ('4797', compute_4797, serialize_4797),
    ('4684', compute_4684, serialize_4684),
    ('6252', compute_6252, serialize_6252),
]

for name, comp_fn, ser_fn in gens:
    try:
        rec = comp_fn(2024, ctx)
        out = ser_fn(rec)
        print(f"{name}:", out)
    except Exception as e:
        print(f"{name}: ERROR - {e}")
        print(traceback.format_exc())

print('\nContext keys written back:')
for k in ['adjustments','carryovers','depreciation','credits','sched_e','capital_gains','itemized','sched_d','sched_b']:
    print(k, ctx.get(k))
