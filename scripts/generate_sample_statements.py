"""
Small CLI for generating sample statements for manual testing.

Usage: python scripts/generate_sample_statements.py

This script is intentionally minimal: it creates one profile, generates transactions
and writes CSV and (optionally) PDF/W-2 using the Store and formatters.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

# ensure project scripts are importable when running from repo root
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from sfg.generators.profile_generator import ProfileGenerator
from sfg.generators.transaction_generator import TransactionGenerator
from sfg.formatters.csv_formatter import CSVFormatter
from sfg.persistence.store import Store

try:
    from sfg.formatters.pdf_formatter import PDFFormatter
except Exception:
    PDFFormatter = None

try:
    from sfg.generators.w2_generator import W2Generator
except Exception:
    W2Generator = None


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=42, help="RNG seed")
    parser.add_argument("--count", type=int, default=1, help="Number of profiles to generate")
    parser.add_argument("--outdir", type=str, default="data", help="Output directory")
    args = parser.parse_args(argv)

    outdir = Path(args.outdir)
    outdir.mkdir(parents=True, exist_ok=True)
    store = Store(base_dir=str(outdir))

    for i in range(args.count):
        seed = args.seed + i
        pg = ProfileGenerator(seed=seed)
        profile = pg.generate()

        tg = TransactionGenerator(profile=profile, rng_seed=seed)
        tx_df = tg.generate_transactions()

        cf = CSVFormatter(output_dir=str(outdir))
        # write a canonical bank CSV with profile/account identifiers
        account_id = profile.accounts[0].account_id if getattr(profile, "accounts", None) else f"ACCT-{seed}"
        csv_path = cf.to_canonical_bank_csv(tx_df, profile_id=f"P-{seed}", account_id=account_id)
        # Copy canonical CSV into store base dir (metadata registration)
        store.save_dataframe(tx_df, os.path.basename(csv_path))

        # optional PDF export
        if PDFFormatter is not None:
            try:
                pf = PDFFormatter(out_dir=str(outdir))
                pdf_path = pf.export_statement(tx_df, profile, kind="bank")
                store.register_pdf(str(pdf_path))
            except Exception as e:
                print("PDF export failed:", e)

        # optional W-2
        if W2Generator is not None:
            try:
                wg = W2Generator()
                w2 = wg.generate(profile)
                w2_name = f"w2_{seed}.json"
                store.save_profile(w2, w2_name)
                # export W-2 PDF if PDF formatter is available
                if PDFFormatter is not None:
                    try:
                        w2_pdf = pf.export_w2(w2, profile)
                        store.register_pdf(str(w2_pdf))
                    except Exception:
                        pass
            except Exception as e:
                print("W2 generation failed:", e)

        print(f"Generated profile {i+1}/{args.count}: seed={seed}")

    print("Done. Files written to:", outdir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
