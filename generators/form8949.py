"""Form 8949 (scaffold)
compute_8949, serialize_8949, validate_8949 stubs.
"""
from dataclasses import dataclass, asdict
from typing import Any, Dict, List, Tuple
import datetime
import random
import uuid

@dataclass
class Form8949Record:
    id: str = ""
    year: int = 0
    transactions: List[Dict[str, Any]] = None
    totals_short_term_proceeds: float = 0.0
    totals_short_term_cost: float = 0.0
    totals_short_term_gain_loss: float = 0.0
    totals_long_term_proceeds: float = 0.0
    totals_long_term_cost: float = 0.0
    totals_long_term_gain_loss: float = 0.0
    adjustments_add: float = 0.0
    adjustments_sub: float = 0.0
    net_total_gain_loss: float = 0.0


def _parse_date(d):
    if not d:
        return None
    if isinstance(d, datetime.date):
        return d
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%Y/%m/%d"):
        try:
            return datetime.datetime.strptime(d, fmt).date()
        except Exception:
            continue
    return None


def compute_8949(year: int, context: Dict[str, Any], allow_state: bool = True, strict_mode: bool = False) -> Form8949Record:
    """Compute a realistic Form 8949 from `context['1099_b']` and `context['4797']`.

    If no 1099-b present but the taxpayer appears to be an investor (heuristic), generate a few plausible sales.
    Writes serialized output into `context['sched_d']['form8949']` and aggregates into `context['sched_d']['totals']`.
    """
    rec = Form8949Record(id=str(uuid.uuid4()), year=year, transactions=[])

    raw = context.get('1099_b') or []
    # heuristic investor detection
    investor_hint = bool(context.get('person_meta', {}).get('investor')) or bool(context.get('broker_profiles'))
    if not raw and investor_hint:
        # generate 1-3 plausible sales
        n = random.randint(1, 3)
        for i in range(n):
            acq = datetime.date(year - random.randint(0, 3), random.randint(1, 12), random.randint(1, 28))
            sold = acq + datetime.timedelta(days=random.randint(30, 1200))
            proceeds = round(random.uniform(500.0, 50000.0), 2)
            basis = round(proceeds * random.uniform(0.5, 0.95), 2)
            raw.append({'proceeds': proceeds, 'cost_basis': basis, 'date_acquired': acq.isoformat(), 'date_sold': sold.isoformat(), 'covered': True, 'wash_sale': False, 'cusip': f"SIM{i}", 'description': 'Synthetic sale'})

    # include 4797 business sales as long-term business gains (mark as long-term by default)
    biz_sales = context.get('4797') or []
    for b in biz_sales:
        # expect b to include selling_price/basis/accum_depr
        raw.append({'proceeds': b.get('selling_price', 0.0), 'cost_basis': b.get('basis', 0.0), 'date_acquired': b.get('date_acquired'), 'date_sold': b.get('date_sold'), 'covered': True, 'wash_sale': False, 'cusip': b.get('asset_id', '4797'), 'description': b.get('description', 'Business asset sale')})

    adj_add = 0.0
    adj_sub = 0.0

    for r in raw:
        proceeds = float(r.get('proceeds') or 0.0)
        cb = r.get('cost_basis')
        cost_basis = None if cb in (None, '', 0) and r.get('covered') is False else (float(cb) if cb not in (None, '') else None)

        da = _parse_date(r.get('date_acquired'))
        ds = _parse_date(r.get('date_sold'))
        short_or_long = None
        if da and ds:
            days = (ds - da).days
            short_or_long = 'S' if days < 365 else 'L'
        else:
            # fallback: treat as long if cost basis older
            short_or_long = 'L' if random.random() < 0.6 else 'S'

        gain_loss = None
        if cost_basis is not None:
            gain_loss = round(proceeds - cost_basis, 2)

        wash_sale_adj = 0.0
        if r.get('wash_sale') and gain_loss is not None and gain_loss < 0:
            # disallowed loss added to basis of repurchased security (approximate)
            wash_sale_adj = round(abs(gain_loss) * random.uniform(0.5, 1.0), 2)
            adj_add += wash_sale_adj

        covered_flag = bool(r.get('covered', True))

        tx = {
            'cusip': r.get('cusip') or '',
            'description': r.get('description') or '',
            'date_acquired': r.get('date_acquired') or '',
            'date_sold': r.get('date_sold') or '',
            'proceeds': round(proceeds, 2),
            'cost_basis': (round(cost_basis, 2) if cost_basis is not None else None),
            'gain_loss': gain_loss,
            'short_or_long': short_or_long,
            'wash_sale_loss_adjustment': wash_sale_adj if wash_sale_adj else None,
            'covered_flag': covered_flag,
        }
        rec.transactions.append(tx)

        # accumulate totals where numeric
        if short_or_long == 'S':
            rec.totals_short_term_proceeds += proceeds
            if cost_basis is not None:
                rec.totals_short_term_cost += cost_basis
            if gain_loss is not None:
                rec.totals_short_term_gain_loss += gain_loss
        else:
            rec.totals_long_term_proceeds += proceeds
            if cost_basis is not None:
                rec.totals_long_term_cost += cost_basis
            if gain_loss is not None:
                rec.totals_long_term_gain_loss += gain_loss

    rec.adjustments_add = round(adj_add, 2)
    rec.adjustments_sub = round(adj_sub, 2)
    rec.net_total_gain_loss = round((rec.totals_short_term_gain_loss + rec.totals_long_term_gain_loss) + rec.adjustments_add - rec.adjustments_sub, 2)

    # write back to context for downstream consumers
    sched_d = context.setdefault('sched_d', {})
    sched_d['form8949'] = serialize_8949(rec)
    sched_d.setdefault('totals', {})
    sched_d['totals']['short_term'] = {
        'proceeds': round(rec.totals_short_term_proceeds, 2),
        'cost': round(rec.totals_short_term_cost, 2),
        'gain_loss': round(rec.totals_short_term_gain_loss, 2),
    }
    sched_d['totals']['long_term'] = {
        'proceeds': round(rec.totals_long_term_proceeds, 2),
        'cost': round(rec.totals_long_term_cost, 2),
        'gain_loss': round(rec.totals_long_term_gain_loss, 2),
    }

    return rec


def _fmt(v):
    if v is None:
        return ''
    if isinstance(v, float):
        return f"{v:.2f}"
    return str(v)


def serialize_8949(rec: Form8949Record) -> Dict[str, Any]:
    try:
        d = asdict(rec)
    except Exception:
        d = dict(getattr(rec, '__dict__', {}))
    # normalize None -> ""
    for k, v in list(d.items()):
        if v is None:
            d[k] = ""
    return d


def validate_8949(rec: Form8949Record, context: Dict[str, Any]) -> Tuple[bool, List[str]]:
    issues = []
    # Basic validation: transactions present vs totals (to be implemented)
    return (True, issues)

def validate_8949(rec: Form8949Record, context: Dict[str, Any]) -> Tuple[bool, List[str]]:
    issues: List[str] = []
    # check totals match transaction sums (within cents)
    s_st_pro = sum((float(t.get('proceeds') or 0.0) for t in rec.transactions if t.get('short_or_long') == 'S'))
    s_st_cost = sum((float(t.get('cost_basis') or 0.0) for t in rec.transactions if t.get('short_or_long') == 'S' and t.get('cost_basis') is not None))
    s_st_gain = sum((float(t.get('gain_loss') or 0.0) for t in rec.transactions if t.get('short_or_long') == 'S' and t.get('gain_loss') is not None))

    s_lt_pro = sum((float(t.get('proceeds') or 0.0) for t in rec.transactions if t.get('short_or_long') == 'L'))
    s_lt_cost = sum((float(t.get('cost_basis') or 0.0) for t in rec.transactions if t.get('short_or_long') == 'L' and t.get('cost_basis') is not None))
    s_lt_gain = sum((float(t.get('gain_loss') or 0.0) for t in rec.transactions if t.get('short_or_long') == 'L' and t.get('gain_loss') is not None))

    def almost_eq(a, b, tol=0.01):
        return abs(a - b) <= tol

    if not almost_eq(s_st_pro, rec.totals_short_term_proceeds):
        issues.append(f"Short-term proceeds mismatch: {s_st_pro} != {rec.totals_short_term_proceeds}")
    if not almost_eq(s_st_cost, rec.totals_short_term_cost):
        issues.append(f"Short-term cost mismatch: {s_st_cost} != {rec.totals_short_term_cost}")
    if not almost_eq(s_st_gain, rec.totals_short_term_gain_loss):
        issues.append(f"Short-term gain mismatch: {s_st_gain} != {rec.totals_short_term_gain_loss}")

    if not almost_eq(s_lt_pro, rec.totals_long_term_proceeds):
        issues.append(f"Long-term proceeds mismatch: {s_lt_pro} != {rec.totals_long_term_proceeds}")
    if not almost_eq(s_lt_cost, rec.totals_long_term_cost):
        issues.append(f"Long-term cost mismatch: {s_lt_cost} != {rec.totals_long_term_cost}")
    if not almost_eq(s_lt_gain, rec.totals_long_term_gain_loss):
        issues.append(f"Long-term gain mismatch: {s_lt_gain} != {rec.totals_long_term_gain_loss}")

    # classification: if dates available, ensure short/long is correct
    for t in rec.transactions:
        da = _parse_date(t.get('date_acquired'))
        ds = _parse_date(t.get('date_sold'))
        if da and ds:
            days = (ds - da).days
            expected = 'S' if days < 365 else 'L'
            if t.get('short_or_long') != expected:
                issues.append(f"Transaction classification mismatch for {t.get('cusip')}: expected {expected} got {t.get('short_or_long')}")

    # basic sanity: no negative proceeds
    for t in rec.transactions:
        if float(t.get('proceeds') or 0.0) < 0:
            issues.append(f"Negative proceeds for transaction {t.get('cusip')}")

    ok = len(issues) == 0
    return ok, issues
