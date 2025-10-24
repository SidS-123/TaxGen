import os
import pandas as pd
from sfg.formatters.csv_formatter import CSVFormatter

def test_canonical_bank_csv(tmp_path):
    cf = CSVFormatter(output_dir=str(tmp_path))
    df = pd.DataFrame([{"date":"2024-01-02","amount":100.0,"balance_after":100.0}])
    path = cf.to_canonical_bank_csv(df, profile_id="P1", account_id="A1")
    assert os.path.exists(path)
    read = pd.read_csv(path)
    assert "profile_id" in read.columns
