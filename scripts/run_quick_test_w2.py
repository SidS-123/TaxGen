#!/usr/bin/env python3
"""Quick test for W-2 generator.
"""
import sys
from pathlib import Path
import json
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from generators.w2 import compute_w2, serialize_w2, enforce_strict_limits
from generators.common import generate_random_payer
import random


def main(count=3):
    random.seed(42)
    out = []
    for _ in range(count):
        payer_name, payer_tin = generate_random_payer()
        gross = random.randint(30000, 150000)
        elected = min(23000, gross * 0.05)
        rec = compute_w2(2024, gross, elected, 0, 500, 8000, 0, 0, 0, random.choice(["CA","TX","NY"]), payer_name, payer_tin)
        out.append(serialize_w2(rec))
    print(json.dumps(out, indent=2))

if __name__ == '__main__':
    main(3)
