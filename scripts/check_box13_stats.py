"""
Check frequencies for box13 flags by generating N W-2s and counting occurrences.
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
APP_PY = ROOT / "app.py"

text = APP_PY.read_text(encoding="utf-8")
parts = text.split("# ------------------------------\n# STREAMLIT UI")
if not parts:
    print("Couldn't locate STREAMLIT UI marker in app.py", file=sys.stderr)
    sys.exit(2)
pre_ui = parts[0]
ns = {}
exec(pre_ui, ns)
if 'generate_records' not in ns:
    print("generate_records not found", file=sys.stderr); sys.exit(3)

generate_records = ns['generate_records']

N = 100
recs = generate_records(2025, N, strict_mode=False)

count_stat = 0
count_third = 0
for r in recs:
    if getattr(r, 'box13_statutory_employee', False):
        count_stat += 1
    if getattr(r, 'box13_third_party_sick_pay', False):
        count_third += 1

print(f"Generated {N} W-2s")
print(f"statutory_employee present: {count_stat} ({count_stat/N*100:.2f}%)")
print(f"third_party_sick_pay present: {count_third} ({count_third/N*100:.2f}%)")
