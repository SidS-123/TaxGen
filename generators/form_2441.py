"""Form 2441 implementation (moved to underscored canonical module).
"""
from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple, List
import uuid


@dataclass
class Form2441Record:
	id: str = ""
	year: int = 0
	qualifying_person_count: int = 0
	total_work_related_expenses: float = 0.0
	employer_dependent_care_benefits_box10: float = 0.0
	allowable_expense_limit: float = 0.0
	credit_rate_applicable: float = 0.0
	credit_amount_allowed: float = 0.0


def compute_2441(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form2441Record:
	rec = Form2441Record(id=str(uuid.uuid4()), year=year)
	deps = context.get('person_meta', {}).get('dependents') or context.get('dependents') or []
	rec.qualifying_person_count = sum(1 for d in deps if int(d.get('age', 0)) < 13)

	# total work related expenses from context
	total = float(context.get('childcare_payments') or context.get('childcare_total') or 0.0)
	rec.total_work_related_expenses = round(total, 2)

	rec.employer_dependent_care_benefits_box10 = round(float(context.get('w2s', [{}])[0].get('box10') if context.get('w2s') else 0.0), 2)

	# allowable cap
	limit = 3000.0 if rec.qualifying_person_count <= 1 else 6000.0
	rec.allowable_expense_limit = limit

	# credit rate sliding scale by AGI
	agi = float(context.get('person_meta', {}).get('agi') or context.get('income_summary', {}).get('agi') or 0.0)
	if agi < 15000:
		rate = 0.35
	elif agi <= 43000:
		# linear interpolation to 0.20
		rate = 0.35 - (agi - 15000) * (0.15 / (43000 - 15000))
	else:
		rate = 0.20
	rec.credit_rate_applicable = round(rate, 3)

	allowable = max(0.0, min(rec.total_work_related_expenses - rec.employer_dependent_care_benefits_box10, rec.allowable_expense_limit))
	rec.credit_amount_allowed = round(allowable * rec.credit_rate_applicable, 2)

	# write back
	credits = context.setdefault('credits', {})
	credits['child_dependent_care'] = rec.credit_amount_allowed
	return rec


def serialize_2441(rec: Form2441Record) -> Dict[str, Any]:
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


def validate_2441(rec: Form2441Record, context: Dict[str, Any]) -> Tuple[bool, List[str]]:
	issues: List[str] = []
	if rec.credit_amount_allowed < 0:
		issues.append('Negative child care credit')
	ok = len(issues) == 0
	return ok, issues
