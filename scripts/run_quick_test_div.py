#!/usr/bin/env python3
import sys
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from generators.div import compute_1099_div, serialize_div
from generators.common import generate_random_payer, fake_name, fake_ssn
import random

def main(count=3):
    random.seed(11)
    out = []
    for _ in range(count):
        payer_name, payer_tin = generate_random_payer()
        rec = compute_1099_div(2024, payer_name, payer_tin, fake_name(), fake_ssn(), allow_state=True)
        out.append(serialize_div(rec))
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main(3)
