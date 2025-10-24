# TaxAnalysisGen — Synthetic Financial File Generator (SFG)

This repository generates synthetic financial documents (bank statements, credit card statements, W-2s) for testing and demos.

This pass focuses on making the code importable and providing a minimal test harness. The Streamlit demo exists under `scripts/streamlit_app.py` but is intentionally left as a manual run.

Quickstart
----------

1. Create and activate a Python virtual environment (recommended):

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies (if not already installed):

```powershell
.\.venv\Scripts\python -m pip install -r requirements.txt
```

3. Run the tests:

```powershell
.\.venv\Scripts\python -m pytest -q
```

4. To run the Streamlit demo manually (optional):

```powershell
.\.venv\Scripts\python -m streamlit run scripts/streamlit_app.py --server.port 8501
```

Notes
-----
- The core implementation lives under `scripts/sfg/`.
- A top-level shim package `sfg/` is provided so `import sfg` resolves to `scripts/sfg` during development.
- This iteration includes minimal persistence (`sfg.persistence.Store`) and CSV formatting scaffolding. Next steps: implement full transaction generators, W-2 linking, PDF rendering, and additional tests.

If you'd like, I can continue implementing the generator algorithms and PDF formatter next — tell me to proceed.
TaxAnalysisGen — Tax data generator (prototype)
===============================================

This repository contains a small, canonical-first synthetic tax data generator used for testing tax tools and parsers. The goal is not to be tax-law accurate — it's a realistic, testable approximation designed for tooling and validation.

Key tax engine assumptions
--------------------------

- Self-Employment (SE) tax
  - SE tax base: 92.35% of net self-employment income (Schedule C net) is subject to SE tax.
  - SE tax is split into Social Security (12.4%) and Medicare (2.9%) portions in the engine.
  - Social Security portion is capped at a wage base (illustrative value used: $160,200) — amounts above that are not subject to the SS portion.
  - The total SE tax is rounded to 2 decimal places. The 'half-SE' deduction (the employer-equivalent portion) is computed as half of the SE tax and rounded to 2 decimals.

- Federal income tax
  - A simplified progressive bracket table is used (see `taxgen/taxengine.py`). Taxable income is AGI less the standard deduction (by filing status) and the half-SE deduction.

- Child Tax Credit (CTC)
  - Nominal amount: $2,000 per qualifying dependent in the demo.
  - Phase-out: begins at an illustrative AGI threshold (single: $200k, married: $400k) and reduces the credit by 5% of AGI above the threshold.
  - The engine splits the resulting credit into a non-refundable portion (applied against income tax) and a small refundable portion (illustrative), capped per dependent.

- Earned Income Credit (EIC)
  - The EIC in this prototype is illustrative and intentionally simplified: it's refundable, phases out by AGI, and is computed from a fraction of wages up to a capped amount.

- Rounding and ordering
  - Values like SE tax and deductions are rounded to 2 decimals where shown. Credits are applied in the following order: non-refundable credits (against income tax), payroll taxes (SE tax) are added to total tax, then refundable credits (CTC refundable portion + EIC) reduce total tax (possibly leading to a refund).

Where these rules are implemented
---------------------------------
- `taxgen/taxengine.py` — core tax functions and assumptions.
- `taxgen/generator.py` — uses the tax engine to populate a canonical `Form1040` (AGI, taxable income, tax liability, withholdings, refund/balance due) and attaches generation hints used by transaction generators.

Testing
-------
Run the test suite inside the provided virtual environment:

```powershell
\.venv\Scripts\python -m pytest -q
```

Notes and limitations
---------------------
- This project is a simulator for tooling tests; it does not aim for tax-law compliance. Use it for development and automated testing only.
- Numbers (rates, thresholds) are illustrative and hard-coded for deterministic tests. Update `taxgen/taxengine.py` if you need different assumptions or year-specific rules.

License & contributions
------------------------
MIT-style; contributions welcome. Open an issue for desired features or more realistic tax rules.
