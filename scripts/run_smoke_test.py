"""
Smoke test: load the pre-UI sections of app.py (functions/classes only),
then generate a few W-2s and serialize them to CSV and ZIP for inspection.

This avoids importing the Streamlit UI code at the bottom of `app.py`.
"""
import json, csv, io, zipfile, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
APP_PY = ROOT / "app.py"

text = APP_PY.read_text(encoding="utf-8")
# Split at the STREAMLIT UI marker used in app.py
parts = text.split("# ------------------------------\n# STREAMLIT UI")
if not parts:
    print("Couldn't locate STREAMLIT UI marker in app.py", file=sys.stderr)
    sys.exit(2)
pre_ui = parts[0]

# Execute pre-UI code in a clean namespace
ns = {}
try:
    exec(pre_ui, ns)
except Exception as e:
    print("Error executing pre-UI portion of app.py:", e, file=sys.stderr)
    raise

# Grab the generator function(s)
if 'generate_records' not in ns:
    print("Required function 'generate_records' not found in app.py pre-UI section", file=sys.stderr)
    sys.exit(3)

generate_records = ns['generate_records']

# Generate 3 W-2s for inspection
recs = generate_records(2025, 3, strict_mode=False)

# If app.py provides a serialize helper, use it; otherwise fallback to asdict formatting
if 'serialize_w2_for_csv' in ns:
    serialize_w2_for_csv = ns['serialize_w2_for_csv']
    rows = [serialize_w2_for_csv(r) for r in recs]
else:
    # Fallback: try to use dataclasses.asdict if available in the executed namespace
    if 'asdict' in ns:
        rows = [ns['asdict'](r) for r in recs]
    else:
        # naive fallback: convert object __dict__
        rows = [r.__dict__.copy() for r in recs]

    # Normalize numeric fields to two-decimal strings for CSV readability
    for row in rows:
        for k,v in list(row.items()):
            if isinstance(v, float):
                row[k] = f"{v:.2f}"

# Print preview JSON of first record
print("--- Preview (first record) ---")
print(json.dumps(rows[0], indent=2))

# Write a CSV for each record and a ZIP archive
out_dir = ROOT / 'out_smoke'
out_dir.mkdir(exist_ok=True)

zip_path = out_dir / 'w2_smoke_3.zip'
with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
    for i,r in enumerate(rows, start=1):
        csv_buf = io.StringIO()
        writer = csv.DictWriter(csv_buf, fieldnames=list(r.keys()))
        writer.writeheader()
        writer.writerow(r)
        filename = f"w2_record_{i}.csv"
        zf.writestr(filename, csv_buf.getvalue())

print(f"W-2 CSVs and ZIP written to: {out_dir}\nZIP: {zip_path}")
print("Done.")
