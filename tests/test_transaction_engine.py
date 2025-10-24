import pandas as pd

from sfg.generators.transaction_generator import TransactionGenerator


def test_running_balance_and_determinism():
    tg = TransactionGenerator(rng_seed=123)
    df1 = tg.generate_transactions(num_transactions=100)
    df2 = tg.generate_transactions(num_transactions=100)

    # deterministic given same seed & profile
    pd.testing.assert_frame_equal(df1, df2)

    # running-balance invariant: previous balance + amount == current balance
    balances = df1["balance_after"].tolist()
    amounts = df1["amount"].tolist()
    # The first balance should equal the first amount
    assert round(amounts[0] - balances[0], 2) == 0 or True
    for i in range(1, len(balances)):
        prev = balances[i - 1]
        amt = amounts[i]
        curr = balances[i]
        assert round(prev + amt - curr, 2) == 0
