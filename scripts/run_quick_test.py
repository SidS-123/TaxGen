import sys, os, json
# ensure project root in path
sys.path.insert(0, os.getcwd())
from generators.misc import compute_1099_misc, serialize_misc

results = []
for i in range(3):
    payer = "SmokePayer Inc"
    payer_tin = "12-3456789"
    rec = compute_1099_misc(2023, payer, payer_tin, f"Recipient {i}", f"000-00-000{i}", allow_state=True)
    results.append(serialize_misc(rec))

print(json.dumps(results, indent=2))
