#!/usr/bin/env python3
"""Quick test for 1099-INT generator.
"""
import sys
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.int import compute_1099_int, serialize_int
from generators.common import generate_random_payer, fake_name, fake_ssn
import random


def main(count=4):
    random.seed(7)
    out = []
    for i in range(count):
        payer_name, payer_tin = generate_random_payer()
        recipient = fake_name()
        recipient_tin = fake_ssn()
        rec = compute_1099_int(2024, payer_name, payer_tin, recipient, recipient_tin,
                               interest_profile=random.choice(["bank","broker","treasury"]),
                               treasury_prob=0.08, backup_wh_prob=0.01, foreign_tax_prob=0.02, tax_exempt_prob=0.12,
                               investor_mode=False, allow_state=True)
        out.append(serialize_int(rec))
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main(4)
