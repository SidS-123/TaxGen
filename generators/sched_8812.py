"""
Schedule 8812 – Credits for Qualifying Children & Other Dependents
Used for generating values for the 1040 based on taxpayer + dependent info.

Inputs expected:
- agi
- num_qualifying_children (under 17)
- num_other_dependents
- earned_income
- child_tax_credit_per_child
- other_dependent_credit
- refundable_percentage (usually 15%)
- earned_income_threshold (usually $2,500)

Outputs:
- total_ctc
- non_refundable_ctc
- refundable_actc
"""

from dataclasses import dataclass
from dataclasses import asdict, field
import json
import random

@dataclass
class Schedule8812Result:
    total_ctc: float
    non_refundable_ctc: float
    refundable_actc: float


class Schedule8812:
    def __init__(
        self,
        agi: float,
        num_qualifying_children: int,
        num_other_dependents: int,
        earned_income: float,
        child_tax_credit_per_child: int = 2000,
        other_dependent_credit: int = 500,
        refundable_percentage: float = 0.15,
        earned_income_threshold: int = 2500,
        phaseout_threshold: int = 200000,   # 400k MFJ
    ):
        self.agi = agi
        self.num_qc = num_qualifying_children
        self.num_od = num_other_dependents
        self.earned_income = earned_income
        self.ctc_per_child = child_tax_credit_per_child
        self.odc_amount = other_dependent_credit
        self.refundable_percentage = refundable_percentage
        self.earned_income_threshold = earned_income_threshold
        self.phaseout_threshold = phaseout_threshold

    # ----------------------------------------------------------
    # Main compute function
    # ----------------------------------------------------------
    def compute(self) -> Schedule8812Result:
        total_ctc_before_phaseout = (
            self.num_qc * self.ctc_per_child
            + self.num_od * self.odc_amount
        )

        # Phaseout calculation
        phaseout = self._calc_phaseout(total_ctc_before_phaseout)
        total_ctc_after_phaseout = max(0, total_ctc_before_phaseout - phaseout)

        # Refundable ACTC
        refundable_actc = self._calc_actc()

        # IRS cap: refundable part cannot exceed remaining child-credit portion
        refundable_actc = min(refundable_actc, self.num_qc * self.ctc_per_child)

        # Non-refundable portion
        non_refundable_ctc = total_ctc_after_phaseout - refundable_actc
        non_refundable_ctc = max(0, non_refundable_ctc)

        return Schedule8812Result(
            total_ctc=total_ctc_after_phaseout,
            non_refundable_ctc=non_refundable_ctc,
            refundable_actc=refundable_actc,
        )

    # ----------------------------------------------------------
    # Phaseout logic
    # ----------------------------------------------------------
    def _calc_phaseout(self, total_ctc_before_phaseout: float) -> float:
        if self.agi <= self.phaseout_threshold:
            return 0

        excess_agi = self.agi - self.phaseout_threshold
        reduction_units = excess_agi // 1000
        reduction_amount = reduction_units * 50  # IRS formula

        return min(reduction_amount, total_ctc_before_phaseout)

    # ----------------------------------------------------------
    # Refundable Additional Child Tax Credit (ACTC)
    # ----------------------------------------------------------
    def _calc_actc(self) -> float:
        """
        ACTC = 15% * (earned_income - 2500)
        Child-based refundable portion. Not available for "other dependents".
        """
        if self.num_qc == 0:
            return 0  # No ACTC unless qualifying child under 17

        if self.earned_income <= self.earned_income_threshold:
            return 0

        refundable_base = (self.earned_income - self.earned_income_threshold)
        refundable_amount = refundable_base * self.refundable_percentage

        return max(0, refundable_amount)


# -------------------------------------------------------------------
# Generator-style wrapper for compute/serialize pattern
# -------------------------------------------------------------------
@dataclass
class Schedule8812Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    total_ctc: float = 0.0
    non_refundable_ctc: float = 0.0
    refundable_actc: float = 0.0
    num_qualifying_children: int = 0
    num_other_dependents: int = 0
    earned_income: float = 0.0
    agi: float = 0.0


def compute_schedule_8812(year:int, context:dict) -> Schedule8812Record:
    rec = Schedule8812Record()
    rec.year = year
    # Pull values from context with sensible defaults
    agi = float(context.get('agi', 0.0))
    earned = float(context.get('earned_income', context.get('wages', 0.0)))
    # count dependents from person_meta if provided
    person_meta = context.get('person_meta', {}) or {}
    dependents = person_meta.get('dependents', []) if isinstance(person_meta, dict) else []
    num_qc = context.get('num_qualifying_children', sum(1 for d in dependents if d.get('age',99) < 17))
    num_od = context.get('num_other_dependents', max(0, len(dependents) - (num_qc or 0)))

    s = Schedule8812(
        agi=agi,
        num_qualifying_children=int(num_qc or 0),
        num_other_dependents=int(num_od or 0),
        earned_income=earned,
    )

    res = s.compute()
    rec.total_ctc = round(res.total_ctc,2)
    rec.non_refundable_ctc = round(res.non_refundable_ctc,2)
    rec.refundable_actc = round(res.refundable_actc,2)
    rec.num_qualifying_children = int(num_qc or 0)
    rec.num_other_dependents = int(num_od or 0)
    rec.earned_income = round(earned,2)
    rec.agi = round(agi,2)
    return rec


def serialize_schedule_8812(rec:Schedule8812Record):
    d = asdict(rec)
    for k,v in d.items():
        if v is None:
            d[k] = ""
        elif isinstance(v, float):
            d[k] = f"{v:.2f}"
    return d


# -------------------------------------------------------------------
# Example usage
# -------------------------------------------------------------------
if __name__ == "__main__":
    tax = Schedule8812(
        agi=72000,
        num_qualifying_children=2,
        num_other_dependents=1,
        earned_income=45000,
    )

    result = tax.compute()
    print(result)
