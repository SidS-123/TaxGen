from sfg.generators.w2_generator import W2Generator
from types import SimpleNamespace


def test_w2_generator_basic_fields():
    profile = SimpleNamespace(
        full_name="Jane Q. Taxpayer",
        employer="Acme Corp",
        income=75000,
        ssn="123-45-6789",
        state="NY",
    )

    gen = W2Generator(seed=123)
    w2 = gen.generate(profile, year=2024)

    # Basic fields present
    assert w2["year"] == 2024
    assert w2["employee_name"] == "Jane Q. Taxpayer"
    assert w2["employer_name"] == "Acme Corp"
    assert w2["ssn"] == "123-45-6789"

    # Numeric sanity
    assert w2["wages"] == 75000
    assert w2["federal_income_tax_withheld"] > 0
    assert w2["social_security_tax_withheld"] > 0
    assert w2["medicare_tax_withheld"] > 0
