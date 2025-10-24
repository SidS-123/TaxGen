import os
import sys
from typing import Optional

import streamlit as st
import pandas as pd
import io

# Make sure `scripts` path is available for local imports (project layout)
REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
SCRIPTS_PATH = os.path.abspath(REPO_ROOT)
SCRIPTS_SFG_PATH = os.path.join(REPO_ROOT, "sfg")
for p in (SCRIPTS_PATH, SCRIPTS_SFG_PATH):
    if p not in sys.path:
        sys.path.insert(0, p)

# Try to import required modules; if optional modules are missing, we degrade gracefully
from sfg.generators.profile_generator import ProfileGenerator
from sfg.generators.transaction_generator import TransactionGenerator
from sfg.formatters.csv_formatter import CSVFormatter
from sfg.persistence.store import Store
from sfg.formatters.pdf_formatter import PDFFormatter as _PDFFormatter

try:
    from sfg.formatters.pdf_formatter import PDFFormatter
except Exception:
    PDFFormatter = None

try:
    from sfg.generators.w2_generator import W2Generator
except Exception:
    W2Generator = None

try:
    from sfg.generators.payroll_generator import PayrollGenerator
except Exception:
    PayrollGenerator = None

try:
    from sfg.utils.interlinker import Interlinker
except Exception:
    Interlinker = None

# Initialize lightweight store early so calibration can save/load coords
store = Store()
csv_formatter = CSVFormatter()
pdf_formatter = PDFFormatter() if PDFFormatter else None

st.set_page_config(page_title="Synthetic File Generator (SFG)", layout="wide")
st.title("💼 Synthetic File Generator (SFG)")
st.markdown("This demo generates small synthetic profiles and transaction sets for testing.")


# Sidebar controls
seed = st.sidebar.number_input("Seed (optional)", value=42, step=1)
num_tx = st.sidebar.slider("Approx transactions", 12, 3000, 3000)
start_balance = st.sidebar.number_input("Starting Bank Balance ($)", 100.0, 100000.0, 5000.0, 100.0)
include_w2 = st.sidebar.checkbox("Include W-2 Document", True)
output_format = st.sidebar.radio("Output Format", ["CSV", "PDF", "Both"])
use_w2_template = True
st.sidebar.markdown("Using canonical W-2 template (fixed)")
# We force the single canonical template; the app will use built-in coords unless a saved calibration exists in data/w2_coords.json
coords_store_path = os.path.join(store.base_dir, 'w2_coords.json')
import json
existing_coords = None
if os.path.exists(coords_store_path):
    try:
        with open(coords_store_path, 'r', encoding='utf8') as fh:
            existing_coords = json.load(fh)
    except Exception:
        existing_coords = None

# Ensure session coords are populated with saved calibration or our canonical defaults
if 'w2_coords' not in st.session_state:
    if existing_coords:
        st.session_state.w2_coords = existing_coords
    else:
        st.session_state.w2_coords = {
            'employer_id': {'x':70,'y':64,'align':'left','font_size':10},
            'employer_name': {'x':70,'y':92,'align':'left','font_size':12},
            'employee_name': {'x':70,'y':360,'align':'left','font_size':12},
            'ssn': {'x':120,'y':56,'align':'left','font_size':10},
            'wages': {'x':420,'y':92,'align':'right','font_size':10},
            'federal_income_tax_withheld': {'x':540,'y':92,'align':'right','font_size':10},
            'social_security_wages': {'x':420,'y':150,'align':'right','font_size':10},
            'social_security_tax_withheld': {'x':540,'y':150,'align':'right','font_size':10},
            'medicare_wages': {'x':420,'y':210,'align':'right','font_size':10},
            'medicare_tax_withheld': {'x':540,'y':210,'align':'right','font_size':10},
            'dependent_care': {'x':540,'y':270,'align':'right','font_size':10},
            'retirement_deferrals': {'x':420,'y':270,'align':'right','font_size':10},
            'state': {'x':70,'y':600,'align':'left','font_size':10},
            'state_tax_withheld': {'x':220,'y':600,'align':'right','font_size':10},
        }

st.info('Using canonical W-2 template and coordinates. To override, place a data/w2_coords.json file.')

import streamlit.components.v1 as components
import base64

# Simple W-2 coords uploader and Apply flow (drag/drop tuner removed)
with st.expander("W-2 Template Coords"):
    st.markdown(
        "Upload a coords JSON exported from the tuner or place a `data/w2_coords.json` file in the repository.\n\n" \
        "After uploading, click 'Apply & Generate sample W-2' to persist the coords and generate a downloadable sample PDF."
    )

    uploaded = st.file_uploader("Upload coords JSON", type=['json'])
    if uploaded is not None:
        try:
            import json as _json
            loaded = _json.load(uploaded)
            st.session_state.w2_coords = loaded
            st.success("Coords loaded into session. Click 'Apply & Generate sample W-2' to persist and generate a preview.")
        except Exception as e:
            st.error(f"Failed to load coords JSON: {e}")

    # Apply & Generate: persist coords and produce a sample W-2 PDF for quick verification
    if st.button('Apply & Generate sample W-2'):
        try:
            import json as _json
            save_path = os.path.join(store.base_dir, 'w2_coords.json')
            to_save = st.session_state.get('w2_coords') or {}
            with open(save_path, 'w', encoding='utf8') as fh:
                _json.dump(to_save, fh, indent=2)
            st.success(f"Saved coords to {save_path} — generating sample W-2 now...")

            # generate a quick sample W-2 using the coords and offer download
            from sfg.generators.profile_generator import ProfileGenerator
            pg = ProfileGenerator(seed=seed)
            profile = pg.generate()
            # prefer W2Generator if available
            try:
                from sfg.generators.w2_generator import W2Generator
                w2 = W2Generator().generate(profile)
            except Exception:
                # fallback: build a minimal w2 dict
                w2 = {'employee_name': profile.get('full_name', ''), 'ssn': profile.get('ssn', ''), 'wages': 0}

            if pdf_formatter:
                # choose default template path if present
                candidate = os.path.join(store.base_dir, 'w2_template.png')
                tpl_path = candidate if os.path.exists(candidate) else None
                w2_pdf_path = pdf_formatter.export_w2_template(w2, profile, template_path=tpl_path, coords=st.session_state.get('w2_coords'))
                try:
                    with open(w2_pdf_path, 'rb') as fh:
                        pdf_bytes = fh.read()
                    st.download_button(label='Download sample W-2 PDF', data=pdf_bytes, file_name=os.path.basename(w2_pdf_path), mime='application/pdf')
                    st.success('Sample W-2 generated — download above.')
                except Exception as e:
                    st.error(f'Failed to prepare download: {e}')
        except Exception as e:
            st.error(f"Failed to apply coords and generate sample: {e}")

    # Allow saving current session coords to file without generation
    if st.button('Save current coords to data/w2_coords.json'):
        try:
            import json as _json
            save_path = os.path.join(store.base_dir, 'w2_coords.json')
            with open(save_path, 'w', encoding='utf8') as fh:
                _json.dump(st.session_state.get('w2_coords', {}), fh, indent=2)
            st.success(f"Saved coords to {save_path}")
        except Exception as e:
            st.error(f"Failed to save coords: {e}")

    if st.button('Clear session coords'):
        st.session_state.w2_coords = None
        st.info('Session coords cleared. You can upload a new coords JSON or tune again.')

    st.markdown('Current session coords:')
    st.json(st.session_state.get('w2_coords'))

# Canonical template path (optional): if you bundle a template image at data/w2_template.png it will be used
tpl_path_default = os.path.join(store.base_dir, 'w2_template.png')
profile_generator = ProfileGenerator(seed=seed)
generate_btn = st.sidebar.button("🚀 Generate Synthetic Data")


def _generate_and_show():
    profile = profile_generator.generate()
    st.write("### Profile")
    st.json(profile.to_dict())

    tg = TransactionGenerator(profile=profile, rng_seed=seed)
    df = tg.generate_transactions(num_transactions=num_tx)

    st.write("### Transactions (sample)")
    st.dataframe(df.head(20))  # Show only sample in UI

    # Save CSV output
    out = csv_formatter.to_canonical_bank_csv(df, profile_id=getattr(profile, "ssn", "p1") or "p1", account_id="ACCT-1")
    st.success(f"Saved CSV to {out}")
    store.save_profile(profile.to_dict() if hasattr(profile, "to_dict") else profile)
    store.save_dataframe(df, "transactions.csv")

    # Optional W2 and PDF
    if include_w2 and W2Generator:
        # Generate payroll periods and aggregate into W-2
        if PayrollGenerator:
            pg = PayrollGenerator(seed=seed)
            periods = pg.generate_periods(profile, year=None, pay_frequency=getattr(profile, 'pay_frequency', 'biweekly'))
        else:
            periods = None

        w2 = W2Generator().generate(profile, payroll_periods=periods)
        st.write("W-2 (sample):")
        st.json(w2)
        if csv_formatter:
            _ = csv_formatter.to_w2_csv(w2, profile_id=getattr(profile, "ssn", "p1") or "p1")

        # Export W-2 PDF and provide download
        if pdf_formatter:
            if use_w2_template:
                # use canonical template if present, else tpl_path None (pdf_formatter will draw boxes)
                tpl_path = tpl_path_default if os.path.exists(tpl_path_default) else None
                # load coords from session or saved file (session already seeded earlier)
                coords = st.session_state.get('w2_coords')
                coords_file = os.path.join(store.base_dir, 'w2_coords.json')
                if not coords and os.path.exists(coords_file):
                    try:
                        with open(coords_file, 'r', encoding='utf8') as fh:
                            import json
                            coords = json.load(fh)
                    except Exception:
                        coords = None

                w2_pdf_path = pdf_formatter.export_w2_template(w2, profile.to_dict() if hasattr(profile, "to_dict") else profile, template_path=tpl_path, coords=coords)
            else:
                w2_pdf_path = pdf_formatter.export_w2(w2, profile.to_dict() if hasattr(profile, "to_dict") else profile)
            st.success(f"Generated W-2 PDF: {w2_pdf_path}")
            try:
                with open(w2_pdf_path, "rb") as fh:
                    pdf_bytes = fh.read()
                st.download_button(label="Download W-2 PDF", data=pdf_bytes, file_name=os.path.basename(w2_pdf_path), mime="application/pdf")
            except Exception as e:
                st.info(f"Could not prepare download: {e}")

    if pdf_formatter and output_format in ("PDF", "Both"):
        # Pass full DataFrame to PDF export so all transactions are included
        bank_pdf = pdf_formatter.export_statement(df, profile.to_dict() if hasattr(profile, "to_dict") else profile, "bank")
        st.success(f"Generated PDF: {bank_pdf}")
        try:
            with open(bank_pdf, "rb") as fh:
                bank_pdf_bytes = fh.read()
            st.download_button(label="Download Bank Statement PDF", data=bank_pdf_bytes, file_name=os.path.basename(bank_pdf), mime="application/pdf")
        except Exception as e:
            st.info(f"Could not prepare bank statement download: {e}")


if generate_btn:
    try:
        _generate_and_show()
    except Exception as e:
        st.error(f"Error while generating: {e}")
        raise


# Metadata viewer
st.markdown("---")
st.header("🗃️ Stored Metadata")
items = store.list_items()
if items:
    df_meta = pd.DataFrame(items)
    st.dataframe(df_meta)
else:
    st.info("No stored synthetic files yet.")
