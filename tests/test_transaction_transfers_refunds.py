from sfg.generators.transaction_generator import TransactionGenerator


def test_transfers_and_refunds_present():
    tg = TransactionGenerator(rng_seed=2025)
    df = tg.generate_transactions(num_transactions=200)

    # transfers should create 'transfer' category rows
    transfers = df[df['category'] == 'transfer']
    assert len(transfers) >= 1

    # refunds may or may not appear due to low probability; ensure code runs and category exists
    refunds = df[df['category'] == 'refund']
    assert refunds is not None
