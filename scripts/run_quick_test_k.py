import sys, os, json
sys.path.insert(0, os.getcwd())
from generators.k import compute_1099_k, serialize_k

results = []
for i in range(5):
    payer = "SmokePayer Inc"
    payer_tin = "12-3456789"
    rec = compute_1099_k(2023, payer, payer_tin, f"Recipient {i}", f"000-00-000{i}", allow_state=True)
    results.append(serialize_k(rec))

print(json.dumps(results, indent=2))
