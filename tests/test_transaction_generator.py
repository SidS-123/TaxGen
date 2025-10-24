import pandas as pd
from sfg.generators.transaction_generator import TransactionGenerator

def test_transaction_balance_invariant():
    tg = TransactionGenerator(rng_seed=42)
    df = tg.generate_transactions(num_transactions=60)
    df = df.sort_values(by=["date","txn_id"]).reset_index(drop=True)
    balances = df["balance_after"].astype(float).tolist()
    amounts = df["amount"].astype(float).tolist()
    for i in range(1,len(balances)):
        prev = round(balances[i-1],2)
        amt = round(amounts[i],2)
        curr = round(balances[i],2)
        assert round(prev + amt, 2) == curr, f"Balance invariant failed at {i}"
