"""Form 4952 implementation moved into underscored canonical module."""
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple, List
import uuid


@dataclass
class Form4952Record:
	id: str = ""
	year: int = 0
	investment_interest_paid: float = 0.0
	investment_income_total: float = 0.0
	allowed_deduction: float = 0.0
	carryforward_investment_interest: float = 0.0


def compute_4952(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form4952Record:
	rec = Form4952Record(id=str(uuid.uuid4()), year=year)

	# Source of investment interest: explicit key or broker profile/margin
	inv_interest = 0.0
	if 'investment_interest_paid' in context:
		inv_interest = float(context.get('investment_interest_paid') or 0.0)
	else:
		# try to infer from broker_profiles or person_meta
		if context.get('person_meta', {}).get('broker', False) or context.get('broker_profiles'):
			inv_interest = round( (context.get('person_meta', {}).get('agi') or 50000.0) * 0.01, 2)

	# Investment income: interest + ordinary dividends + short-term gains
	int_list = context.get('1099_int') or []
	div_list = context.get('1099_div') or []
	inv_inc = 0.0
	for it in int_list:
		inv_inc += float(it.get('amount') or it.get('interest') or 0.0)
	for dv in div_list:
		inv_inc += float(dv.get('ordinary_dividends') or dv.get('box1b') or 0.0)

	# include short-term gains from sched_d if present
	sd = context.get('sched_d', {}) or {}
	st = sd.get('totals', {}).get('short_term', {})
	inv_inc += float(st.get('gain_loss') or 0.0)

	rec.investment_interest_paid = round(float(inv_interest), 2)
	rec.investment_income_total = round(float(inv_inc), 2)

	allowed = min(rec.investment_interest_paid, rec.investment_income_total)
	rec.allowed_deduction = round(allowed, 2)

	carry = round(max(0.0, rec.investment_interest_paid - rec.allowed_deduction), 2)
	rec.carryforward_investment_interest = carry

	# write back to context
	itemized = context.setdefault('itemized', {})
	itemized['investment_interest_deduction'] = rec.allowed_deduction
	carryovers = context.setdefault('carryovers', {})
	if carry > 0:
		carryovers['investment_interest'] = carry

	return rec


def serialize_4952(rec: Form4952Record) -> Dict[str, Any]:
	try:
		d = asdict(rec)
	except Exception:
		d = dict(getattr(rec, '__dict__', {}))
	out = {}
	for k, v in d.items():
		if isinstance(v, float):
			out[k] = f"{v:.2f}"
		elif v is None:
			out[k] = ''
		else:
			out[k] = v
	return out


def validate_4952(rec: Form4952Record, context: Dict[str, Any]) -> Tuple[bool, List[str]]:
	issues: List[str] = []
	if rec.allowed_deduction > rec.investment_interest_paid + 0.001:
		issues.append('Allowed deduction exceeds interest paid')
	if rec.allowed_deduction > rec.investment_income_total + 0.01:
		issues.append('Allowed deduction exceeds investment income')
	ok = len(issues) == 0
	return ok, issues
