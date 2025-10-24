import os
from datetime import datetime
import pandas as pd


class CSVFormatter:
    """Formats and saves financial data as clean, canonical CSV files."""

    def __init__(self, output_dir: str = "./outputs"):
        self.output_dir = output_dir
        os.makedirs(self.output_dir, exist_ok=True)

    def _generate_filename(self, base: str):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        return os.path.join(self.output_dir, f"{base}_{ts}.csv")

    def to_canonical_bank_csv(self, df: pd.DataFrame, profile_id: str, account_id: str, account_type: str = "checking") -> str:
        df = df.copy()
        if "date" in df.columns:
            df["date"] = pd.to_datetime(df["date"]).dt.strftime("%Y-%m-%d")

        rows = []
        for _, r in df.iterrows():
            # ensure row is a mapping (pandas Series -> dict) so .get works consistently
            try:
                rmap = r.to_dict()
            except Exception:
                try:
                    rmap = dict(r)
                except Exception:
                    rmap = {}
            amount = rmap.get("amount", 0)
            debit = abs(amount) if amount < 0 else ""
            credit = amount if amount > 0 else ""
            row = {
                "profile_id": profile_id,
                "account_id": account_id,
                "account_type": account_type,
                "date": rmap.get("date", ""),
                "posted_date": rmap.get("date", ""),
                "description": rmap.get("description", ""),
                        "running_balance": rmap.get("balance_after", rmap.get("running_balance", "")),
                        "currency": rmap.get("currency", "USD"),
                        "time_of_day": rmap.get("time_of_day", ""),
                "debit": debit,
                "credit": credit,
                "running_balance": rmap.get("balance_after", rmap.get("running_balance", "")),
                "currency": rmap.get("currency", "USD"),
            }
            rows.append(row)

        out_df = pd.DataFrame(rows)
        path = self._generate_filename("bank_canonical")
        out_df.to_csv(path, index=False)
        return path

    def to_canonical_card_csv(self, df: pd.DataFrame, profile_id: str, card_id: str) -> str:
        return self.to_canonical_bank_csv(df, profile_id, card_id, account_type="credit_card")

    def to_w2_csv(self, w2_data: dict, profile_id: str) -> str:
        # accept dict-like or object-like w2_data
        def _get_field(obj, name, default=None):
            if obj is None:
                return default
            if hasattr(obj, name):
                return getattr(obj, name)
            try:
                return obj.get(name, default)  # type: ignore
            except Exception:
                return default

        rows = [{
            "profile_id": profile_id,
            "year": _get_field(w2_data, "year"),
            "employer_name": _get_field(w2_data, "employer_name") or _get_field(w2_data, "employer"),
            "employer_ein_stub": _get_field(w2_data, "employer_id", ""),
            "employee_name": _get_field(w2_data, "employee_name"),
            "employee_ssn_last4": str(_get_field(w2_data, "ssn", ""))[-4:],
            "wages": _get_field(w2_data, "wages"),
            "federal_tax_withheld": _get_field(w2_data, "federal_income_tax_withheld"),
            "social_security_wages": _get_field(w2_data, "social_security_wages"),
            "medicare_wages": _get_field(w2_data, "medicare_wages"),
            "state": _get_field(w2_data, "state", ""),
            "state_tax_withheld": _get_field(w2_data, "state_tax_withheld", 0),
        }]

        out_df = pd.DataFrame(rows)
        path = self._generate_filename("w2")
        out_df.to_csv(path, index=False)
        return path
