#!/usr/bin/env python
import sys, os, json, random
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from generators.w4 import generate_w4, serialize_w4, validate_w4
from generators.w4p import generate_w4p, serialize_w4p, validate_w4p
from generators.w7 import generate_w7, serialize_w7, validate_w7

def is_zero_like(v):
    if v is None:
        return True
    if isinstance(v, (int, float)):
        return float(v) == 0.0
    s = str(v).strip()
    if s in ('', '0', '0.00', '[]', '{}'):
        return True
    if s.startswith('[') or s.startswith('{'):
        try:
            obj = json.loads(s)
            if isinstance(obj, (list, dict)) and len(obj) == 0:
                return True
        except Exception:
            pass
    return False

def run_form_checks():
    forms = [
        ('W-4', generate_w4, serialize_w4, validate_w4),
        ('W-4P', generate_w4p, serialize_w4p, validate_w4p),
        ('W-7', lambda: generate_w7(2024), serialize_w7, validate_w7),
    ]

    summary = {}
    samples = 50
    for name, gen_fn, ser_fn, val_fn in forms:
        pass_count = 0
        errors_accum = []
        majority_zero_count = 0
        sample_serialized_examples = []
        for i in range(samples):
            try:
                rec = gen_fn()
                valid, issues = val_fn(rec) if callable(val_fn) else (True, [])
                if valid:
                    pass_count += 1
                else:
                    errors_accum.append(issues)

                serialized = ser_fn(rec)
                # if serialized is string try parse
                if isinstance(serialized, str):
                    try:
                        serialized = json.loads(serialized)
                    except Exception:
                        serialized = { 'value': serialized }

                # sparsity check
                keys = [k for k in serialized.keys() if k not in ('id','tax_year','year')]
                if keys:
                    zero_count = sum(1 for k in keys if is_zero_like(serialized.get(k)))
                    if zero_count > (len(keys) / 2.0):
                        majority_zero_count += 1

                if len(sample_serialized_examples) < 3:
                    sample_serialized_examples.append(serialized)
            except Exception as e:
                errors_accum.append([f"exception during generation: {e}"])

        summary[name] = {
            'samples': samples,
            'valid_passed': pass_count,
            'valid_failed': samples - pass_count,
            'example_errors': errors_accum[:5],
            'majority_zero_runs': majority_zero_count,
            'examples': sample_serialized_examples
        }

    print(json.dumps(summary, indent=2, default=str))

if __name__ == '__main__':
    run_form_checks()
