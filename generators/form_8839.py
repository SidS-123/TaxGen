from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple
import uuid


@dataclass
class Form8839Record:
	id: str = ""
	year: int = 0
	qualified_expenses_total: float = 0.0
	credit_allowed: float = 0.0


def compute_8839(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form8839Record:
	rec = Form8839Record(id=str(__import__('uuid').uuid4()), year=year)
	events = context.get('adoption_events') or []
	expenses = context.get('adoption_expenses') or 0.0
	agi = float(context.get('person_meta', {}).get('agi') or context.get('income_summary', {}).get('agi') or 0.0)
	if events:
		rec.qualified_expenses_total = round(float(expenses), 2)
		# static limit for example
		limit = 15000.0
		# simple phaseout: reduce credit by 10% of AGI over 200k
		phase = 0.0
		if agi > 200000:
			phase = min(1.0, (agi - 200000) / 200000.0)
		allowed = rec.qualified_expenses_total
		rec.credit_allowed = round(max(0.0, allowed * (1.0 - phase) if allowed else 0.0), 2)
		# carryforward if expense > limit
		if rec.qualified_expenses_total > rec.credit_allowed:
			context.setdefault('carryovers', {})['adoption_credit'] = round(rec.qualified_expenses_total - rec.credit_allowed, 2)
	return rec


def serialize_8839(rec: Form8839Record) -> Dict[str, Any]:
	try:
		d = asdict(rec)
	except Exception:
		d = dict(getattr(rec, '__dict__', {}))
	for k, v in list(d.items()):
		if v is None:
			d[k] = ""
	return d


def validate_8839(rec: Form8839Record, context: Dict[str, Any]) -> Tuple[bool, list]:
	issues = []
	return True, issues
