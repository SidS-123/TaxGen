import sys, os, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from generators.sched_c import compute_schedule_c, serialize_schedule_c
from generators.sched_se import compute_schedule_se, serialize_schedule_se

# Create a Schedule C record (synthetic) and feed it to Schedule SE
c = compute_schedule_c(2024, {})
ctx = {'sched_c_list': [c]}
se = compute_schedule_se(2024, ctx)

print(json.dumps({'sched_c': serialize_schedule_c(c), 'sched_se': serialize_schedule_se(se)}, indent=2))
