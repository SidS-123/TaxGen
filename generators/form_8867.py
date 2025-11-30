from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple, List
import uuid


@dataclass
class Form8867Record:
	id: str = ""
	year: int = 0
	preparer_name: str = ""
	issues_flagged: List[str] = None


def compute_8867(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form8867Record:
	rec = Form8867Record(id=str(__import__('uuid').uuid4()), year=year, issues_flagged=[])
	prep = context.get('returns_prepared_by')
	credits = context.get('credits_claimed') or context.get('credits') or {}
	if prep and credits:
		rec.preparer_name = prep.get('name') or prep.get('firm') or ''
		# build due diligence questions
		dd = {}
		for c in ('EIC', 'CTC'):
			dd[c] = True if credits.get(c) else False
		# simulate small chance of a failed check
		failed = False
		import random
		if random.random() < 0.03:
			failed = True
			rec.issues_flagged.append('failed_due_diligence')
			context.setdefault('audit_risk', 0)
			context['audit_risk'] = context.get('audit_risk', 0) + 1
		context.setdefault('preparer', {})
		context['preparer']['due_diligence'] = {'questions': dd, 'issues': rec.issues_flagged}
	return rec


def serialize_8867(rec: Form8867Record) -> Dict[str, Any]:
	try:
		d = asdict(rec)
	except Exception:
		d = dict(getattr(rec, '__dict__', {}))
	for k, v in list(d.items()):
		if v is None:
			d[k] = ""
	return d


def validate_8867(rec: Form8867Record, context: Dict[str, Any]) -> Tuple[bool, list]:
	issues = []
	return True, issues
