import streamlit as st
import io, zipfile, csv, random
import pandas as pd
from typing import List, Tuple
from generators.prob_config import PROBS

from generators.common import (
    generate_random_payer,
    weighted_state_choice,
    ALL_STATES,
    ELECTIVE_DEFERRAL_LIMIT_BY_YEAR,
    fake_name,
    fake_ssn,
    fake_ein,
)
from generators.common import (
    choose_weighted,
    make_nonzero_if_triggered,
    is_investor,
    is_business_owner,
    is_landlord,
    is_farm_owner,
    compute_amt_tax,
)
from generators.w2 import compute_w2, serialize_w2, enforce_strict_limits
from generators.nec import compute_nec, serialize_nec
from generators.int import compute_1099_int, serialize_int
from generators.misc import compute_1099_misc, serialize_misc
from generators.k import compute_1099_k, serialize_k
from generators.b import compute_1099_b, serialize_b
from generators.div import compute_1099_div, serialize_div
from generators.r import compute_1099_r, serialize_r
from generators.sa import compute_1099_sa, serialize_sa
from generators.ssa import compute_ssa, serialize_ssa
from generators.rrb import compute_rrb, serialize_rrb
from generators.rrb_r import compute_rrb_r, serialize_rrb_r
from generators.c import compute_1099_c, serialize_c
from generators.w4 import generate_w4, serialize_w4
from generators.w4p import generate_w4p, serialize_w4p
from generators.w7 import generate_w7, serialize_w7
from generators.form_1040 import compute_1040, serialize_1040
from generators.form_1040_nr import compute_1040_nr, serialize_1040_nr
from generators.form_1040_x import compute_1040_x, serialize_1040_x
from generators.form_1040_es import compute_1040_es, serialize_1040_es

# Schedule imports
from generators.sched_1 import compute_schedule_1, serialize_schedule_1
from generators.sched_2 import compute_schedule_2, serialize_schedule_2
from generators.sched_3 import compute_schedule_3, serialize_schedule_3
from generators.sched_8812 import compute_schedule_8812, serialize_schedule_8812
from generators.sched_a import compute_schedule_a, serialize_schedule_a
from generators.sched_b import compute_schedule_b, serialize_schedule_b
from generators.sched_c import compute_schedule_c, serialize_schedule_c
from generators.sched_d import compute_schedule_d, serialize_schedule_d
from generators.sched_e import compute_schedule_e, serialize_schedule_e
from generators.sched_eic import compute_schedule_eic, serialize_schedule_eic
from generators.sched_f import compute_schedule_f, serialize_schedule_f
from generators.sched_r import compute_schedule_r, serialize_schedule_r
from generators.sched_se import compute_schedule_se, serialize_schedule_se
# Investment / family / AMT form generators
from generators.form_8949 import compute_8949, serialize_8949
from generators.form_6251 import compute_6251, serialize_6251
from generators.form_4952 import compute_4952, serialize_4952
from generators.form_2439 import compute_2439, serialize_2439
from generators.form_8615 import compute_8615, serialize_8615
from generators.form_2441 import compute_2441, serialize_2441
from generators.form_8862 import compute_8862, serialize_8862
from generators.form_8839 import compute_8839, serialize_8839
from generators.form_8867 import compute_8867, serialize_8867
from generators.form_972 import compute_972, serialize_972
import os
import importlib
import inspect

st.set_page_config(layout="wide")
st.title("Synthetic W-2 / 1099 Generator (Modular)")

year = st.selectbox("Tax Year", [2023, 2024, 2025], index=0)
count = st.slider("How many records to generate?", 1, 500, 50)
strict_mode = st.checkbox("Strict IRS Mode (enforce limits)")
randomize_payer = st.checkbox("Randomize payer per record (random names + EINs)", value=True)

ALL_FORM_OPTIONS = [
    "W-2", "W-4", "W-4P", "W-7",
    "Form 1040", "Form 1040-NR", "Form 1040-X", "Form 1040-ES",
    "1099-NEC", "1099-INT", "1099-MISC", "1099-K", "1099-B", "1099-DIV",
    "1099-R", "1099-SA", "SSA-1099", "RRB-1099", "RRB-1099-R", "1099-C",
    "Schedule 1", "Schedule 2", "Schedule 3", "Schedule A", "Schedule B", "Schedule C",
    "Schedule D", "Schedule E", "Schedule EIC", "Schedule F", "Schedule R", "Schedule SE",
    "Schedule 8812",
    # Investment / Family / AMT forms
    "Form 8949", "Form 6251", "Form 4952", "Form 2439", "Form 8615", "Form 2441", "Form 8862", "Form 8839", "Form 8867", "Form 972",
]

# Discover dynamic form modules in the `generators` package and expose them in the UI
_dynamic_module_map = {}
try:
    gen_dir = os.path.join(os.path.dirname(__file__), 'generators')
    for fn in os.listdir(gen_dir):
        if fn.startswith('form_') and fn.endswith('.py'):
            mod_name = fn[:-3]
            # create a readable label
            label = mod_name.replace('form_', 'Form ').replace('_', ' ')
            # avoid duplicates
            if label not in ALL_FORM_OPTIONS:
                ALL_FORM_OPTIONS.append(label)
            _dynamic_module_map[label] = mod_name
except Exception:
    _dynamic_module_map = {}

forms = st.multiselect("Forms to generate", ALL_FORM_OPTIONS, default=["W-2"]) 
gen_w2 = "W-2" in forms
gen_nec = "1099-NEC" in forms
gen_int = "1099-INT" in forms
gen_misc = "1099-MISC" in forms
gen_k = "1099-K" in forms
gen_b = "1099-B" in forms
gen_div = "1099-DIV" in forms
gen_r = "1099-R" in forms
gen_sa = "1099-SA" in forms
gen_ssa = "SSA-1099" in forms
gen_rrb = "RRB-1099" in forms
gen_rrb_r = "RRB-1099-R" in forms
gen_c = "1099-C" in forms
gen_sched_1 = "Schedule 1" in forms
gen_sched_2 = "Schedule 2" in forms
gen_sched_3 = "Schedule 3" in forms
gen_sched_a = "Schedule A" in forms
gen_sched_b = "Schedule B" in forms
gen_sched_c = "Schedule C" in forms
gen_sched_d = "Schedule D" in forms
gen_sched_e = "Schedule E" in forms
gen_sched_eic = "Schedule EIC" in forms
gen_sched_f = "Schedule F" in forms
gen_sched_r = "Schedule R" in forms
gen_sched_se = "Schedule SE" in forms
gen_sched_8812 = "Schedule 8812" in forms
gen_w4 = "W-4" in forms
gen_w4p = "W-4P" in forms
gen_w7 = "W-7" in forms
gen_1040 = "Form 1040" in forms
gen_1040_nr = "Form 1040-NR" in forms
gen_1040_x = "Form 1040-X" in forms
gen_1040_es = "Form 1040-ES" in forms

# New form flags
gen_8949 = "Form 8949" in forms
gen_6251 = "Form 6251" in forms
gen_4952 = "Form 4952" in forms
gen_2439 = "Form 2439" in forms
gen_8615 = "Form 8615" in forms
gen_2441 = "Form 2441" in forms
gen_8862 = "Form 8862" in forms
gen_8839 = "Form 8839" in forms
gen_8867 = "Form 8867" in forms
gen_972 = "Form 972" in forms

# dynamic selections from form labels discovered earlier
selected_dynamic_forms = [lbl for lbl in forms if lbl in _dynamic_module_map]

pair_in_folders = st.checkbox("Group each generated record into its own folder inside ZIP", value=True)

st.sidebar.header("1099-INT tuning")
_tax_exempt_prob = st.sidebar.slider("Tax-exempt interest probability (Box8)", 0.0, 0.5, 0.12, 0.01)
_treasury_prob = st.sidebar.slider("Treasury/Savings bonds probability (Box3)", 0.0, 0.4, 0.08, 0.01)
_foreign_tax_prob = st.sidebar.slider("Foreign tax probability (Box6)", 0.0, 0.2, 0.02, 0.01)
_backup_wh_prob = st.sidebar.slider("Backup withholding probability", 0.0, 0.1, 0.015, 0.005)

# MISC state-tax toggle
apply_misc_state = st.sidebar.checkbox("Apply MISC state tax rules (compute_state_tax)", value=True)

# Prefab activity toggles to bias generation
prefer_investors = st.sidebar.checkbox("Prefer investor activity (affects 1099-INT)", value=False)
prefer_business = st.sidebar.checkbox("Prefer business owners (affects 1099-NEC/Schedule C)", value=False)
prefer_landlords = st.sidebar.checkbox("Prefer landlords (affects Schedule E)", value=False)
st.sidebar.header("Generator Probabilities")
with st.sidebar.expander("Tune generation probabilities (runtime)", expanded=False):
    # For each form config in PROBS, create controls
    for form_key, params in PROBS.items():
        lbl = form_key.replace('_', ' ').title()
        with st.expander(lbl, expanded=False):
            for p_key, p_val in params.items():
                control_key = f"prob_{form_key}_{p_key}"
                # Determine control type: if value appears to be a probability (0.0-1.0), use slider
                try:
                    v = float(p_val)
                except Exception:
                    # fallback to text input
                    new_val = st.text_input(p_key, value=str(p_val), key=control_key)
                    try:
                        # attempt to coerce to float where sensible
                        PROBS[form_key][p_key] = float(new_val)
                    except Exception:
                        PROBS[form_key][p_key] = new_val
                    continue

                if 0.0 <= v <= 1.0:
                    new_v = st.slider(p_key, 0.0, 1.0, v, 0.01, key=control_key)
                    PROBS[form_key][p_key] = float(new_v)
                else:
                    # numeric threshold or amount
                    new_v = st.number_input(p_key, value=v, key=control_key)
                    PROBS[form_key][p_key] = float(new_v)

preview_area = st.empty()


def generate_batch(y: int, n: int, do_w2: bool, do_nec: bool, do_int: bool, do_misc: bool, do_b: bool, do_k: bool, do_div: bool, do_r: bool, do_sa: bool, do_ssa: bool, do_rrb: bool, do_rrb_r: bool, do_c: bool, do_sched_1: bool, do_sched_2: bool, do_sched_3: bool, do_sched_a: bool, do_sched_b: bool, do_sched_c: bool, do_sched_d: bool, do_sched_e: bool, do_sched_eic: bool, do_sched_f: bool, do_sched_r: bool, do_sched_se: bool, do_sched_8812: bool, apply_misc_state: bool, strict: bool, randomize: bool, prefer_investors: bool=False, prefer_business: bool=False, prefer_landlords: bool=False, dynamic_selected: List[str]=None):
    w2s = []
    necs = []
    ints = []
    miscs = []
    bs = []
    ks = []
    divs = []
    rs = []
    sas = []
    ssas = []
    rrb_list = []
    rrb_r_list = []
    cs = []
    sched_1_list = []
    sched_2_list = []
    sched_3_list = []
    sched_a_list = []
    sched_b_list = []
    sched_c_list = []
    sched_d_list = []
    sched_e_list = []
    sched_eic_list = []
    sched_f_list = []
    sched_r_list = []
    sched_se_list = []
    sched_8812_list = []
    w4_list = []
    w4p_list = []
    w7_list = []
    form_1040_list = []
    form_1040_nr_list = []
    form_1040_x_list = []
    form_1040_es_list = []
    form_8949_list = []
    form_6251_list = []
    form_4952_list = []
    form_2439_list = []
    form_8615_list = []
    form_2441_list = []
    form_8862_list = []
    form_8839_list = []
    form_8867_list = []
    form_972_list = []
    # dynamic forms (discovered from generators/form_*.py)
    dynamic_form_modules = []
    dynamic_forms_output = {}
    try:
        gen_dir = os.path.join(os.path.dirname(__file__), 'generators')
        for fn in os.listdir(gen_dir):
            if fn.startswith('form_') and fn.endswith('.py'):
                mod_name = fn[:-3]
                # Skip ones that are explicitly imported/handled above
                if mod_name in ('form_1040', 'form_1040_nr', 'form_1040_x', 'form_1040_es', 'form_8949', 'form_6251', 'form_4952', 'form_2439', 'form_8615', 'form_2441', 'form_8862', 'form_8839', 'form_8867', 'form_972'):
                    continue
                # if dynamic_selected provided, only include selected modules
                if dynamic_selected is not None:
                    # dynamic_selected contains labels; map to module name
                    sel_mods = set(_dynamic_module_map.get(lbl) for lbl in dynamic_selected if lbl in _dynamic_module_map)
                    if mod_name not in sel_mods:
                        continue
                try:
                    m = importlib.import_module(f'generators.{mod_name}')
                    # ensure it has compute_ and serialize_ functions
                    computef = None
                    serializef = None
                    for name, obj in inspect.getmembers(m):
                        if name.startswith('compute_') and inspect.isfunction(obj):
                            computef = obj
                        if name.startswith('serialize_') and inspect.isfunction(obj):
                            serializef = obj
                    if computef and serializef:
                        dynamic_form_modules.append((mod_name, m, computef, serializef))
                        dynamic_forms_output[mod_name] = []
                except Exception:
                    # ignore modules that fail to import
                    pass
    except Exception:
        dynamic_form_modules = []

    for _ in range(n):
        recipient = fake_name()
        recipient_tin = fake_ssn()

        if randomize:
            payer_name, payer_tin = generate_random_payer()
        else:
            payer_name, payer_tin = ("Acme Testing Inc.", fake_ein())

        if do_w2:
            gross = random.randint(20000, 250000)
            elected = min(ELECTIVE_DEFERRAL_LIMIT_BY_YEAR.get(y, list(ELECTIVE_DEFERRAL_LIMIT_BY_YEAR.values())[-1]),
                          gross * random.uniform(0.01, 0.15)) if random.random() < 0.7 else 0
            dep = random.uniform(0, 5000) if random.random() < 0.1 else 0
            hsa = random.uniform(100, 2000) if random.random() < 0.15 else 0
            health = random.uniform(2000, 15000) if random.random() < 0.6 else 0
            tips = random.uniform(500, 20000) if random.random() < 0.05 else 0
            allocated = random.uniform(0, tips * 0.4) if tips > 0 and random.random() < 0.3 else 0
            nonq = random.uniform(1000, 10000) if random.random() < 0.02 else 0
            state = random.choice(ALL_STATES)
            if strict:
                elected, dep, hsa, health, nonq = enforce_strict_limits(y, gross, elected, dep, hsa, health, nonq)
            w = compute_w2(y, gross, elected, dep, hsa, health, tips, allocated, nonq, state, payer_name, payer_tin)
            w.employee_name = recipient
            w.ssn = recipient_tin
            w2s.append(w)

        if do_nec:
            nrec = compute_nec(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=True)
            necs.append(nrec)

        if do_int:
            profile = random.choices(["bank", "broker", "treasury"], weights=[0.7, 0.2, 0.1], k=1)[0]
            # Set investor_mode if UI requests preference or if other investor forms are being generated
            investor_mode_flag = prefer_investors or do_b or do_div
            irec = compute_1099_int(y, payer_name, payer_tin, recipient, recipient_tin,
                                    interest_profile=profile,
                                    early_withdrawal_prob=0.03,
                                    treasury_prob=_treasury_prob,
                                    backup_wh_prob=_backup_wh_prob,
                                    foreign_tax_prob=_foreign_tax_prob,
                                    tax_exempt_prob=_tax_exempt_prob,
                                    private_activity_prob=0.02,
                                    investor_mode=investor_mode_flag,
                                    allow_state=True)
            ints.append(irec)
        if do_misc:
            mrec = compute_1099_misc(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            miscs.append(mrec)
        if do_b:
            brec = compute_1099_b(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            bs.append(brec)
        if do_k:
            krec = compute_1099_k(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            ks.append(krec)
        if do_div:
            drec = compute_1099_div(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            divs.append(drec)
        if do_r:
            rrec = compute_1099_r(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            rs.append(rrec)
        if do_sa:
            sarec = compute_1099_sa(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            sas.append(sarec)
        if do_ssa:
            ssarec = compute_ssa(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            ssas.append(ssarec)
        if do_rrb:
            rrbrec = compute_rrb(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            rrb_list.append(rrbrec)
        if do_rrb_r:
            rrb_r_rec = compute_rrb_r(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            rrb_r_list.append(rrb_r_rec)
        if do_c:
            crec = compute_1099_c(y, payer_name, payer_tin, recipient, recipient_tin, allow_state=apply_misc_state)
            cs.append(crec)

        # W-4 / W-4P / W-7 generation (employee-side forms)
        if gen_w4 and 'do_w4' not in locals():
            # older callers won't pass explicit do_w4; rely on outer flag
            pass
        if gen_w4 and do_w2:  # produce a W-4 tied to employees when W-2 is generated
            w4rec = generate_w4()
            w4rec.ssn = recipient_tin
            w4rec.first_name = recipient.split()[0]
            w4rec.last_name = recipient.split()[-1]
            w4_list.append(w4rec)
        if gen_w4p:
            w4prec = generate_w4p()
            w4prec.ssn = recipient_tin
            w4p_list.append(w4prec)
        if gen_w7:
            w7rec = generate_w7(y)
            w7_list.append(w7rec)

        # Schedule generation
        context = {
            "w2s": w2s,
            "1099_nec": necs,
            "1099_b": bs,
            "sched_c_list": sched_c_list,
            "sched_se": sched_se_list[-1] if sched_se_list else None,
            "1099_divs": divs,
            # Include W-forms so schedule generators can reference withholding declarations
            "w4s": w4_list,
            "w4p_list": w4p_list,
            "w7_list": w7_list,
        }

        if do_sched_1:
            s1rec = compute_schedule_1(y, context, strict_mode, apply_misc_state)
            sched_1_list.append(s1rec)
        if do_sched_2:
            s2rec = compute_schedule_2(y, context, strict_mode, apply_misc_state)
            sched_2_list.append(s2rec)
        if do_sched_3:
            s3rec = compute_schedule_3(y, context, strict_mode, apply_misc_state)
            sched_3_list.append(s3rec)
        if do_sched_a:
            sarec = compute_schedule_a(y, context, strict_mode, apply_misc_state)
            sched_a_list.append(sarec)
        if do_sched_b:
            sbrec = compute_schedule_b(y, context, strict_mode, apply_misc_state)
            sched_b_list.append(sbrec)
        if do_sched_c:
            screc = compute_schedule_c(y, context, strict_mode, apply_misc_state)
            sched_c_list.append(screc)
        if do_sched_d:
            sdrec = compute_schedule_d(y, context, strict_mode, apply_misc_state)
            sched_d_list.append(sdrec)
        if do_sched_e:
            serec = compute_schedule_e(y, context, strict_mode, apply_misc_state)
            sched_e_list.append(serec)
        # generate any additional dynamic form modules discovered earlier
        for mod_name, mod, computef, serializef in dynamic_form_modules:
            try:
                rec = computef(y, context)
                dynamic_forms_output[mod_name].append(rec)
            except Exception:
                # skip if generation fails for a record
                pass
        # Investment / Family / AMT forms
        if gen_8949:
            f8949 = compute_8949(y, context)
            form_8949_list.append(f8949)
        if gen_6251:
            f6251 = compute_6251(y, context)
            form_6251_list.append(f6251)
        if gen_4952:
            f4952 = compute_4952(y, context)
            form_4952_list.append(f4952)
        if gen_2439:
            f2439 = compute_2439(y, context)
            form_2439_list.append(f2439)
        if gen_8615:
            f8615 = compute_8615(y, context)
            form_8615_list.append(f8615)
        if gen_2441:
            f2441 = compute_2441(y, context)
            form_2441_list.append(f2441)
        if gen_8862:
            f8862 = compute_8862(y, context)
            form_8862_list.append(f8862)
        if gen_8839:
            f8839 = compute_8839(y, context)
            form_8839_list.append(f8839)
        if gen_8867:
            f8867 = compute_8867(y, context)
            form_8867_list.append(f8867)
        if gen_972:
            f972 = compute_972(y, context)
            form_972_list.append(f972)
        if do_sched_8812:
            s8812 = compute_schedule_8812(y, context)
            sched_8812_list.append(s8812)
        if do_sched_eic:
            seic_rec = compute_schedule_eic(y, context, strict_mode, apply_misc_state)
            sched_eic_list.append(seic_rec)
        if do_sched_f:
            sfrec = compute_schedule_f(y, context, strict_mode, apply_misc_state)
            sched_f_list.append(sfrec)
        if do_sched_r:
            srrec = compute_schedule_r(y, context, strict_mode, apply_misc_state)
            sched_r_list.append(srrec)
        if do_sched_se:
            sserec = compute_schedule_se(y, context, strict_mode, apply_misc_state)
            sched_se_list.append(sserec)

        # After schedules computed, optionally compute Form 1040-series for this growing context
        if gen_1040:
            rec1040 = compute_1040(y, context)
            form_1040_list.append(rec1040)
        if gen_1040_nr:
            rec1040nr = compute_1040_nr(y, context)
            form_1040_nr_list.append(rec1040nr)
        if gen_1040_es:
            rec1040es = compute_1040_es(y, context)
            form_1040_es_list.append(rec1040es)
        if gen_1040_x:
            # create an amended version by nudging other_income and recomputing
            amended_ctx = dict(context)
            amended_ctx['other_income'] = (amended_ctx.get('other_income', 0.0) or 0.0) + random.uniform(100.0, 5000.0)
            amended = compute_1040(y, amended_ctx)
            rec_x = compute_1040_x(y, {'original_1040': compute_1040(y, context), 'amended_1040': amended, 'amend_reason': 'UI-generated amendment'})
            form_1040_x_list.append(rec_x)

    # append dynamic forms output as final element (dict mapping module->list)
    return w2s, necs, ints, miscs, bs, ks, divs, rs, sas, ssas, rrb_list, rrb_r_list, cs, sched_1_list, sched_2_list, sched_3_list, sched_a_list, sched_b_list, sched_c_list, sched_d_list, sched_e_list, sched_eic_list, sched_f_list, sched_r_list, sched_se_list, sched_8812_list, w4_list, w4p_list, w7_list, form_1040_list, form_1040_nr_list, form_1040_x_list, form_1040_es_list, form_8949_list, form_6251_list, form_4952_list, form_2439_list, form_8615_list, form_2441_list, form_8862_list, form_8839_list, form_8867_list, form_972_list, dynamic_forms_output


def generate_records(year: int, n: int, strict_mode: bool = False):
    """Compatibility wrapper used by smoke tests: return only W-2 records.

    Calls `generate_batch` with conservative defaults and returns the W-2 list.
    """
    # Call generate_batch with only W-2 enabled; keep other features off
    result = generate_batch(
        year,
        n,
        True,   # do_w2
        False,  # do_nec
        False,  # do_int
        False,  # do_misc
        False,  # do_b
        False,  # do_k
        False,  # do_div
        False,  # do_r
        False,  # do_sa
        False,  # do_ssa
        False,  # do_rrb
        False,  # do_rrb_r
        False,  # do_c
        False,  # do_sched_1
        False,  # do_sched_2
        False,  # do_sched_3
        False,  # do_sched_a
        False,  # do_sched_b
        False,  # do_sched_c
        False,  # do_sched_d
        False,  # do_sched_e
        False,  # do_sched_eic
        False,  # do_sched_f
        False,  # do_sched_r
        False,  # do_sched_se
        False,  # do_sched_8812
        False,  # apply_misc_state
        strict_mode,  # strict
        False,  # randomize
        prefer_investors=False,
        prefer_business=False,
        prefer_landlords=False,
    )
    # generate_batch returns a large tuple; the first element is the w2 list
    w2s = result[0] if result else []
    return w2s


if st.button("Generate"):
    result = generate_batch(year, count, gen_w2, gen_nec, gen_int, gen_misc, gen_b, gen_k, gen_div, gen_r, gen_sa, gen_ssa, gen_rrb, gen_rrb_r, gen_c, gen_sched_1, gen_sched_2, gen_sched_3, gen_sched_a, gen_sched_b, gen_sched_c, gen_sched_d, gen_sched_e, gen_sched_eic, gen_sched_f, gen_sched_r, gen_sched_se, gen_sched_8812, apply_misc_state, strict_mode, randomize_payer, prefer_investors, prefer_business, prefer_landlords, dynamic_selected=selected_dynamic_forms)
    (w2_list, nec_list, int_list, misc_list, b_list, k_list, div_list, r_list, sa_list, ssa_list, rrb_list, rrb_r_list, c_list, sched_1_list, sched_2_list, sched_3_list, sched_a_list, sched_b_list, sched_c_list, sched_d_list, sched_e_list, sched_eic_list, sched_f_list, sched_r_list, sched_se_list, sched_8812_list, w4_list, w4p_list, w7_list, form_1040_list, form_1040_nr_list, form_1040_x_list, form_1040_es_list, form_8949_list, form_6251_list, form_4952_list, form_2439_list, form_8615_list, form_2441_list, form_8862_list, form_8839_list, form_8867_list, form_972_list, dynamic_forms) = result

    # Previews
    preview_records = []
    if w2_list:
        preview_records.append(("W-2", serialize_w2(w2_list[0])))
    if nec_list:
        preview_records.append(("1099-NEC", serialize_nec(nec_list[0])))
    if int_list:
        preview_records.append(("1099-INT", serialize_int(int_list[0])))
    if misc_list:
        preview_records.append(("1099-MISC", serialize_misc(misc_list[0])))
    if b_list:
        preview_records.append(("1099-B", serialize_b(b_list[0])))
    if k_list:
        preview_records.append(("1099-K", serialize_k(k_list[0])))
    if div_list:
        preview_records.append(("1099-DIV", serialize_div(div_list[0])))
    if r_list:
        preview_records.append(("1099-R", serialize_r(r_list[0])))
    if sa_list:
        preview_records.append(("1099-SA", serialize_sa(sa_list[0])))
    if ssa_list:
        preview_records.append(("SSA-1099", serialize_ssa(ssa_list[0])))
    if rrb_list:
        preview_records.append(("RRB-1099", serialize_rrb(rrb_list[0])))
    if rrb_r_list:
        preview_records.append(("RRB-1099-R", serialize_rrb_r(rrb_r_list[0])))
    if c_list:
        preview_records.append(("1099-C", serialize_c(c_list[0])))
    if sched_1_list:
        preview_records.append(("Schedule 1", serialize_schedule_1(sched_1_list[0])))
    if sched_2_list:
        preview_records.append(("Schedule 2", serialize_schedule_2(sched_2_list[0])))
    if sched_3_list:
        preview_records.append(("Schedule 3", serialize_schedule_3(sched_3_list[0])))
    if sched_a_list:
        preview_records.append(("Schedule A", serialize_schedule_a(sched_a_list[0])))
    if sched_b_list:
        preview_records.append(("Schedule B", serialize_schedule_b(sched_b_list[0])))
    if sched_c_list:
        preview_records.append(("Schedule C", serialize_schedule_c(sched_c_list[0])))
    if sched_d_list:
        preview_records.append(("Schedule D", serialize_schedule_d(sched_d_list[0])))
    if sched_e_list:
        preview_records.append(("Schedule E", serialize_schedule_e(sched_e_list[0])))
    if sched_eic_list:
        preview_records.append(("Schedule EIC", serialize_schedule_eic(sched_eic_list[0])))
    if sched_f_list:
        preview_records.append(("Schedule F", serialize_schedule_f(sched_f_list[0])))
    if sched_r_list:
        preview_records.append(("Schedule R", serialize_schedule_r(sched_r_list[0])))
    if sched_se_list:
        preview_records.append(("Schedule SE", serialize_schedule_se(sched_se_list[0])))
    if sched_8812_list:
        preview_records.append(("Schedule 8812", serialize_schedule_8812(sched_8812_list[0])))
    if form_8949_list:
        preview_records.append(("Form 8949", serialize_8949(form_8949_list[0])))
    if form_6251_list:
        preview_records.append(("Form 6251", serialize_6251(form_6251_list[0])))
    if form_4952_list:
        preview_records.append(("Form 4952", serialize_4952(form_4952_list[0])))
    if form_2439_list:
        preview_records.append(("Form 2439", serialize_2439(form_2439_list[0])))
    if form_8615_list:
        preview_records.append(("Form 8615", serialize_8615(form_8615_list[0])))
    if form_2441_list:
        preview_records.append(("Form 2441", serialize_2441(form_2441_list[0])))
    if form_8862_list:
        preview_records.append(("Form 8862", serialize_8862(form_8862_list[0])))
    if form_8839_list:
        preview_records.append(("Form 8839", serialize_8839(form_8839_list[0])))
    if form_8867_list:
        preview_records.append(("Form 8867", serialize_8867(form_8867_list[0])))
    if form_972_list:
        preview_records.append(("Form 972", serialize_972(form_972_list[0])))
    if w4_list:
        preview_records.append(("W-4", serialize_w4(w4_list[0])))
    if w4p_list:
        preview_records.append(("W-4P", serialize_w4p(w4p_list[0])))
    if w7_list:
        preview_records.append(("W-7", serialize_w7(w7_list[0])))
    if form_1040_list:
        preview_records.append(("Form 1040", serialize_1040(form_1040_list[0])))
    if form_1040_nr_list:
        preview_records.append(("Form 1040-NR", serialize_1040_nr(form_1040_nr_list[0])))
    if form_1040_x_list:
        preview_records.append(("Form 1040-X", serialize_1040_x(form_1040_x_list[0])))
    if form_1040_es_list:
        preview_records.append(("Form 1040-ES", serialize_1040_es(form_1040_es_list[0])))

    if preview_records:
        preview_area.write("### Preview (first generated record)")
        cols = st.columns(len(preview_records))
        for col, (title, rec) in zip(cols, preview_records):
            with col:
                st.write(title)
                st.dataframe(pd.DataFrame([rec]))

    # Preview for dynamically discovered forms
    if dynamic_forms:
        for mod_name, recs in dynamic_forms.items():
            if not recs:
                continue
            try:
                mod = importlib.import_module(f'generators.{mod_name}')
                ser = None
                for name, obj in inspect.getmembers(mod):
                    if name.startswith('serialize_') and inspect.isfunction(obj):
                        ser = obj
                        break
                if ser:
                    preview_area.write(f"### Preview ({mod_name})")
                    st.dataframe(pd.DataFrame([ser(recs[0])]))
            except Exception:
                # ignore preview errors
                pass
        # Offer a single sample ZIP containing one sample CSV for each dynamic form
        try:
            sample_zip = io.BytesIO()
            with zipfile.ZipFile(sample_zip, "w", zipfile.ZIP_DEFLATED) as z:
                for mod_name, recs in dynamic_forms.items():
                    if not recs:
                        continue
                    try:
                        mod = importlib.import_module(f'generators.{mod_name}')
                        ser = None
                        for name, obj in inspect.getmembers(mod):
                            if name.startswith('serialize_') and inspect.isfunction(obj):
                                ser = obj
                                break
                        if not ser:
                            continue
                        row = ser(recs[0])
                        csv_s = io.StringIO()
                        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                        writer.writeheader()
                        writer.writerow(row)
                        z.writestr(f"{mod_name}_sample.csv", csv_s.getvalue())
                    except Exception:
                        # ignore individual module errors
                        pass
            sample_zip.seek(0)
            if sample_zip.getvalue():
                preview_area.download_button("Download dynamic forms sample ZIP", data=sample_zip.getvalue(), file_name=f"dynamic_forms_sample_{year}.zip", mime="application/zip")
        except Exception:
            # ignore sample ZIP creation errors so UI still works
            pass
        # Also provide a per-module sample ZIP (one ZIP per dynamic module)
        try:
            for mod_name, recs in dynamic_forms.items():
                if not recs:
                    continue
                try:
                    mod = importlib.import_module(f'generators.{mod_name}')
                    ser = None
                    for name, obj in inspect.getmembers(mod):
                        if name.startswith('serialize_') and inspect.isfunction(obj):
                            ser = obj
                            break
                    if not ser:
                        continue

                    mod_zip = io.BytesIO()
                    with zipfile.ZipFile(mod_zip, "w", zipfile.ZIP_DEFLATED) as mz:
                        # include up to first 10 records per-module to keep sample small
                        for i, rec in enumerate(recs[:10]):
                            try:
                                row = ser(rec)
                                csv_s = io.StringIO()
                                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                                writer.writeheader()
                                writer.writerow(row)
                                mz.writestr(f"{mod_name}_record_{i+1}.csv", csv_s.getvalue())
                            except Exception:
                                pass
                    mod_zip.seek(0)
                    if mod_zip.getvalue():
                        preview_area.download_button(f"Download {mod_name} sample ZIP", data=mod_zip.getvalue(), file_name=f"{mod_name}_sample_{year}.zip", mime="application/zip", key=f"sample_zip_{mod_name}")
                except Exception:
                    # ignore per-module packaging errors
                    pass
        except Exception:
            pass

    # Build zip
    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", zipfile.ZIP_DEFLATED) as zf:
        if pair_in_folders:
            total = max(len(w2_list), len(nec_list), len(int_list))
            for i in range(total):
                folder = f"record_{i+1:03d}/"
                if i < len(w2_list):
                    row = serialize_w2(w2_list[i])
                    csv_s = io.StringIO()
                    writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                    writer.writeheader()
                    writer.writerow(row)
                    zf.writestr(folder + "w2.csv", csv_s.getvalue())
                if i < len(nec_list):
                    row = serialize_nec(nec_list[i])
                    csv_s = io.StringIO()
                    writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                    writer.writeheader()
                    writer.writerow(row)
                    zf.writestr(folder + "1099-NEC.csv", csv_s.getvalue())
                if i < len(int_list):
                    row = serialize_int(int_list[i])
                    csv_s = io.StringIO()
                    writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                    writer.writeheader()
                    writer.writerow(row)
                    zf.writestr(folder + "1099-INT.csv", csv_s.getvalue())
                if i < len(misc_list):
                    row = serialize_misc(misc_list[i])
                    csv_s = io.StringIO()
                    writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                    writer.writeheader()
                    writer.writerow(row)
                    zf.writestr(folder + "1099-MISC.csv", csv_s.getvalue())
                    if i < len(b_list):
                        row = serialize_b(b_list[i])
                        csv_s = io.StringIO()
                        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                        writer.writeheader()
                        writer.writerow(row)
                        zf.writestr(folder + "1099-B.csv", csv_s.getvalue())
                    if i < len(k_list):
                        row = serialize_k(k_list[i])
                        csv_s = io.StringIO()
                        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                        writer.writeheader()
                        writer.writerow(row)
                        zf.writestr(folder + "1099-K.csv", csv_s.getvalue())
                        if i < len(div_list):
                            row = serialize_div(div_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "1099-DIV.csv", csv_s.getvalue())
                        if i < len(r_list):
                            row = serialize_r(r_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "1099-R.csv", csv_s.getvalue())
                        if i < len(sa_list):
                            row = serialize_sa(sa_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "1099-SA.csv", csv_s.getvalue())
                        if i < len(ssa_list):
                            row = serialize_ssa(ssa_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "SSA-1099.csv", csv_s.getvalue())
                        if i < len(rrb_list):
                            row = serialize_rrb(rrb_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "RRB-1099.csv", csv_s.getvalue())
                        if i < len(rrb_r_list):
                            row = serialize_rrb_r(rrb_r_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "RRB-1099-R.csv", csv_s.getvalue())
                        if i < len(c_list):
                            row = serialize_c(c_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "1099-C.csv", csv_s.getvalue())
                        if i < len(sched_1_list):
                            row = serialize_schedule_1(sched_1_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-1.csv", csv_s.getvalue())
            # Form 1040-series files will be written after the per-record CSVs
                        if i < len(sched_2_list):
                            row = serialize_schedule_2(sched_2_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-2.csv", csv_s.getvalue())
                        if i < len(sched_3_list):
                            row = serialize_schedule_3(sched_3_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-3.csv", csv_s.getvalue())
                        if i < len(sched_a_list):
                            row = serialize_schedule_a(sched_a_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-A.csv", csv_s.getvalue())
                        if i < len(sched_b_list):
                            row = serialize_schedule_b(sched_b_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-B.csv", csv_s.getvalue())
                        if i < len(sched_c_list):
                            row = serialize_schedule_c(sched_c_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-C.csv", csv_s.getvalue())
                        if i < len(sched_d_list):
                            row = serialize_schedule_d(sched_d_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-D.csv", csv_s.getvalue())
                        if i < len(sched_e_list):
                            row = serialize_schedule_e(sched_e_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-E.csv", csv_s.getvalue())
                        if i < len(sched_eic_list):
                            row = serialize_schedule_eic(sched_eic_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-EIC.csv", csv_s.getvalue())
                        if i < len(sched_f_list):
                            row = serialize_schedule_f(sched_f_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-F.csv", csv_s.getvalue())
                        if i < len(sched_r_list):
                            row = serialize_schedule_r(sched_r_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-R.csv", csv_s.getvalue())
                        if i < len(sched_se_list):
                            row = serialize_schedule_se(sched_se_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-SE.csv", csv_s.getvalue())
                        if i < len(sched_8812_list):
                            row = serialize_schedule_8812(sched_8812_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Schedule-8812.csv", csv_s.getvalue())
                        if i < len(form_8949_list):
                            row = serialize_8949(form_8949_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-8949.csv", csv_s.getvalue())
                        if i < len(form_6251_list):
                            row = serialize_6251(form_6251_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-6251.csv", csv_s.getvalue())
                        if i < len(form_4952_list):
                            row = serialize_4952(form_4952_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-4952.csv", csv_s.getvalue())
                        if i < len(form_2439_list):
                            row = serialize_2439(form_2439_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-2439.csv", csv_s.getvalue())
                        if i < len(form_8615_list):
                            row = serialize_8615(form_8615_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-8615.csv", csv_s.getvalue())
                        if i < len(form_2441_list):
                            row = serialize_2441(form_2441_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-2441.csv", csv_s.getvalue())
                        if i < len(form_8862_list):
                            row = serialize_8862(form_8862_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-8862.csv", csv_s.getvalue())
                        if i < len(form_8839_list):
                            row = serialize_8839(form_8839_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-8839.csv", csv_s.getvalue())
                        if i < len(form_8867_list):
                            row = serialize_8867(form_8867_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-8867.csv", csv_s.getvalue())
                        if i < len(form_972_list):
                            row = serialize_972(form_972_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "Form-972.csv", csv_s.getvalue())
                        # include any dynamic form modules discovered earlier into the per-record folder
                        if dynamic_forms:
                            for dyn_mod, recs in dynamic_forms.items():
                                try:
                                    if i < len(recs):
                                        mod = importlib.import_module(f'generators.{dyn_mod}')
                                        ser = None
                                        for name, obj in inspect.getmembers(mod):
                                            if name.startswith('serialize_') and inspect.isfunction(obj):
                                                ser = obj
                                                break
                                        if ser:
                                            row = ser(recs[i])
                                            csv_s = io.StringIO()
                                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                                            writer.writeheader()
                                            writer.writerow(row)
                                            # use readable filename based on module name
                                            fname = f"{dyn_mod}_record_{i+1}.csv"
                                            zf.writestr(folder + fname, csv_s.getvalue())
                                except Exception:
                                    # ignore dynamic form write errors
                                    pass
                        if i < len(w4_list):
                            row = serialize_w4(w4_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "W-4.csv", csv_s.getvalue())
                        if i < len(w4p_list):
                            row = serialize_w4p(w4p_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "W-4P.csv", csv_s.getvalue())
                        if i < len(w7_list):
                            row = serialize_w7(w7_list[i])
                            csv_s = io.StringIO()
                            writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                            writer.writeheader()
                            writer.writerow(row)
                            zf.writestr(folder + "W-7.csv", csv_s.getvalue())
            for i, w in enumerate(w2_list):
                row = serialize_w2(w)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"w2_record_{i+1}.csv", csv_s.getvalue())
            for i, n in enumerate(nec_list):
                row = serialize_nec(n)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"nec_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(int_list):
                row = serialize_int(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"int_record_{i+1}.csv", csv_s.getvalue())
            for i, m in enumerate(misc_list):
                row = serialize_misc(m)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"misc_record_{i+1}.csv", csv_s.getvalue())
            for i, b in enumerate(b_list):
                row = serialize_b(b)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"b_record_{i+1}.csv", csv_s.getvalue())
            for i, k in enumerate(k_list):
                row = serialize_k(k)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"k_record_{i+1}.csv", csv_s.getvalue())
            for i, d in enumerate(div_list):
                row = serialize_div(d)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"div_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(r_list):
                row = serialize_r(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"r_record_{i+1}.csv", csv_s.getvalue())
            for i, s in enumerate(sa_list):
                row = serialize_sa(s)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sa_record_{i+1}.csv", csv_s.getvalue())
            for i, ss in enumerate(ssa_list):
                row = serialize_ssa(ss)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"ssa_record_{i+1}.csv", csv_s.getvalue())
            for i, rrb in enumerate(rrb_list):
                row = serialize_rrb(rrb)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"rrb_record_{i+1}.csv", csv_s.getvalue())
            for i, rrb_r in enumerate(rrb_r_list):
                row = serialize_rrb_r(rrb_r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"rrb_r_record_{i+1}.csv", csv_s.getvalue())
            for i, c in enumerate(c_list):
                row = serialize_c(c)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"c_record_{i+1}.csv", csv_s.getvalue())
            for i, s1 in enumerate(sched_1_list):
                row = serialize_schedule_1(s1)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_1_record_{i+1}.csv", csv_s.getvalue())
            for i, s2 in enumerate(sched_2_list):
                row = serialize_schedule_2(s2)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_2_record_{i+1}.csv", csv_s.getvalue())
            for i, s3 in enumerate(sched_3_list):
                row = serialize_schedule_3(s3)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_3_record_{i+1}.csv", csv_s.getvalue())
            for i, sa in enumerate(sched_a_list):
                row = serialize_schedule_a(sa)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_a_record_{i+1}.csv", csv_s.getvalue())
            for i, sb in enumerate(sched_b_list):
                row = serialize_schedule_b(sb)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_b_record_{i+1}.csv", csv_s.getvalue())
            for i, sc in enumerate(sched_c_list):
                row = serialize_schedule_c(sc)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_c_record_{i+1}.csv", csv_s.getvalue())
            for i, sd in enumerate(sched_d_list):
                row = serialize_schedule_d(sd)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_d_record_{i+1}.csv", csv_s.getvalue())
            for i, se in enumerate(sched_e_list):
                row = serialize_schedule_e(se)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_e_record_{i+1}.csv", csv_s.getvalue())
            for i, seic in enumerate(sched_eic_list):
                row = serialize_schedule_eic(seic)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_eic_record_{i+1}.csv", csv_s.getvalue())
            for i, sf in enumerate(sched_f_list):
                row = serialize_schedule_f(sf)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_f_record_{i+1}.csv", csv_s.getvalue())
            for i, sr in enumerate(sched_r_list):
                row = serialize_schedule_r(sr)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_r_record_{i+1}.csv", csv_s.getvalue())
            for i, sse in enumerate(sched_se_list):
                row = serialize_schedule_se(sse)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"sched_se_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_1040_list):
                row = serialize_1040(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_1040_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_8949_list):
                row = serialize_8949(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_8949_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_6251_list):
                row = serialize_6251(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_6251_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_4952_list):
                row = serialize_4952(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_4952_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_2439_list):
                row = serialize_2439(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_2439_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_8615_list):
                row = serialize_8615(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_8615_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_2441_list):
                row = serialize_2441(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_2441_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_8862_list):
                row = serialize_8862(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_8862_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_8839_list):
                row = serialize_8839(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_8839_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_8867_list):
                row = serialize_8867(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_8867_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_972_list):
                row = serialize_972(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_972_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_1040_nr_list):
                row = serialize_1040_nr(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_1040_nr_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_1040_x_list):
                row = serialize_1040_x(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_1040_x_record_{i+1}.csv", csv_s.getvalue())
            for i, r in enumerate(form_1040_es_list):
                row = serialize_1040_es(r)
                csv_s = io.StringIO()
                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                writer.writeheader()
                writer.writerow(row)
                zf.writestr(f"form_1040_es_record_{i+1}.csv", csv_s.getvalue())
            # write standalone CSVs for dynamically discovered forms
            if dynamic_forms:
                for dyn_mod, recs in dynamic_forms.items():
                    try:
                        mod = importlib.import_module(f'generators.{dyn_mod}')
                        ser = None
                        for name, obj in inspect.getmembers(mod):
                            if name.startswith('serialize_') and inspect.isfunction(obj):
                                ser = obj
                                break
                        if not ser:
                            continue
                        for i, rec in enumerate(recs):
                            try:
                                row = ser(rec)
                                csv_s = io.StringIO()
                                writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                                writer.writeheader()
                                writer.writerow(row)
                                zf.writestr(f"{dyn_mod}_record_{i+1}.csv", csv_s.getvalue())
                            except Exception:
                                pass
                    except Exception:
                        pass
    zip_buf.seek(0)

    # Offer downloads
    st.write("### Downloads")
    for i, w in enumerate(w2_list[:200]):
        row = serialize_w2(w)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download W-2 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"w2_record_{i+1}.csv", mime="text/csv", key=f"w2_{i}")
    for i, n in enumerate(nec_list[:200]):
        row = serialize_nec(n)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-NEC #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"nec_record_{i+1}.csv", mime="text/csv", key=f"nec_{i}")
    for i, r in enumerate(int_list[:200]):
        row = serialize_int(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-INT #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"int_record_{i+1}.csv", mime="text/csv", key=f"int_{i}")
    for i, m in enumerate(misc_list[:200]):
        row = serialize_misc(m)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-MISC #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"misc_record_{i+1}.csv", mime="text/csv", key=f"misc_{i}")
    for i, b in enumerate(b_list[:200]):
        row = serialize_b(b)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-B #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"b_record_{i+1}.csv", mime="text/csv", key=f"b_{i}")
    for i, k in enumerate(k_list[:200]):
        row = serialize_k(k)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-K #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"k_record_{i+1}.csv", mime="text/csv", key=f"k_{i}")
    for i, d in enumerate(div_list[:200]):
        row = serialize_div(d)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-DIV #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"div_record_{i+1}.csv", mime="text/csv", key=f"div_{i}")
    for i, r in enumerate(r_list[:200]):
        row = serialize_r(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-R #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"r_record_{i+1}.csv", mime="text/csv", key=f"r_{i}")
    for i, s in enumerate(sa_list[:200]):
        row = serialize_sa(s)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-SA #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sa_record_{i+1}.csv", mime="text/csv", key=f"sa_{i}")
    for i, ss in enumerate(ssa_list[:200]):
        row = serialize_ssa(ss)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download SSA-1099 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"ssa_record_{i+1}.csv", mime="text/csv", key=f"ssa_{i}")
    for i, rr in enumerate(rrb_list[:200]):
        row = serialize_rrb(rr)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download RRB-1099 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"rrb_record_{i+1}.csv", mime="text/csv", key=f"rrb_{i}")
    for i, rrr in enumerate(rrb_r_list[:200]):
        row = serialize_rrb_r(rrr)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download RRB-1099-R #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"rrb_r_record_{i+1}.csv", mime="text/csv", key=f"rrb_r_{i}")
    for i, c in enumerate(c_list[:200]):
        row = serialize_c(c)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download 1099-C #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"c_record_{i+1}.csv", mime="text/csv", key=f"c_{i}")
    for i, s1 in enumerate(sched_1_list[:200]):
        row = serialize_schedule_1(s1)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule 1 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_1_record_{i+1}.csv", mime="text/csv", key=f"sched_1_{i}")
    for i, s2 in enumerate(sched_2_list[:200]):
        row = serialize_schedule_2(s2)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule 2 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_2_record_{i+1}.csv", mime="text/csv", key=f"sched_2_{i}")
    for i, s3 in enumerate(sched_3_list[:200]):
        row = serialize_schedule_3(s3)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule 3 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_3_record_{i+1}.csv", mime="text/csv", key=f"sched_3_{i}")
    for i, sa in enumerate(sched_a_list[:200]):
        row = serialize_schedule_a(sa)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule A #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_a_record_{i+1}.csv", mime="text/csv", key=f"sched_a_{i}")
    for i, sb in enumerate(sched_b_list[:200]):
        row = serialize_schedule_b(sb)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule B #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_b_record_{i+1}.csv", mime="text/csv", key=f"sched_b_{i}")
    for i, sc in enumerate(sched_c_list[:200]):
        row = serialize_schedule_c(sc)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule C #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_c_record_{i+1}.csv", mime="text/csv", key=f"sched_c_{i}")
    for i, sd in enumerate(sched_d_list[:200]):
        row = serialize_schedule_d(sd)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule D #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_d_record_{i+1}.csv", mime="text/csv", key=f"sched_d_{i}")
    for i, se in enumerate(sched_e_list[:200]):
        row = serialize_schedule_e(se)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule E #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_e_record_{i+1}.csv", mime="text/csv", key=f"sched_e_{i}")
    for i, seic in enumerate(sched_eic_list[:200]):
        row = serialize_schedule_eic(seic)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule EIC #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_eic_record_{i+1}.csv", mime="text/csv", key=f"sched_eic_{i}")
    for i, sf in enumerate(sched_f_list[:200]):
        row = serialize_schedule_f(sf)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule F #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_f_record_{i+1}.csv", mime="text/csv", key=f"sched_f_{i}")
    for i, sr in enumerate(sched_r_list[:200]):
        row = serialize_schedule_r(sr)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule R #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_r_record_{i+1}.csv", mime="text/csv", key=f"sched_r_{i}")
    for i, sse in enumerate(sched_se_list[:200]):
        row = serialize_schedule_se(sse)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule SE #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_se_record_{i+1}.csv", mime="text/csv", key=f"sched_se_{i}")
    for i, w in enumerate(w4_list[:200]):
        row = serialize_w4(w)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download W-4 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"w4_record_{i+1}.csv", mime="text/csv", key=f"w4_{i}")
    for i, w in enumerate(w4p_list[:200]):
        row = serialize_w4p(w)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download W-4P #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"w4p_record_{i+1}.csv", mime="text/csv", key=f"w4p_{i}")
    for i, w in enumerate(w7_list[:200]):
        row = serialize_w7(w)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download W-7 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"w7_record_{i+1}.csv", mime="text/csv", key=f"w7_{i}")
    for i, r in enumerate(form_1040_list[:200]):
        row = serialize_1040(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 1040 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_1040_record_{i+1}.csv", mime="text/csv", key=f"form_1040_{i}")
    for i, r in enumerate(form_8949_list[:200]):
        row = serialize_8949(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 8949 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_8949_record_{i+1}.csv", mime="text/csv", key=f"form_8949_{i}")
    for i, r in enumerate(form_6251_list[:200]):
        row = serialize_6251(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 6251 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_6251_record_{i+1}.csv", mime="text/csv", key=f"form_6251_{i}")
    for i, r in enumerate(form_4952_list[:200]):
        row = serialize_4952(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 4952 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_4952_record_{i+1}.csv", mime="text/csv", key=f"form_4952_{i}")
    for i, r in enumerate(form_2439_list[:200]):
        row = serialize_2439(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 2439 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_2439_record_{i+1}.csv", mime="text/csv", key=f"form_2439_{i}")
    for i, r in enumerate(form_8615_list[:200]):
        row = serialize_8615(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 8615 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_8615_record_{i+1}.csv", mime="text/csv", key=f"form_8615_{i}")
    for i, r in enumerate(form_2441_list[:200]):
        row = serialize_2441(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 2441 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_2441_record_{i+1}.csv", mime="text/csv", key=f"form_2441_{i}")
    for i, r in enumerate(form_8862_list[:200]):
        row = serialize_8862(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 8862 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_8862_record_{i+1}.csv", mime="text/csv", key=f"form_8862_{i}")
    for i, r in enumerate(form_8839_list[:200]):
        row = serialize_8839(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 8839 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_8839_record_{i+1}.csv", mime="text/csv", key=f"form_8839_{i}")
    for i, r in enumerate(form_8867_list[:200]):
        row = serialize_8867(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 8867 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_8867_record_{i+1}.csv", mime="text/csv", key=f"form_8867_{i}")
    for i, r in enumerate(form_972_list[:200]):
        row = serialize_972(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 972 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_972_record_{i+1}.csv", mime="text/csv", key=f"form_972_{i}")
    for i, r in enumerate(form_1040_nr_list[:200]):
        row = serialize_1040_nr(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 1040-NR #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_1040_nr_record_{i+1}.csv", mime="text/csv", key=f"form_1040_nr_{i}")
    for i, r in enumerate(form_1040_x_list[:200]):
        row = serialize_1040_x(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 1040-X #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_1040_x_record_{i+1}.csv", mime="text/csv", key=f"form_1040_x_{i}")
    for i, r in enumerate(form_1040_es_list[:200]):
        row = serialize_1040_es(r)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Form 1040-ES #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"form_1040_es_record_{i+1}.csv", mime="text/csv", key=f"form_1040_es_{i}")
    for i, s8812 in enumerate(sched_8812_list[:200]):
        row = serialize_schedule_8812(s8812)
        csv_s = io.StringIO()
        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
        writer.writeheader()
        writer.writerow(row)
        st.download_button(f"Download Schedule 8812 #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"sched_8812_record_{i+1}.csv", mime="text/csv", key=f"sched_8812_{i}")

    # Download buttons for dynamically discovered forms
    if dynamic_forms:
        # build a reverse map module -> label for friendly names
        mod_to_label = {m: lbl for lbl, m in _dynamic_module_map.items()}
        for mod_name, recs in dynamic_forms.items():
            label = mod_to_label.get(mod_name, mod_name)
            for i, r in enumerate(recs[:200]):
                try:
                    mod = importlib.import_module(f'generators.{mod_name}')
                    ser = None
                    for name, obj in inspect.getmembers(mod):
                        if name.startswith('serialize_') and inspect.isfunction(obj):
                            ser = obj
                            break
                    if ser:
                        row = ser(r)
                        csv_s = io.StringIO()
                        writer = csv.DictWriter(csv_s, fieldnames=list(row.keys()))
                        writer.writeheader()
                        writer.writerow(row)
                        st.download_button(f"Download {label} #{i+1}", data=csv_s.getvalue().encode("utf-8"), file_name=f"{mod_name}_record_{i+1}.csv", mime="text/csv", key=f"{mod_name}_{i}")
                except Exception:
                    pass

    if zip_buf.getvalue():
        st.download_button("Download all as ZIP", data=zip_buf.getvalue(), file_name=f"generated_{year}_{count}.zip", mime="application/zip")

    # Summary
    st.write("### Summary")
    st.write(f"W-2 generated: {len(w2_list)} | 1099-NEC: {len(nec_list)} | 1099-INT: {len(int_list)} | 1099-MISC: {len(misc_list)} | 1099-B: {len(b_list)} | 1099-K: {len(k_list)} | 1099-DIV: {len(div_list)} | 1099-R: {len(r_list)} | 1099-SA: {len(sa_list)} | SSA-1099: {len(ssa_list)} | RRB-1099: {len(rrb_list)} | RRB-1099-R: {len(rrb_r_list)} | 1099-C: {len(c_list)}")
    st.write(f"Schedule 1: {len(sched_1_list)} | Schedule 2: {len(sched_2_list)} | Schedule 3: {len(sched_3_list)} | Schedule A: {len(sched_a_list)} | Schedule B: {len(sched_b_list)} | Schedule C: {len(sched_c_list)} | Schedule D: {len(sched_d_list)} | Schedule E: {len(sched_e_list)} | Schedule EIC: {len(sched_eic_list)} | Schedule F: {len(sched_f_list)} | Schedule R: {len(sched_r_list)} | Schedule SE: {len(sched_se_list)}")
    st.write(f"W-4: {len(w4_list)} | W-4P: {len(w4p_list)} | W-7: {len(w7_list)}")
    if int_list:
        st.write(f"1099-INT - backup withholding count: {sum(1 for r in int_list if getattr(r,'box4_fed_wh',0)>0)}")
        st.write(f"1099-INT - tax-exempt interest count: {sum(1 for r in int_list if getattr(r,'box8_tax_exempt_interest',0)>0)}")
    if misc_list:
        total_misc_taxable = sum(getattr(r, 'box15_state_income', 0.0) for r in misc_list)
        total_misc_state_tax = sum(getattr(r, 'box16_state_tax_withheld', 0.0) for r in misc_list)
        st.write(f"1099-MISC - total taxable (sum box15): {total_misc_taxable:.2f}")
        st.write(f"1099-MISC - total state tax withheld (sum box16): {total_misc_state_tax:.2f}")
    if b_list:
        total_b_proceeds = sum(getattr(r, 'box1d_proceeds', 0.0) for r in b_list)
        total_b_state_tax = sum(getattr(r, 'box10_state_tax_withheld', 0.0) for r in b_list)
        st.write(f"1099-B - total proceeds (sum box1d): {total_b_proceeds:.2f}")
        st.write(f"1099-B - total state tax withheld (sum box10): {total_b_state_tax:.2f}")
    # Simple AMT estimate for the first generated Form 1040 (if available)
    if form_1040_list:
        first_1040 = form_1040_list[0]
        amt_base = getattr(first_1040, 'amt_base', None) or getattr(first_1040, 'taxable_income', 0.0)
        try:
            amt_est = compute_amt_tax(float(amt_base or 0.0), year)
        except Exception:
            amt_est = 0.0
        if amt_est and amt_est > 0:
            st.write(f"Estimated AMT (simple calc): {amt_est:.2f}")
    if k_list:
        total_k_gross = sum(getattr(r, 'box1a_gross', 0.0) for r in k_list)
        total_k_state_tax = sum(getattr(r, 'box7_state_tax_withheld', 0.0) for r in k_list)
        st.write(f"1099-K - total gross (sum box1a): {total_k_gross:.2f}")
        st.write(f"1099-K - total state tax withheld (sum box7): {total_k_state_tax:.2f}")
