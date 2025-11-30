import random, uuid
from typing import List

# ------------------------------
# CONFIG
# ------------------------------
SSA_WAGE_BASE_BY_YEAR = {2023: 160200, 2024: 168600, 2025: 176100}
SOCIAL_SECURITY_RATE = 0.062
MEDICARE_RATE = 0.0145
ADDITIONAL_MEDICARE_RATE = 0.009
ADDITIONAL_MEDICARE_THRESHOLD = 200000
ELECTIVE_DEFERRAL_LIMIT_BY_YEAR = {2023: 22500, 2024: 23000, 2025: 23500}
SALT_CAP_BY_YEAR = {2023: 10000, 2024: 10000, 2025: 10000}  # State and local tax deduction cap
SE_TAXABLE_SHARE = 0.9235  # Self-employment income taxable share
AGE_ELDERLY_THRESHOLD = 65  # Age threshold for elderly/blind status
EIC_TABLE_BY_YEAR = {2023: {1: (3816, 400), 2: (7430, 3316), 3: (7430, 3316)}, 2024: {1: (3994, 420), 2: (7744, 3464), 3: (7744, 3464)}, 2025: {1: (4156, 436), 2: (8080, 3604), 3: (8080, 3604)}}  # {year: {num_children: (max_income, max_credit)}}
INVESTMENT_INCOME_LIMIT_BY_YEAR = {2023: 4200, 2024: 4400, 2025: 4600}  # Investment income limit for EITC

STATE_RULES = {
    "CA": {"wage_rule": "box1", "sdi_rate": 0.011, "sdi_cap": 153164},
    "NY": {"wage_rule": "box1", "sdi_fixed": 31.20},
    "NJ": {"wage_rule": "medicare", "tax_rate": 0.0637},
    "PA": {"wage_rule": "medicare", "tax_rate": 0.0307},
    "IL": {"wage_rule": "box1", "tax_rate": 0.0495},
    "OH": {"wage_rule": "box1", "progressive": [(26000,0.0276),(92000,0.0322),(115000,0.0368),(float("inf"),0.0399)]},
    "WA": {"wage_rule": "box1", "tax_rate": 0.0},
    "FL": {"wage_rule": "box1", "tax_rate": 0.0}
}
ALL_STATES = [
    "AL","AK","AZ","AR","CA","CO","CT","DE","FL","GA","HI","ID","IL","IN","IA",
    "KS","KY","LA","ME","MD","MA","MI","MN","MS","MO","MT","NE","NV","NH","NJ",
    "NM","NY","NC","ND","OH","OK","OR","PA","RI","SC","SD","TN","TX","UT","VT",
    "VA","WA","WV","WI","WY","DC"
]

# Payer pool
PAYER_NAMES = [
    "Summit Solutions LLC","Nexus Global Services","BrightWave Marketing","Blue Ridge Logistics",
    "Evergreen Holdings","Pacific Data Corp","IronGate Manufacturing","SilverStar Retail Group",
    "Momentum Innovations Inc","Pinnacle Finance Co","Acme Testing Inc."
]

# helpers
first_names = ["Alex","Taylor","Jordan","Casey","Morgan","Riley","Jamie","Avery","Sam","Cameron","Drew","Quinn","Sid"]
last_names = ["Smith","Johnson","Brown","Taylor","Anderson","Thomas","Jackson","White","Harris","Martin","Clark","Lewis"]

def fake_ssn():
    def part(n):
        s = ''.join(str(random.randint(0,9)) for _ in range(n))
        if set(s) == {"0"}:
            s = "1" + s[1:]
        return s
    return f"{part(3)}-{part(2)}-{part(4)}"


def fake_ein():
    return f"{random.randint(10,99)}-{random.randint(1000000,9999999)}"


def fake_name():
    return f"{random.choice(first_names)} {random.choice(last_names)}"

# Weighted state choice for more realistic distributions
STATE_WEIGHTS = {s: (1.2 if s in ("CA","NY","TX","FL","PA") else 0.6) for s in ALL_STATES}

def weighted_state_choice():
    states = ALL_STATES
    weights = [STATE_WEIGHTS.get(s,0.5) for s in states]
    return random.choices(states, weights=weights, k=1)[0]

def generate_random_payer():
    name = random.choice(PAYER_NAMES)
    ein = fake_ein()
    return name, ein


# ------------------------------
# 1099-MISC state rules & helper
# ------------------------------
MISC_STATE_RULES = {
    "CA": {"wage_rule": "total", "tax_rate": 0.0133},
    "NY": {"wage_rule": "total", "progressive": [(8500,0.04),(11700,0.045),(13900,0.0525),(21400,0.059),(80650,0.0633),(215400,0.0685),(1077550,0.0965),(float("inf"),0.1033)]},
    "IA": {"wage_rule": "total", "progressive": [(17150,0.0036),(34320,0.0064),(68440,0.0080),(102660,0.0088),(float("inf"),0.089)]},
    "OH": {"wage_rule": "total", "progressive": [(26000,0.0276),(92000,0.0322),(115000,0.0368),(float("inf"),0.0399)]},
    "TX": {"wage_rule": "total", "tax_rate": 0.0},
    "FL": {"wage_rule": "total", "tax_rate": 0.0},
    "PA": {"wage_rule": "total", "tax_rate": 0.0307},
    "IL": {"wage_rule": "total", "tax_rate": 0.0495},
}


def compute_state_tax(state: str, taxable_amount: float) -> float:
    """Compute state tax for 1099-MISC-style taxable amounts using MISC_STATE_RULES.

    Returns a rounded tax amount (two decimals). If the state isn't in the map, returns 0.0.
    """
    rules = MISC_STATE_RULES.get(state)
    if not rules:
        return 0.0
    if "progressive" in rules:
        tax = 0.0
        for bracket, rate in rules["progressive"]:
            if taxable_amount <= bracket:
                tax = taxable_amount * rate
                break
        return round(tax, 2)
    elif "tax_rate" in rules:
        return round(taxable_amount * rules["tax_rate"], 2)
    return 0.0


# ------------------------------
# Shared generator helpers
# ------------------------------
def choose_weighted(options: List, weights: List[float]):
    """Choose a single element from `options` using `weights`.

    Convenience wrapper around random.choices to keep calling code concise.
    """
    if not options:
        return None
    try:
        return random.choices(options, weights=weights, k=1)[0]
    except Exception:
        # Fallback to uniform choice if weights are malformed
        return random.choice(options)


def make_nonzero_if_triggered(value, trigger: bool, min_nonzero: float = 1.0):
    """Ensure a small non-zero numeric value when a trigger indicates the field should exist.

    - If `trigger` is False: return the normalized original value (or 0.0 if None).
    - If `trigger` is True and the original value is falsy (None/0): return a small
      randomly jittered amount >= `min_nonzero`.
    """
    try:
        v = 0.0 if value is None else float(value)
    except Exception:
        v = 0.0
    if trigger and (v == 0.0):
        jitter = min_nonzero * (0.5 + random.random())
        return round(min_nonzero + jitter, 2)
    return round(v, 2)


# Simple heuristics to detect taxpayer attributes from context
def is_investor(context: dict) -> bool:
    """Return True if context contains evidence of investment activity."""
    if not context:
        return False
    if context.get('1099_b'):
        return True
    if context.get('broker_profiles'):
        return True
    if context.get('has_investments'):
        return True
    # small heuristic: significant dividend/interest
    divs = context.get('1099_div') or []
    ints = context.get('1099_int') or []
    if any((d.get('amount', 0) > 0 for d in divs)) or any((i.get('amount', 0) > 0 for i in ints)):
        return True
    return False


def is_business_owner(context: dict) -> bool:
    """Return True if context suggests self-employment or business ownership."""
    if not context:
        return False
    if context.get('sched_c'):
        return True
    if context.get('business'):
        return True
    # 1099-MISC/NEC nonemployee compensation
    misc = context.get('1099_misc') or []
    if any((m.get('nonemployee_comp', 0) > 0 for m in misc)):
        return True
    return False


def is_landlord(context: dict) -> bool:
    """Return True if context contains rental/property activity evidence."""
    if not context:
        return False
    if context.get('property'):
        return True
    if context.get('sched_e'):
        return True
    if context.get('rental_income'):
        return True
    return False


def is_farm_owner(context: dict) -> bool:
    """Return True if context contains farm/schedule F evidence."""
    if not context:
        return False
    if context.get('sched_f'):
        return True
    if context.get('farm_income'):
        return True
    return False


# AMT helper constants and simple calculator
AMT_EXEMPTION_BY_YEAR = {2023: 81000, 2024: 84000, 2025: 87000}
AMT_RATE_LOW = 0.26
AMT_RATE_HIGH = 0.28
AMT_RATE_THRESHOLD_BY_YEAR = {2023: 206100, 2024: 206100, 2025: 206100}


def compute_amt_tax(base_amount: float, year: int) -> float:
    """Compute a rough AMT liability from an AMT base amount for the given year.

    This uses a simplified two-rate approach and the year-specific exemption.
    """
    try:
        base = max(0.0, float(base_amount))
    except Exception:
        return 0.0
    exemption = AMT_EXEMPTION_BY_YEAR.get(year, 0)
    taxable = max(0.0, base - exemption)
    threshold = AMT_RATE_THRESHOLD_BY_YEAR.get(year, 206100)
    if taxable <= threshold:
        tax = taxable * AMT_RATE_LOW
    else:
        tax = (threshold * AMT_RATE_LOW) + ((taxable - threshold) * AMT_RATE_HIGH)
    return round(tax, 2)
