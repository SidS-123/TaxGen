from typing import Optional, Any, Tuple


class Interlinker:
    """Small helper to run simple consistency passes across account DataFrames.

    Current behavior: noop that returns the inputs, placeholder for later heuristics.
    """

    def __init__(self, bank_df: Optional[Any] = None, card_df: Optional[Any] = None, w2: Optional[Any] = None):
        self.bank_df = bank_df
        self.card_df = card_df
        self.w2 = w2

    def run_all(self) -> Tuple[Optional[Any], Optional[Any]]:
        # Placeholder: real interlinking is future work. Return unchanged dfs.
        return self.bank_df, self.card_df
