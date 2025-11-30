#!/usr/bin/env python
import sys, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from generators.sched_d import compute_schedule_d, serialize_schedule_d

results = []
for _ in range(3):
    rec = compute_schedule_d(2024, {})
    serialized = serialize_schedule_d(rec)
    results.append(serialized)

print(json.dumps(results, indent=2, default=str))
