import random

from generators.form_8938 import compute_8938
from generators.form_8621 import compute_8621
from generators.fbar_114 import compute_fbar_114
from generators.form_8891_8901 import compute_8891_8901
from generators.form_982 import compute_982
from generators.form_2106 import compute_2106
from generators.form_8885 import compute_8885
from generators.form_4852 import compute_4852
from generators.form_4868 import compute_4868
from generators.form_9465 import compute_9465
from generators.form_8379 import compute_8379
from generators.form_4506t import compute_4506t
from generators.form_843 import compute_843


def _run_many(fn, check_fn, iterations=100):
    random.seed(0)
    count = 0
    for i in range(iterations):
        ctx = {}
        rec = fn(2024, ctx)
        try:
            if check_fn(rec, ctx):
                count += 1
        except Exception:
            # treat exceptions as non-producing for the purposes of rate checks
            pass
    return count


def test_min_nonzero_rates():
    # Require at least a few occurrences across 100 trials to avoid flakiness
    MIN = 3

    checks = [
        (compute_8938, lambda r, c: getattr(r, 'asset_count', 0) > 0),
        (compute_8621, lambda r, c: getattr(r, 'pfic_found', False)),
        (compute_fbar_114, lambda r, c: getattr(r, 'account_count', 0) > 0 or getattr(r, 'report_required', False)),
        (compute_8891_8901, lambda r, c: getattr(r, 'trust_count', 0) > 0 or getattr(r, 'total_distributions', 0.0) > 0.0),
        (compute_982, lambda r, c: getattr(r, 'discharge_amount', 0.0) > 0.0),
        (compute_2106, lambda r, c: getattr(r, 'total_deduction', 0.0) > 0.0),
        (compute_8885, lambda r, c: getattr(r, 'eligible', False)),
        (compute_4852, lambda r, c: getattr(r, 'estimated_wages', 0.0) > 0.0),
        (compute_4868, lambda r, c: getattr(r, 'extension_requested', False)),
        (compute_9465, lambda r, c: getattr(r, 'balance_due', 0.0) > 0.0),
        (compute_8379, lambda r, c: getattr(r, 'joint_refund_amount', 0.0) > 0.0),
        (compute_4506t, lambda r, c: getattr(r, 'transcripts_requested', 0) > 0),
        (compute_843, lambda r, c: getattr(r, 'claim_amount', 0.0) > 0.0),
    ]

    failures = []
    for fn, checker in checks:
        produced = _run_many(fn, checker, iterations=100)
        if produced < MIN:
            failures.append((fn.__name__, produced))

    assert not failures, f"Generators produced too few non-zero outputs: {failures}"
