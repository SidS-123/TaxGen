#!/usr/bin/env python
"""
Run scarcity (majority-zero) checks for business, rental, and passive activity forms.
Generates a JSON report in the `scripts/` folder and prints a short summary to stdout.
"""
import sys, os, json, random
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from generators.form_8829 import compute_8829, serialize_8829
from generators.form_4562 import compute_4562, serialize_4562
from generators.form_3800 import compute_3800, serialize_3800
from generators.form_3468 import compute_3468, serialize_3468
from generators.form_8582 import compute_8582, serialize_8582
from generators.form_4835 import compute_4835, serialize_4835
from generators.form_4797 import compute_4797, serialize_4797
from generators.form_4684 import compute_4684, serialize_4684
from generators.form_6252 import compute_6252, serialize_6252


def is_zero_like(v):
    if v is None:
        return True
    if isinstance(v, (int, float)):
        try:
            return float(v) == 0.0
        except Exception:
            return False
    s = str(v).strip()
    if s in ('', '0', '0.00', '[]', '{}'):
        return True
    if (s.startswith('[') or s.startswith('{')):
        try:
            obj = json.loads(s)
            if isinstance(obj, (list, dict)) and len(obj) == 0:
                return True
        except Exception:
            pass
    return False


def normalize_serialized(ser):
    if ser is None:
        return {}
    if isinstance(ser, dict):
        return ser
    if isinstance(ser, str):
        try:
            return json.loads(ser)
        except Exception:
            return {'value': ser}
    # try dataclass/namespace
    try:
        return dict(ser.__dict__)
    except Exception:
        return {'value': str(ser)}


def analyze_form(compute_fn, serialize_fn, name, runs=200):
    field_zero_counts = defaultdict(int)
    field_total_counts = defaultdict(int)
    majority_zero_runs = 0
    per_run = []

    # probabilities for triggers (increased to exercise forms)
    PROB_SCHED_C = 0.85
    PROB_ASSETS = 0.75
    PROB_ENERGY_INV = 0.65
    PROB_CASUALTY = 0.45
    PROB_INSTALLMENT = 0.55
    PROB_RENTAL = 0.75
    PROB_FARM = 0.45
    # additional knobs to force home-office/direct expense triggers
    PROB_DIRECT_EXPENSES = 0.60  # chance to include direct_expenses on business
    PROB_FORCE_HOME_OFFICE = 0.25  # subset of runs to force home-office flags

    for r in range(runs):
        # create a small but varied context tailored to business/rental
        # sched_c (Schedule C activity)
        if random.random() < PROB_SCHED_C:
            gross_income = random.uniform(1000, 200000)
        else:
            gross_income = 0.0

        assets = []
        if random.random() < PROB_ASSETS:
            # maybe multiple assets
            for _ in range(random.randint(1,3)):
                assets.append({'basis': random.uniform(1000,80000), 'class_life': random.choice([3,5,7,15]), 'prior_depreciation': random.uniform(0,20000)})

        # business-level fields
        sqft_total = random.choice([0, 1200, 1800, 2400])
        # increase chance of a non-zero office sqft when home-owned / small business
        if random.random() < 0.75:
            sqft_office = random.choice([100, 150, 200])
        else:
            sqft_office = 0
        mortgage_interest = random.uniform(0,15000) if random.random() < 0.6 else 0.0
        startup_expenses = random.uniform(0,30000) if random.random() < 0.4 else 0.0

        # split energy investments into concrete keys the generator expects
        solar = random.uniform(0,50000) if random.random() < PROB_ENERGY_INV else 0.0
        fuel_cells = random.uniform(0,30000) if random.random() < (PROB_ENERGY_INV * 0.4) else 0.0
        renewable_energy = random.uniform(0,40000) if random.random() < (PROB_ENERGY_INV * 0.4) else 0.0
        ev_charging = random.uniform(0,20000) if random.random() < (PROB_ENERGY_INV * 0.3) else 0.0

        # property and casualty
        basis = random.uniform(5000,300000) if random.random() < 0.6 else 0.0
        accum_depr = random.uniform(0, basis*0.5) if basis else 0.0

        # rental / farm
        rental_income = random.uniform(0,80000) if random.random() < PROB_RENTAL else 0.0
        farming_flag = random.random() < PROB_FARM

        # farm context
        farm = {}
        if farming_flag:
            farm = {
                'acreage': random.randint(1,500),
                'rent_per_acre': random.uniform(50,500),
                'expenses': random.uniform(1000,30000),
                'crop_share_income': random.choice([0.0, random.uniform(100,5000)])
            }

        # installment sale
        if random.random() < PROB_INSTALLMENT:
            selling_price = random.uniform(5000,250000)
            basis_inst = random.uniform(1000, selling_price*0.8)
            payments = [round(random.uniform(1000, min(20000, selling_price)),2) for _ in range(random.randint(1,4))]
            remaining = max(0.0, selling_price - sum(payments))
            installment_sale = {'selling_price': selling_price, 'basis': basis_inst, 'payments_received': payments, 'remaining_balance': remaining}
        else:
            installment_sale = {'selling_price': 0.0, 'basis': 0.0, 'payments_received': [], 'remaining_balance': 0.0}

        # casualty events
        casualty_events = []
        if random.random() < PROB_CASUALTY:
            pre = random.uniform(80000, 600000)
            post = pre * random.uniform(0.2, 0.85)
            casualty_events.append({'fmv_before': pre, 'fmv_after': post, 'disaster': random.random() < 0.85})

        # assets sold
        assets_sold = []
        if random.random() < 0.35 and assets:
            # sell one of the assets or make up a sale
            s = random.choice(assets)
            assets_sold.append({'selling_price': round(random.uniform(s['basis']*0.8, s['basis']*2.0),2), 'basis': round(s['basis'],2), 'accum_depr': round(s.get('prior_depreciation',0.0),2)})
        elif random.random() < 0.15:
            assets_sold.append({'selling_price': random.uniform(5000,100000), 'basis': random.uniform(1000,80000), 'accum_depr': random.uniform(0,30000)})

        # ensure some home ownership data to trigger Form 8829
        owns_home = random.random() < 0.75
        home_value = random.uniform(120000, 900000) if owns_home else 0.0
        utilities = random.uniform(500,12000) if owns_home else 0.0
        repairs_home = random.uniform(100,10000) if owns_home else 0.0

        ctx = {
            # For 8829 and 4562: make sched_c a list starting with a gross_income dict followed by asset dicts
            'sched_c': ([{'gross_income': gross_income}] + assets) if isinstance(assets, list) else [{'gross_income': gross_income}],
            # also keep a schedule_c-like entry for other consumers (legacy key used elsewhere)
            'sched_c_list': [{'gross_income': gross_income, 'assets': assets}],
            'business': {
                'sqft_total': sqft_total,
                'sqft_office': sqft_office,
                'mortgage_interest': mortgage_interest,
                'startup_expenses': startup_expenses,
                'solar_investment': solar,
                'fuel_cells': fuel_cells,
                'renewable_energy': renewable_energy,
                'ev_charging': ev_charging,
                'assets_sold': assets_sold
            },
            'property': {'basis': basis, 'accum_depr': accum_depr, 'casualty_events': casualty_events},
            'person_meta': {'agi': random.uniform(10000,300000)},
            # Provide rental losses (negative values) sometimes to exercise Form 8582
            'sched_e': {'rental_income': rental_income, 'rental_losses': ( -1.0 * random.uniform(100.0, min(20000.0, rental_income or 20000.0)) ) if (random.random() < 0.45) else 0.0},
            'farm': farm,
            'farming': farming_flag,
            'installment_sale': installment_sale
        }

        # Add direct_expenses more often (even if sqft_office absent) to exercise Form 8829
        if (owns_home and sqft_office) or (random.random() < PROB_DIRECT_EXPENSES) or (random.random() < PROB_FORCE_HOME_OFFICE):
            ctx['business'].setdefault('direct_expenses', round(random.uniform(200.0, 8000.0),2))
            ctx['business']['home_value'] = home_value
            ctx['business']['utilities'] = utilities
            ctx['business']['repairs'] = repairs_home
            ctx['business']['mortgage_interest'] = ctx['business'].get('mortgage_interest', round(random.uniform(500.0, 15000.0),2))
            # explicit flags the 8829 generator checks
            ctx['business']['use_home_office'] = True
            ctx['business']['owns_home'] = owns_home

        # Occasionally mark taxpayer as real estate professional to allow full passive loss utilization
        if random.random() < 0.25:
            ctx.setdefault('sched_e', {})
            ctx['sched_e']['real_estate_professional'] = True
        # Ensure flags present even when not real estate professional for testing
        if 'sched_e' not in ctx:
            ctx.setdefault('sched_e', {})
        if 'real_estate_professional' not in ctx['sched_e'] and random.random() < 0.05:
            ctx['sched_e']['real_estate_professional'] = False

        try:
            rec = compute_fn(2024, ctx)
            ser = serialize_fn(rec)
            serd = normalize_serialized(ser)

            keys = [k for k in serd.keys() if k not in ('id', 'year')]
            zero_count = 0
            for k in keys:
                val = serd.get(k)
                if is_zero_like(val):
                    field_zero_counts[k] += 1
                    zero_count += 1
                field_total_counts[k] += 1
            majority = (zero_count > (len(keys)/2.0)) if keys else True
            if majority:
                majority_zero_runs += 1
            per_run.append({'run': r, 'majority_zero': majority, 'zero_count': zero_count, 'total_fields': len(keys)})
        except Exception as e:
            import traceback
            per_run.append({'run': r, 'error': str(e), 'traceback': traceback.format_exc()})

    field_stats = {}
    for k, tot in field_total_counts.items():
        zeros = field_zero_counts[k]
        field_stats[k] = {'zero_count': zeros, 'total': tot, 'zero_pct': zeros / tot if tot else None}

    return {
        'form': name,
        'runs': runs,
        'majority_zero_runs': majority_zero_runs,
        'per_run': per_run,
        'field_stats': field_stats,
    }


def main():
    random.seed(42)
    runs = 200
    reports = []
    forms = [
        (compute_8829, serialize_8829, 'Form 8829'),
        (compute_4562, serialize_4562, 'Form 4562'),
        (compute_3800, serialize_3800, 'Form 3800'),
        (compute_3468, serialize_3468, 'Form 3468'),
        (compute_8582, serialize_8582, 'Form 8582'),
        (compute_4835, serialize_4835, 'Form 4835'),
        (compute_4797, serialize_4797, 'Form 4797'),
        (compute_4684, serialize_4684, 'Form 4684'),
        (compute_6252, serialize_6252, 'Form 6252'),
    ]

    for comp, ser, name in forms:
        print(f"Analyzing {name}...")
        reports.append(analyze_form(comp, ser, name, runs=runs))

    out = {'timestamp': int(__import__('time').time()), 'reports': reports}
    out_fp = os.path.join(os.path.dirname(__file__), 'check_business_scarcity_out.json')
    with open(out_fp, 'w', encoding='utf-8') as f:
        json.dump(out, f, indent=2)

    # Print a short summary
    for rep in reports:
        form = rep['form']
        runs = rep['runs']
        maj = rep['majority_zero_runs']
        print(f"{form}: {maj}/{runs} runs had majority-zero fields ({maj/runs:.1%})")


if __name__ == '__main__':
    main()
