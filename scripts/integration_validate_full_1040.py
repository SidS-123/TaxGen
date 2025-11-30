"""Integration test: generate multiple W-2/W-4/W-4P/W-7 and schedules, then compute Form 1040 and validate consistency."""
import sys, os, random, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from generators.w2 import compute_w2, enforce_strict_limits
from generators.w4 import generate_w4, serialize_w4
from generators.w4p import generate_w4p, serialize_w4p
from generators.w7 import generate_w7, serialize_w7
from generators.common import generate_random_payer, ALL_STATES

from generators.sched_1 import compute_schedule_1
from generators.sched_2 import compute_schedule_2
from generators.sched_3 import compute_schedule_3
from generators.sched_c import compute_schedule_c
from generators.sched_se import compute_schedule_se

from generators.form_1040 import compute_1040, serialize_1040, validate_1040


def sum_attr_list(items, attr):
    s = 0.0
    for it in items:
        if isinstance(it, dict):
            s += float(it.get(attr, 0.0) or 0.0)
        else:
            s += float(getattr(it, attr, 0.0) or 0.0)
    return s


def main():
    random.seed(123)
    year = 2024
    N = 20

    w2s = []
    w4s = []
    w4ps = []
    w7s = []
    sched_1 = []
    sched_2 = []
    sched_3 = []
    sched_c = []
    sched_se = []

    for i in range(N):
        payer_name, payer_tin = generate_random_payer()
        gross = random.randint(20000, 180000)
        elected = min(20000, gross * random.uniform(0.0, 0.12))
        dep = random.uniform(0, 3000) if random.random() < 0.15 else 0
        hsa = random.uniform(0, 1500) if random.random() < 0.1 else 0
        health = random.uniform(0, 8000) if random.random() < 0.5 else 0
        tips = random.uniform(0, 5000) if random.random() < 0.05 else 0
        allocated = random.uniform(0, tips * 0.3) if tips > 0 else 0
        nonq = random.uniform(0, 5000) if random.random() < 0.02 else 0
        state = random.choice(ALL_STATES)

        elected, dep, hsa, health, nonq = enforce_strict_limits(year, gross, elected, dep, hsa, health, nonq)
        w2 = compute_w2(year, gross, elected, dep, hsa, health, tips, allocated, nonq, state, payer_name, payer_tin)
        w2s.append(w2)

        # tie W-4 to employee
        w4 = generate_w4()
        w4.ssn = getattr(w2, 'ssn', '')
        w4s.append(w4)

        # some W-4P and W-7
        if random.random() < 0.3:
            w4p = generate_w4p()
            w4p.ssn = getattr(w2, 'ssn', '')
            w4ps.append(w4p)
        if random.random() < 0.05:
            w7 = generate_w7(year)
            w7s.append(w7)

        # Build a context per-iteration like app.generate_batch
        context = {
            'w2s': w2s,
            '1099_nec': [],
            '1099_b': [],
            'sched_c_list': sched_c,
            'sched_se': sched_se[-1] if sched_se else None,
            '1099_divs': [],
            'w4s': w4s,
            'w4p_list': w4ps,
            'w7_list': w7s,
        }

        # compute a few schedules for the growing context
        s1 = compute_schedule_1(year, context)
        sched_1.append(s1)
        s2 = compute_schedule_2(year, context)
        sched_2.append(s2)
        s3 = compute_schedule_3(year, context)
        sched_3.append(s3)
        sc = compute_schedule_c(year, context)
        sched_c.append(sc)
        sse = compute_schedule_se(year, context)
        sched_se.append(sse)

    # final aggregated context
    agg_ctx = {
        'w2s': w2s,
        '1099_int': [],
        '1099_divs': [],
        '1099_b': [],
        'schedule_1': sched_1,
        'schedule2_tax': sum(getattr(s,'schedule2_amount',0.0) for s in sched_2) if sched_2 else 0.0,
        'sched_c_list': sched_c,
        'withholdings': [getattr(w,'box2_federal_income_tax_withheld',0.0) for w in w2s],
        'federal_withholding': sum(getattr(w,'box2_federal_income_tax_withheld',0.0) for w in w2s),
        'standard_deduction_claimed': True,
        'person_meta': {'dependents': []},
    }

    rec1040 = compute_1040(year, agg_ctx)
    ok, issues = validate_1040(rec1040)

    print('Integration test: computed aggregated Form 1040')
    print('Valid:', ok, 'Issues:', issues)
    ser = serialize_1040(rec1040)
    print(json.dumps(ser, indent=2))

    # Basic consistency checks
    wage_sum = sum_attr_list(w2s, 'box1_wages')
    if abs(float(ser.get('wages',0)) - wage_sum) > 1.0:
        print('WARNING: wage total mismatch:', ser.get('wages'), 'vs', wage_sum)
    if rec1040.total_tax < 0:
        print('ERROR: negative total tax')


if __name__ == '__main__':
    main()
