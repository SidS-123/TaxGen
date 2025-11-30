#!/usr/bin/env python
import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from generators.sched_r import compute_schedule_r, serialize_schedule_r

results = []
for _ in range(3):
    rec = compute_schedule_r(2024, {})
    serialized = serialize_schedule_r(rec)
    results.append(serialized)

print(json.dumps(results, indent=2, default=str))
