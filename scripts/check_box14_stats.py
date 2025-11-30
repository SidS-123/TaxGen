"""
Generate many W-2s using the pre-UI portion of app.py and report statistics
about `box14_other` presence and common values (CA SDI, NY SDI, Local tax, etc.).
"""
import sys, json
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

N = 1000
recs = generate_records(2025, N, strict_mode=False)

count_box14 = 0
count_ca_sdi = 0
count_ny_sdi = 0
count_local_tax = 0
samples = []
for r in recs:
    val = getattr(r, 'box14_other', None)
    if val:
        count_box14 += 1
        s = val.lower()
        if 'ca sdi' in s:
            count_ca_sdi += 1
        if 'ny sdi' in s:
            count_ny_sdi += 1
        if 'local tax' in s:
            count_local_tax += 1
        if len(samples) < 10:
            samples.append(val)

print(f"Generated {N} W-2s")
print(f"box14 present: {count_box14} ({count_box14/N*100:.2f}%)")
print(f"CA SDI present: {count_ca_sdi} ({count_ca_sdi/N*100:.2f}%)")
print(f"NY SDI present: {count_ny_sdi} ({count_ny_sdi/N*100:.2f}%)")
print(f"Local tax present (PA/OH/KY): {count_local_tax} ({count_local_tax/N*100:.2f}%)")
print('\nSample box14 values:')
for s in samples:
    print('-', s)
