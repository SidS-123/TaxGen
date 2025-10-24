from sfg.tax.withholding import annual_tax_from_taxable, per_period_withholding


def test_annual_tax_simple():
    # small taxable amount falls in first bracket
    tax = annual_tax_from_taxable(5000)
    assert tax == round(5000 * 0.10, 2)


def test_annual_tax_multiple_brackets():
    # amount spanning multiple brackets
    tax = annual_tax_from_taxable(50000)
    # quick sanity: should be > 0 and less than 50000
    assert tax > 0
    assert tax < 50000


def test_per_period_withholding():
    # take a biweekly taxable of $2,000 -> annualized 52k, ensure per period > 0
    per = per_period_withholding(2000, periods_per_year=26)
    assert per > 0
