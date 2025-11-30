#!/usr/bin/env python
import sys, os, json, random
from collections import defaultdict
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from generators.form_1040 import compute_1040, serialize_1040
from generators.form_1040_nr import compute_1040_nr, serialize_1040_nr
from generators.form_1040_x import compute_1040_x, serialize_1040_x
from generators.form_1040_es import compute_1040_es, serialize_1040_es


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


def make_random_context():
    # create a varied context to exercise different 1040 fields
    ctx = {}
    # random number of W-2s and amounts
    num_w2 = random.choices([0,1,2,3], weights=[0.05,0.6,0.25,0.1])[0]
    w2s = []
    for _ in range(num_w2):
        w2s.append({'box1_wages': random.choice([0.0, random.uniform(10000,150000)])})
    ctx['w2s'] = w2s

    # 1099-NEC/INT/DIV/B probabilistic
    ctx['1099_nec'] = []
    if random.random() < 0.2:
        ctx['1099_nec'] = [{'box1_nonemployee_comp': random.uniform(200.0,50000.0)}]
    ctx['1099_int'] = []
    if random.random() < 0.4:
        ctx['1099_int'] = [{'box1_interest': random.choice([0.0, random.uniform(50,2000)])}]
    ctx['1099_divs'] = []
    if random.random() < 0.3:
        ctx['1099_divs'] = [{'box1_dividends': random.choice([0.0, random.uniform(20,2000)])}]
    ctx['1099_b'] = []
    if random.random() < 0.25:
        ctx['1099_b'] = [{'box1d_proceeds': random.uniform(100.0,50000.0)}]

    # withholdings and federal_withholding
    if random.random() < 0.6:
        ctx['withholdings'] = [random.uniform(0,10000) for _ in range(random.randint(1,3))]
        ctx['federal_withholding'] = sum(ctx['withholdings'])
    else:
        ctx['withholdings'] = []
        ctx['federal_withholding'] = 0.0

    # dependents
    if random.random() < 0.35:
        ctx['person_meta'] = {'dependents': [{'name':'Child','age':random.randint(0,17)} for _ in range(random.randint(1,3))]}
    else:
        ctx['person_meta'] = {'dependents': []}

    # filing status and other flags
    ctx['filing_status'] = random.choice(['single','married_filing_jointly'])
    ctx['standard_deduction_claimed'] = random.random() < 0.9
    ctx['other_income'] = random.choice([0.0, random.uniform(100.0,10000.0)])
    ctx['agi'] = None
    ctx['ctc'] = 0.0
    ctx['eic'] = 0.0
    ctx['actc'] = 0.0

    return ctx


def analyze_form(compute_fn, serialize_fn, name, runs=200):
    field_zero_counts = defaultdict(int)
    field_total_counts = defaultdict(int)
    majority_zero_runs = 0
    per_run = []

    for r in range(runs):
        ctx = make_random_context()
        try:
            rec = compute_fn(2024, ctx)
            ser = serialize_fn(rec)
            # normalize serialized output into a dict
            serd = None
            if ser is None:
                serd = {}
            elif isinstance(ser, str):
                try:
                    serd = json.loads(ser)
                except Exception:
                    serd = {'value': ser}
            elif isinstance(ser, dict):
                serd = ser
            else:
                # Try to coerce dataclass/namespace to dict
                try:
                    serd = dict(ser.__dict__)
                except Exception:
                    serd = {'value': str(ser)}
            # exclude id/year
            keys = [k for k in serd.keys() if k not in ('id','year')]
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

    # compute percentages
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
    runs = 500
    reports = []
    reports.append(analyze_form(compute_1040, serialize_1040, 'Form 1040', runs=runs))
    reports.append(analyze_form(compute_1040_nr, serialize_1040_nr, 'Form 1040-NR', runs=runs))
    reports.append(analyze_form(compute_1040_x, serialize_1040_x, 'Form 1040-X', runs=runs))
    reports.append(analyze_form(compute_1040_es, serialize_1040_es, 'Form 1040-ES', runs=runs))

    print(json.dumps({'timestamp': int(__import__('time').time()), 'reports': reports}, indent=2))

if __name__ == '__main__':
    main()
