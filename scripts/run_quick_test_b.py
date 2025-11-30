#!/usr/bin/env python3
"""Quick test for 1099-B generator.
Generates a small set of records and prints serialized JSON to stdout.
"""
import sys
import json
from pathlib import Path

# Ensure project root is on sys.path
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.b import compute_1099_b, serialize_b
from generators.common import generate_random_payer, fake_name, fake_ssn
import random


def main(count: int = 5):
    random.seed(12345)
    out = []
    for _ in range(count):
        payer_name, payer_tin = generate_random_payer()
        recipient = fake_name()
        recipient_tin = fake_ssn()
        rec = compute_1099_b(2024, payer_name, payer_tin, recipient, recipient_tin, allow_state=True)
        out.append(serialize_b(rec))
    print(json.dumps(out, indent=2))


if __name__ == '__main__':
    main(5)
