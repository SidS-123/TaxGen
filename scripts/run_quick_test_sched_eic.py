#!/usr/bin/env python
import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from generators.sched_eic import compute_schedule_eic, serialize_schedule_eic

results = []
for _ in range(3):
    rec = compute_schedule_eic(2024, {})
    serialized = serialize_schedule_eic(rec)
    results.append(serialized)

print(json.dumps(results, indent=2, default=str))
