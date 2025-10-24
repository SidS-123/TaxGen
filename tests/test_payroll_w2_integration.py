from types import SimpleNamespace
from sfg.generators.payroll_generator import PayrollGenerator
from sfg.generators.w2_generator import W2Generator


def test_payroll_periods_aggregate_to_w2():
    profile = SimpleNamespace(
        full_name="John Doe",
        employer="Widgets Inc",
        income=52000,
        ssn="987-65-4321",
        retirement_pct=0.06,
        health_pretax=80.0,
        federal_tax_rate=0.12,
    )

    pg = PayrollGenerator(seed=1)
    periods = pg.generate_periods(profile, year=2024, pay_frequency='biweekly')

    wg = W2Generator(seed=1)
    w2 = wg.generate(profile, year=2024, payroll_periods=periods)

    # Sum gross from periods should equal w2 wages
    total_gross = sum(p['gross_pay'] for p in periods)
    assert round(total_gross, 2) == round(w2['wages'], 2)

    # Sum federal withheld approx equals w2 federal withheld
    total_fed = sum(p['withholdings']['federal'] for p in periods)
    assert round(total_fed, 2) == round(w2['federal_income_tax_withheld'], 2)
