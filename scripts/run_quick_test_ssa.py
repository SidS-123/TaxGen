#!/usr/bin/env python3
import sys
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from generators.ssa import compute_ssa, serialize_ssa
from generators.common import fake_name, fake_ssn
import random

def main(count=3):
    random.seed(19)
    out = []
    for _ in range(count):
        rec = compute_ssa(2024, "Social Security Admin", "", fake_name(), fake_ssn(), allow_state=True)
        out.append(serialize_ssa(rec))
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main(3)
