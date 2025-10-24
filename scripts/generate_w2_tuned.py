from sfg.formatters.pdf_formatter import PDFFormatter

w2 = {
    'year': 2025,
    'employer_name': 'Roman-Blair',
    'employer_id': '95822412',
    'employee_name': 'Allison Hill',
    'ssn': '100-46-5636',
    'wages': 91154.18,
    'taxable_wages': 84646.38,
    'federal_income_tax_withheld': 13929.76,
    'social_security_wages': 91154.18,
    'social_security_tax_withheld': 5248.1,
    'medicare_wages': 91154.18,
    'medicare_tax_withheld': 1227.46,
    # omit retirement_deferrals & dependent_care from printed fields
    'state': 'OH',
    'state_tax_withheld': 0.0,
}

profile = {
    'full_name': 'Allison Hill',
    'ssn': '100-46-5636',
    'employer': 'Roman-Blair',
    'employer_id': '95822412',
    'state': 'OH',
}

# Provide tuned coords overriding session defaults: larger name, numeric alignment
coords = {
    'employee_name': {'x':70, 'y':360, 'align':'left', 'font_size':14},
    'ssn': {'x':120, 'y':56, 'align':'left', 'font_size':10},
    'wages': {'x':420, 'y':92, 'align':'right', 'font_size':11},
    'federal_income_tax_withheld': {'x':540, 'y':92, 'align':'right', 'font_size':11},
    'social_security_wages': {'x':420, 'y':150, 'align':'right', 'font_size':11},
    'social_security_tax_withheld': {'x':540, 'y':150, 'align':'right', 'font_size':11},
    'medicare_wages': {'x':420, 'y':210, 'align':'right', 'font_size':11},
    'medicare_tax_withheld': {'x':540, 'y':210, 'align':'right', 'font_size':11},
    'state': {'x':70, 'y':600, 'align':'left', 'font_size':10},
    'state_tax_withheld': {'x':220, 'y':600, 'align':'right', 'font_size':10},
}

pdf = PDFFormatter()
out_path = pdf.export_w2_template(w2, profile, template_path=None, coords=coords)
print('W-2 written to:', out_path)
# Attempt to open the file on Windows for inspection
import subprocess, os
try:
    subprocess.run(['start', out_path], shell=True, check=False)
except Exception:
    pass
