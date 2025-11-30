from dataclasses import dataclass, asdict, field
from typing import Dict, List
import random

@dataclass
class Form4562Record:
    id: str = field(default_factory=lambda: __import__('uuid').uuid4().hex)
    year: int = 0
    section179_deduction: float = 0.0
    bonus_depreciation: float = 0.0
    macrs_depreciation: float = 0.0
    asset_cost: float = 0.0
    prior_depreciation: float = 0.0
    listed_property: bool = False
    luxury_vehicle_limits: float = 0.0
    amortization: float = 0.0


def _sum_assets(ctx, keys):
    total = 0.0
    assets = []
    for k in keys:
        a = ctx.get(k)
        if isinstance(a, list):
            assets.extend(a)
    for it in assets:
        try:
            basis = float(it.get('basis', 0.0) if isinstance(it, dict) else getattr(it, 'basis', 0.0) or 0.0)
            total += basis
        except Exception:
            continue
    return total, assets


def compute_4562(year: int, context: Dict) -> Form4562Record:
    rec = Form4562Record()
    rec.year = year
    total_assets_cost, assets = _sum_assets(context, ['sched_c', 'sched_e', 'sched_f'])
    rec.asset_cost = round(total_assets_cost, 2)
    if total_assets_cost <= 0.0:
        return rec

    # Section 179: allow 30-60% of assets if below 1M, else limited
    if total_assets_cost < 1000000:
        rec.section179_deduction = round(total_assets_cost * random.uniform(0.30, 0.60), 2)
    else:
        rec.section179_deduction = round(min(1000000, total_assets_cost * 0.3), 2)

    remaining_basis = max(0.0, total_assets_cost - rec.section179_deduction)
    # Bonus depreciation 40-60% of remaining
    rec.bonus_depreciation = round(remaining_basis * random.uniform(0.40, 0.60), 2)
    remaining_basis = max(0.0, remaining_basis - rec.bonus_depreciation)

    # MACRS: simple proxy - use 1/class_life per year for each asset; sum
    macrs_total = 0.0
    for a in assets:
        try:
            basis = float(a.get('basis', 0.0) if isinstance(a, dict) else getattr(a, 'basis', 0.0) or 0.0)
            life = int(a.get('class_life', 7) if isinstance(a, dict) else getattr(a, 'class_life', 7) or 7)
            if life <= 0:
                life = 7
            macrs_total += basis * (1.0 / life)
        except Exception:
            continue
    rec.macrs_depreciation = round(min(macrs_total, remaining_basis), 2)

    # prior depreciation: sum of accumulated_depr if present
    prior = 0.0
    for a in assets:
        if isinstance(a, dict):
            prior += float(a.get('prior_depreciation', 0.0) or 0.0)
    rec.prior_depreciation = round(prior, 2)

    # Listed property: check for 'listed' flag on assets
    rec.listed_property = any((a.get('listed', False) if isinstance(a, dict) else getattr(a, 'listed', False)) for a in assets)

    # luxury vehicle limits: approximate for any 'vehicle' in context
    vehicle = context.get('business', {}).get('vehicle') or context.get('vehicle')
    if vehicle:
        rec.luxury_vehicle_limits = round(random.uniform(2000.0, 8000.0), 2)

    # amortization: small percent of intangible assets
    prop_imp = context.get('property', {}).get('improvements', [])
    amort = 0.0
    for it in (prop_imp or []):
        try:
            b = float(it.get('basis', 0.0) if isinstance(it, dict) else getattr(it, 'basis', 0.0) or 0.0)
            amort += b * 0.05
        except Exception:
            continue
    rec.amortization = round(amort, 2)

    # Write totals into context
    context.setdefault('depreciation', {})
    context['depreciation']['total'] = round(rec.section179_deduction + rec.bonus_depreciation + rec.macrs_depreciation + rec.amortization, 2)
    # propagate per-schedule simple split (50/30/20 heuristics)
    context.setdefault('sched_c', {})
    context.setdefault('sched_e', {})
    context.setdefault('sched_f', {})
    context['sched_c'].setdefault('depreciation', 0.0)
    context['sched_e'].setdefault('depreciation', 0.0)
    context['sched_f'].setdefault('depreciation', 0.0)
    total = context['depreciation']['total']
    context['sched_c']['depreciation'] = round(total * 0.5, 2)
    context['sched_e']['depreciation'] = round(total * 0.3, 2)
    context['sched_f']['depreciation'] = round(total * 0.2, 2)

    return rec


def serialize_4562(rec: Form4562Record) -> Dict[str, str]:
    d = asdict(rec)
    for k, v in list(d.items()):
        if isinstance(v, bool):
            d[k] = 'Y' if v else 'N'
        elif isinstance(v, (int, float)):
            d[k] = f"{float(v):.2f}"
        elif v is None:
            d[k] = ''
    return d


def validate_4562(rec: Form4562Record):
    issues = []
    try:
        if rec.asset_cost < 0:
            issues.append('asset_cost_negative')
    except Exception:
        issues.append('validate_error')
    return (len(issues) == 0, issues)
