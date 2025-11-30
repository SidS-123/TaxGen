import json
import os
import sys
from json.decoder import JSONDecodeError

fp = os.path.join(os.path.dirname(__file__), 'check_1040_scarcity_out.json')

def load_json_with_encodings(path):
    if not os.path.exists(path):
        raise FileNotFoundError(path)
    # Try a variety of likely encodings and surface helpful diagnostics if parsing fails
    encodings = ('utf-8', 'utf-8-sig', 'utf-16', 'utf-16-le', 'latin-1')
    last_exc = None
    for enc in encodings:
        try:
            with open(path, 'r', encoding=enc) as f:
                txt = f.read()
            if not txt:
                raise RuntimeError(f"File {path} is empty (encoding tried: {enc})")
            try:
                return json.loads(txt)
            except JSONDecodeError as jde:
                # include a preview to help debugging
                preview = txt[:400].replace('\n', '\\n')
                raise JSONDecodeError(f"JSON decode failed using encoding {enc}. Preview: {preview}", jde.doc, jde.pos)
        except Exception as e:
            last_exc = e
    # If we get here, none of the encodings worked
    raise RuntimeError(f"Failed to load JSON from {path}; last error: {last_exc}")

try:
    data = load_json_with_encodings(fp)
except Exception as e:
    print(f"ERROR reading JSON: {e}", file=sys.stderr)
    sys.exit(1)

reports = data.get('reports') if isinstance(data, dict) else None
if not reports:
    print(f"No 'reports' key found in JSON or it's empty. Data top-level type: {type(data)}", file=sys.stderr)
    sys.exit(1)

for rep in reports:
    form = rep.get('form', '<unknown>')
    runs = rep.get('runs', 0)
    maj = rep.get('majority_zero_runs', 0)
    pct = (maj / runs) if runs else 0
    print(f"{form}: {maj}/{runs} runs had majority-zero fields ({pct:.1%})")
    fs = rep.get('field_stats') or {}
    items = sorted(fs.items(), key=lambda kv: (-(kv[1].get('zero_pct') or 0), kv[0]))
    print("  Top fields by zero %:")
    for k, v in items[:8]:
        zcount = v.get('zero_count', 0)
        total = v.get('total', 0)
        zpct = (v.get('zero_pct') or 0) * 100
        print(f"    - {k}: {zcount}/{total} zero ({zpct:.1f}%)")
    print()
