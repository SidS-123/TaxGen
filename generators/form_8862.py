from dataclasses import dataclass, asdict
from typing import Any, Dict, Tuple
import uuid


@dataclass
class Form8862Record:
	id: str = ""
	year: int = 0
	reinstatement_allowed: bool = False
	eic_amount_estimated: float = 0.0


def compute_8862(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form8862Record:
	rec = Form8862Record(id=str(__import__('uuid').uuid4()), year=year)
	pm = context.get('person_meta', {}) or {}
	if pm.get('prior_eic_denied'):
		# high chance we need 8862
		rec.reinstatement_allowed = False
		# basic eligibility checks
		w2s = context.get('w2s') or []
		wages = sum(float(w.get('wages') or w.get('box1') or 0.0) for w in w2s)
		deps = context.get('dependents') or pm.get('dependents') or []
		num_children = len(deps)
		agi = float(context.get('income_summary', {}).get('agi') or pm.get('agi') or 0.0)
		# simplistic EIC estimate
		if wages > 0 and agi < (50000 if num_children else 22000):
			rec.reinstatement_allowed = True
			# approximate EIC using a simple table
			base = 560 if num_children == 0 else (3700 if num_children == 1 else 6000)
			rec.eic_amount_estimated = round(min(base, wages * 0.1), 2)
	return rec


def serialize_8862(rec: Form8862Record) -> Dict[str, Any]:
	try:
		d = asdict(rec)
	except Exception:
		d = dict(getattr(rec, '__dict__', {}))
	for k, v in list(d.items()):
		if v is None:
			d[k] = ""
	return d


def validate_8862(rec: Form8862Record, context: Dict[str, Any]) -> Tuple[bool, list]:
	issues = []
	return True, issues
