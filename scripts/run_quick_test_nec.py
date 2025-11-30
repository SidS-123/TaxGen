#!/usr/bin/env python3
"""Quick test for 1099-NEC generator.
"""
import sys
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.nec import compute_nec, serialize_nec
from generators.common import generate_random_payer, fake_name, fake_ssn
import random


def main(count=4):
    random.seed(2025)
    out = []
    for i in range(count):
        payer_name, payer_tin = generate_random_payer()
        recipient = fake_name()
        recipient_tin = fake_ssn()
        rec = compute_nec(2024, payer_name, payer_tin, recipient, recipient_tin, allow_state=True)
        out.append(serialize_nec(rec))
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main(4)
