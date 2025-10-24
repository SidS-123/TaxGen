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
    'retirement_deferrals': 0.0,
    'dependent_care': 0.0,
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

pdf = PDFFormatter()
# layout-only: do not pass a template_path so exporter draws boxes and overlays values
out_path = pdf.export_w2_template(w2, profile, template_path=None, coords=None)
print(out_path)
