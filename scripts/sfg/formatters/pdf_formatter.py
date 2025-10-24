import os
from datetime import datetime
from typing import Any

from sfg.utils.accessor import get_field

try:
    from fpdf import FPDF
except Exception:
    FPDF = None


def _write_minimal_pdf(path: str, lines: list[str]):
    """Write a minimal, valid PDF containing the given lines of text.

    This is a tiny, hand-rolled PDF generator that uses the built-in Helvetica
    Type1 font. It produces a single page with the provided lines stacked.
    """
    # Build content stream
    content_lines = ["BT", "/F1 12 Tf", "72 720 Td"]
    y = 0
    for i, ln in enumerate(lines):
        # Escape parentheses
        safe = str(ln).replace('(', '\\(').replace(')', '\\)')
        content_lines.append(f"({safe}) Tj")
        if i < len(lines) - 1:
            content_lines.append("0 -14 Td")
    content_lines.append("ET")
    content = "\n".join(content_lines).encode('utf8')

    # PDF objects
    objs = []
    # 1: Catalog
    objs.append(b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n")
    # 2: Pages
    objs.append(b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n")
    # 3: Page
    objs.append(b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Resources << /Font << /F1 5 0 R >> >> /Contents 4 0 R >>\nendobj\n")
    # 4: Content stream
    objs.append(b"4 0 obj\n<< /Length %d >>\nstream\n" % len(content) + content + b"\nendstream\nendobj\n")
    # 5: Font
    objs.append(b"5 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n")

    # Compose file with xref
    with open(path, 'wb') as f:
        f.write(b"%PDF-1.4\n%\xE2\xE3\xCF\xD3\n")
        offsets = []
        for obj in objs:
            offsets.append(f.tell())
            f.write(obj)
        xref_pos = f.tell()
        f.write(b"xref\n0 %d\n" % (len(objs) + 1))
        f.write(b"0000000000 65535 f \n")
        for off in offsets:
            f.write(b"%010d 00000 n \n" % off)
        f.write(b"trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n" % (len(objs) + 1))
        f.write(b"%d\n%%%%EOF\n" % xref_pos)



class PDFFormatter:

    def export_w2_replica(self, w2: dict, profile: Any, out_path: str = None, coords: dict = None) -> str:
        """Generate a W-2 PDF that visually replicates the template, pasting values at the correct locations using reportlab."""
        try:
            from reportlab.pdfgen import canvas
            from reportlab.lib.pagesizes import letter
            from reportlab.lib.units import inch
            from reportlab.lib.colors import black
        except ImportError:
            raise RuntimeError("reportlab is required for export_w2_replica. Please install it with 'pip install reportlab'.")
        filename = out_path or f"w2_replica_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        path = os.path.join(self.out_dir, filename)

        c = canvas.Canvas(path, pagesize=letter)
        width, height = letter  # 612 x 792 points

        # Helper to format numeric values
        def fmt(v):
            try:
                if v is None or v == '':
                    return ''
                f = float(v)
                return f"{f:,.2f}"
            except Exception:
                return str(v)

        # Helper to format SSN as ###-##-####
        def fmt_ssn(s):
            if not s:
                return ''
            s = str(s)
            # Keep only digits
            digits = ''.join(ch for ch in s if ch.isdigit())
            if len(digits) == 9:
                return f"{digits[0:3]}-{digits[3:5]}-{digits[5:9]}"
            return s

        # Helper to draw text with alignment
        def put_text(x, y, text, font_name='Helvetica', size=12, bold=False, align='left'):
            if text is None:
                text = ''
            txt = str(text)
            font_key = font_name + ('-Bold' if bold else '')
            try:
                c.setFont(font_key, size)
            except Exception:
                c.setFont(font_name, size)

            if align == 'right':
                c.drawRightString(x, y, txt)
            elif align == 'center':
                tw = c.stringWidth(txt, font_key, size)
                c.drawString(x - tw / 2.0, y, txt)
            else:
                c.drawString(x, y, txt)

        # Draw header area
        c.setStrokeColor(black)
        c.setLineWidth(1)
        c.setFont('Helvetica-Bold', 14)
        c.drawCentredString(width / 2.0, height - 36, 'Wage and Tax Statement (W-2)')

        # Top boxes: Employer EIN/name left, SSN top-right
        # Employer EIN
        ein_x = 60
        ein_y = height - 80
        c.setFont('Helvetica-Bold', 10)
        c.drawString(ein_x, ein_y + 12, 'Employer ID (EIN):')
        put_text(ein_x + 120, ein_y + 12, get_field(w2, 'employer_id', get_field(profile, 'employer_id', '')), font_name='Courier', size=10, bold=False)

        # Employer name/address below EIN
        empname_x = ein_x
        empname_y = ein_y - 20
        c.setFont('Helvetica-Bold', 10)
        c.drawString(empname_x, empname_y + 12, 'Employer:')
        put_text(empname_x + 70, empname_y + 12, get_field(w2, 'employer_name', get_field(profile, 'employer', '')), font_name='Helvetica', size=11, bold=True)

        # SSN top-right (formatted)
        ssn_x = width - 72
        ssn_y = height - 68
        c.setFont('Helvetica-Bold', 10)
        c.drawString(ssn_x - 110, ssn_y + 12, 'SSN:')
        put_text(ssn_x, ssn_y + 12, fmt_ssn(get_field(w2, 'ssn', get_field(profile, 'ssn', ''))), font_name='Courier', size=11, bold=False, align='right')

        # State name under SSN (top-right) - not boxed
        state_name_x = ssn_x
        state_name_y = ssn_y - 18
        c.setFont('Helvetica', 9)
        state_val = get_field(w2, 'state', '')
        if state_val:
            put_text(state_name_x, state_name_y + 12, f"State: {state_val}", font_name='Helvetica', size=9, align='right')
        else:
            put_text(state_name_x, state_name_y + 12, "State:", font_name='Helvetica', size=9, align='right')

        # Employee name block under employer
        employee_x = ein_x
        employee_y = empname_y - 28
        c.setFont('Helvetica-Bold', 10)
        c.drawString(employee_x, employee_y + 12, 'Employee:')
        put_text(employee_x + 70, employee_y + 12, get_field(w2, 'employee_name', get_field(profile, 'full_name', '')), font_name='Helvetica', size=11)

        # Draw grid of numeric boxes (three rows x two columns)
        box_w = 240
        box_h = 48
        col1_x = 60
        col2_x = col1_x + box_w + 40
        grid_top = employee_y - 40

        labels = [
            (col1_x, grid_top, 'Wages', 'wages'),
            (col2_x, grid_top, 'Federal income tax withheld', 'federal_income_tax_withheld'),
            (col1_x, grid_top - (box_h + 12), 'Social security wages', 'social_security_wages'),
            (col2_x, grid_top - (box_h + 12), 'Social security tax withheld', 'social_security_tax_withheld'),
            (col1_x, grid_top - 2*(box_h + 12), 'Medicare wages and tips', 'medicare_wages'),
            (col2_x, grid_top - 2*(box_h + 12), 'Medicare tax withheld', 'medicare_tax_withheld'),
        ]

        c.setFont('Helvetica-Bold', 9)
        for x, y, title, field in labels:
            # draw box
            c.rect(x, y, box_w, box_h)
            # label
            c.drawString(x + 6, y + box_h - 14, title)
            # value - right align inside box
            val = fmt(get_field(w2, field, ''))
            put_text(x + box_w - 8, y + box_h - 28, val, font_name='Courier', size=10, align='right')

        # Additional small boxes on the right for dependent care, retirement deferrals
        add_x = col2_x + box_w + 30
        add_w = 180
        add_h = box_h * 2 + 12
        add_y = grid_top
        c.rect(add_x, add_y, add_w, add_h)
        c.setFont('Helvetica-Bold', 9)
        c.drawString(add_x + 6, add_y + add_h - 14, 'Additional Info')
        put_text(add_x + add_w - 8, add_y + add_h - 34, fmt(get_field(w2, 'dependent_care', '')), font_name='Courier', size=10, align='right')
        put_text(add_x + add_w - 8, add_y + add_h - 60, fmt(get_field(w2, 'retirement_deferrals', '')), font_name='Courier', size=10, align='right')

        # State tax withheld box: place below the Medicare box (right column) as its own boxed field
        # Position it a bit below the last row of numeric boxes
        state_box_w = box_w
        state_box_h = 44
        # align under right column (col2_x), with small gap
        state_box_x = col2_x
        state_box_y = grid_top - 3*(box_h + 12) - 12
        c.rect(state_box_x, state_box_y, state_box_w, state_box_h)
        c.setFont('Helvetica-Bold', 9)
        c.drawString(state_box_x + 6, state_box_y + state_box_h - 14, 'State tax withheld')
        put_text(state_box_x + state_box_w - 8, state_box_y + state_box_h - 32, fmt(get_field(w2, 'state_tax_withheld', 0)), font_name='Courier', size=10, align='right')

    # (Removed duplicate state label at bottom; only show State:XX in top-right)

        c.showPage()
        c.save()
        return path
    def __init__(self, out_dir: str = "outputs"):
        self.out_dir = out_dir
        os.makedirs(self.out_dir, exist_ok=True)

    def export_statement(self, df: Any, profile: Any, kind: str = "bank") -> str:
        """
        Create a realistic bank statement PDF with Chase logo, name/info at top, transactions at bottom.
        Falls back to text if FPDF is unavailable.
        """
        filename = f"{kind}_statement_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        path = os.path.join(self.out_dir, filename)

        full_name = get_field(profile, "full_name", "Profile")
        address = get_field(profile, "address", "")
        account_id = get_field(profile, "account_id", "XXXXXX")
        period = datetime.now().strftime("%b %d, %Y")

        if FPDF is None:
            with open(path, "w", encoding="utf8") as fh:
                fh.write(f"{kind.title()} statement for {full_name}\n\n")
                if hasattr(df, "head"):
                    fh.write(df.head(50).to_string(index=False))
                else:
                    fh.write(str(df))
            return path

        pdf = FPDF()
        pdf.add_page()
        pdf.set_auto_page_break(True, margin=18)

        # Chase logo (placeholder: blue rectangle with 'CHASE')
        pdf.set_fill_color(0, 51, 160)
        pdf.rect(10, 10, 60, 22, 'F')
        pdf.set_xy(10, 10)
        pdf.set_text_color(255, 255, 255)
        pdf.set_font("Arial", "B", 16)
        pdf.cell(60, 22, "CHASE", align="C")
        pdf.set_text_color(0, 0, 0)

        # Name and info at top right
        pdf.set_xy(80, 12)
        pdf.set_font("Arial", "B", 12)
        pdf.cell(0, 8, f"{full_name}", ln=1)
        pdf.set_font("Arial", size=10)
        pdf.set_x(80)
        pdf.cell(0, 8, f"{address}", ln=1)
        pdf.set_x(80)
        pdf.cell(0, 8, f"Account: {account_id}", ln=1)
        pdf.set_x(80)
        pdf.cell(0, 8, f"Statement Date: {period}", ln=1)

        # Title
        pdf.ln(8)
        pdf.set_font("Arial", "B", 14)
        pdf.cell(0, 12, "Bank Statement", ln=1, align="C")
        pdf.ln(4)

        # Transactions table
        pdf.set_font("Courier", size=9)
        pdf.cell(0, 8, "Date        Description                Amount      Balance", ln=1)
        pdf.set_font("Courier", size=9)
        if hasattr(df, "iterrows"):
            for idx, row in df.iterrows():
                date = str(row.get('date', ''))[:10]
                desc = str(row.get('description', ''))[:22]
                amt = f"{row.get('amount', ''):>8}"
                bal = f"{row.get('balance', ''):>8}"
                pdf.cell(0, 7, f"{date:<10}  {desc:<22}  {amt:>8}  {bal:>8}", ln=1)
        else:
            pdf.multi_cell(0, 7, str(df))

        pdf.output(path)
        return path

    def export_w2(self, w2: dict, profile: Any) -> str:
        filename = f"w2_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        path = os.path.join(self.out_dir, filename)

        full_name = get_field(profile, "full_name", "Profile")

        if FPDF is None:
            # Write a minimal valid PDF so downloads open correctly even without fpdf
            lines = [f"W-2 for {full_name}"]
            for k, v in (w2 or {}).items():
                lines.append(f"{k}: {v}")
            _write_minimal_pdf(path, lines)
            return path

        # Render a simple W-2 style form using boxes and labels
        pdf = FPDF(orientation='P', unit='pt', format='letter')
        pdf.add_page()
        pdf.set_auto_page_break(False)

        # Header
        pdf.set_font("Helvetica", "B", 14)
        pdf.cell(0, 20, f"Wage and Tax Statement (W-2) - {full_name}", ln=True, align='C')
        pdf.ln(6)

        left_x = 40
        top_y = pdf.get_y()

        pdf.set_font("Helvetica", size=10)

        # Employer block
        pdf.set_xy(left_x, top_y)
        pdf.cell(220, 12, "Employer:")
        pdf.set_xy(left_x + 80, top_y)
        pdf.cell(300, 12, str(get_field(w2, 'employer_name', get_field(profile, 'employer', ''))))

        pdf.set_xy(left_x, top_y + 16)
        pdf.cell(220, 12, "Employer ID (EIN):")
        pdf.set_xy(left_x + 80, top_y + 16)
        pdf.cell(200, 12, str(get_field(w2, 'employer_id', get_field(profile, 'employer_id', ''))))

        # Employee block
        pdf.set_xy(left_x, top_y + 36)
        pdf.cell(220, 12, "Employee:")
        pdf.set_xy(left_x + 80, top_y + 36)
        pdf.cell(300, 12, str(get_field(w2, 'employee_name', full_name)))

        pdf.set_xy(left_x, top_y + 52)
        pdf.cell(220, 12, "SSN:")
        pdf.set_xy(left_x + 80, top_y + 52)
        pdf.cell(200, 12, str(get_field(w2, 'ssn', get_field(profile, 'ssn', ''))))

        # Boxes area
        box_x = left_x
        box_y = top_y + 80
        box_w = 240
        box_h = 60

        def draw_box(x, y, w, h, title, value):
            pdf.set_xy(x, y)
            pdf.set_draw_color(0, 0, 0)
            pdf.rect(x, y, w, h)
            pdf.set_xy(x + 6, y + 6)
            pdf.set_font("Helvetica", "B", 9)
            pdf.cell(w - 12, 10, title)
            pdf.set_xy(x + 6, y + 26)
            pdf.set_font("Courier", size=10)
            pdf.cell(w - 12, 12, str(value))

        draw_box(box_x, box_y, box_w, box_h, "1. Wages, tips, other comp.", get_field(w2, 'wages', ''))
        draw_box(box_x + box_w + 10, box_y, box_w, box_h, "2. Federal income tax withheld", get_field(w2, 'federal_income_tax_withheld', ''))

        draw_box(box_x, box_y + box_h + 10, box_w, box_h, "3. Social security wages", get_field(w2, 'social_security_wages', ''))
        draw_box(box_x + box_w + 10, box_y + box_h + 10, box_w, box_h, "4. Social security tax withheld", get_field(w2, 'social_security_tax_withheld', ''))

        draw_box(box_x, box_y + 2*(box_h + 10), box_w, box_h, "5. Medicare wages and tips", get_field(w2, 'medicare_wages', ''))
        draw_box(box_x + box_w + 10, box_y + 2*(box_h + 10), box_w, box_h, "6. Medicare tax withheld", get_field(w2, 'medicare_tax_withheld', ''))

        # Additional details area (retirement, dependent care)
        add_x = box_x + 2*(box_w + 10) + 10
        add_y = box_y
        pdf.set_xy(add_x, add_y)
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(180, 12, "Additional Info")
        pdf.set_xy(add_x, add_y + 16)
        pdf.set_font("Courier", size=10)
        pdf.multi_cell(220, 12, f"Retirement deferrals: {get_field(w2, 'retirement_deferrals', 0)}")
        pdf.set_xy(add_x, add_y + 40)
        pdf.multi_cell(220, 12, f"Dependent care benefits: {get_field(w2, 'dependent_care', 0)}")

        # Footer: state info
        pdf.set_xy(left_x, box_y + 3*(box_h + 10) + 10)
        pdf.set_font("Helvetica", size=9)
        pdf.cell(200, 10, f"State: {get_field(w2, 'state', '')}    State tax withheld: {get_field(w2, 'state_tax_withheld', '')}")

        pdf.output(path)
        return path

    def export_w2_template(self, w2: dict, profile: Any, template_path: str = None, coords: dict = None) -> str:
        """Export a higher-fidelity W-2 using a template image if provided.

        If `template_path` points to an image (PNG/JPG), it will be used as the page background
        and values are overlaid into predefined box coordinates. If not provided or missing,
        the method will draw a boxed W-2 layout and overlay values.
        """
        # Prefer drawn replica approach: draw the W-2 programmatically (uses template as visual guide)
        try:
            replica_path = self.export_w2_replica(w2, profile, out_path=None, coords=coords)
            print(f"[W2 PDF] Generated drawn replica W-2 at: {replica_path}")
            return replica_path
        except Exception as e:
            # If the replica generator fails for any reason, fall back to the templated overlay path below
            print(f"[W2 PDF] replica generator failed: {e}. Falling back to template overlay method.")

        filename = f"w2_templated_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
        path = os.path.join(self.out_dir, filename)



        # Always use the canonical template image as background
    # Use workspace root-level data/w2_template_42.png
        workspace_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '../../..'))
        canonical_template_path = os.path.join(workspace_root, 'data', 'w2_template_42.png')
        template_path = canonical_template_path
        print(f"[W2 PDF] Using template image: {template_path}")


        # Always use Pillow overlay if template image exists
        if template_path and os.path.exists(template_path):
            print(f"[W2 PDF] Template image found: {template_path}")
            try:
                from PIL import Image, ImageDraw, ImageFont
            except Exception:
                Image = None

            if Image is not None:
                print("[W2 PDF] Pillow Image module loaded successfully.")
                try:
                    img = Image.open(template_path).convert('RGB')
                    print(f"[W2 PDF] Template image opened and converted: {img.size}")
                    draw = ImageDraw.Draw(img)
                    # Try several common fonts for better rendering
                    font = None
                    for fn in ('DejaVuSans.ttf', 'arial.ttf'):
                        try:
                            font = ImageFont.truetype(fn, 12)
                            break
                        except Exception:
                            font = None
                    if font is None:
                        font = ImageFont.load_default()

                    # If coords is the tuner JSON it will have the shape:
                    # { image_size: {w,h}, coords: { field: {x,y,align,font_size}, ... } }
                    # If so, scale coords from the tuner image size into the actual
                    # template image pixel size so the coords can be used directly.
                    if coords and isinstance(coords, dict) and 'image_size' in coords and 'coords' in coords:
                        provided = coords.get('image_size') or {}
                        provided_w = float(provided.get('w') or provided.get('width') or 0) or None
                        provided_h = float(provided.get('h') or provided.get('height') or 0) or None
                        given_coords = coords.get('coords') or {}
                        img_w, img_h = img.size
                        if provided_w and provided_h and provided_w > 0 and provided_h > 0:
                            sx = img_w / provided_w
                            sy = img_h / provided_h
                        else:
                            sx = sy = 1.0

                        coords_map = {}
                        for k, v in given_coords.items():
                            try:
                                x = v.get('x', 0) if isinstance(v, dict) else (v[0] if v else 0)
                                y = v.get('y', 0) if isinstance(v, dict) else (v[1] if v else 0)
                                align = v.get('align', 'left') if isinstance(v, dict) else (v[2] if len(v) > 2 else 'left')
                                fs = int(v.get('font_size', 12) if isinstance(v, dict) else (v[3] if len(v) > 3 else 12))
                            except Exception:
                                continue

                            # If fractional coords (0..1) just scale to image
                            try:
                                fx = float(x)
                                fy = float(y)
                                if 0.0 < fx <= 1.0 and 0.0 < fy <= 1.0:
                                    sx = sy = 1.0
                                    tx = int(fx * img_w)
                                    ty = int(fy * img_h)
                                else:
                                    tx = int(round(fx * sx))
                                    ty = int(round(fy * sy))
                            except Exception:
                                tx = int(x) if x is not None else 0
                                ty = int(y) if y is not None else 0

                            coords_map[k] = {'x': tx, 'y': ty, 'align': align, 'font_size': int(fs)}
                    elif coords and isinstance(coords, dict) and coords:
                        # Plain coords mapping provided directly (assume already in template pixels)
                        coords_map = coords
                    else:
                        # fallback canonical mapping tuned for the workspace template image (820x524 px).
                        coords_map = {
                            'employer_id': {'x': 70, 'y': 64, 'align': 'left', 'font_size': 10},
                            # lower employer name so it doesn't collide with header
                            'employer_name': {'x': 70, 'y': 110, 'align': 'left', 'font_size': 12},
                            'employee_name': {'x': 70, 'y': 360, 'align': 'left', 'font_size': 12},
                            # move SSN to the top-right region of the template (moved up 12 px)
                            'ssn': {'x': 700, 'y': 28, 'align': 'left', 'font_size': 10},
                            'wages': {'x': 420, 'y': 92, 'align': 'right', 'font_size': 10},
                            'federal_income_tax_withheld': {'x': 540, 'y': 92, 'align': 'right', 'font_size': 10},
                            'social_security_wages': {'x': 420, 'y': 150, 'align': 'right', 'font_size': 10},
                            'social_security_tax_withheld': {'x': 540, 'y': 150, 'align': 'right', 'font_size': 10},
                            'medicare_wages': {'x': 420, 'y': 210, 'align': 'right', 'font_size': 10},
                            'medicare_tax_withheld': {'x': 540, 'y': 210, 'align': 'right', 'font_size': 10},
                            'dependent_care': {'x': 540, 'y': 270, 'align': 'right', 'font_size': 10},
                            'retirement_deferrals': {'x': 420, 'y': 270, 'align': 'right', 'font_size': 10},
                            'state': {'x': 70, 'y': 480, 'align': 'left', 'font_size': 10},
                            'state_tax_withheld': {'x': 300, 'y': 480, 'align': 'right', 'font_size': 10},
                        }
                    print(f"[W2 PDF] coords_map type: {type(coords_map)}, contents: {coords_map}")

                    if coords_map:
                        # Draw each field with an outline for visibility
                        for key, pos in coords_map.items():
                            print(f"[W2 PDF] Drawing key: {key}, pos: {pos}, type(pos): {type(pos)}")
                            # Support dict-style coords: {'x':..,'y':..,'align':'right','font_size':12}
                            if isinstance(pos, dict):
                                x = int(pos.get('x', 0))
                                y = int(pos.get('y', 0))
                                align = pos.get('align', 'left')
                                fs = int(pos.get('font_size', 12))
                            elif isinstance(pos, (list, tuple)):
                                x = int(pos[0])
                                y = int(pos[1])
                                align = pos[2] if len(pos) > 2 else 'left'
                                fs = pos[3] if len(pos) > 3 else 12
                            else:
                                continue
                            text = str(get_field(w2, key, get_field(profile, key, '')))
                            # Load font at requested size if possible
                            try:
                                font_draw = ImageFont.truetype('DejaVuSans.ttf', fs)
                            except Exception:
                                try:
                                    font_draw = ImageFont.truetype('arial.ttf', fs)
                                except Exception:
                                    font_draw = ImageFont.load_default()
                            # Measure text for alignment (Pillow >=8.0: use textbbox, else fallback)
                            try:
                                bbox = draw.textbbox((0, 0), text, font=font_draw)
                                tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
                            except Exception:
                                try:
                                    tw, th = font_draw.getsize(text)
                                except Exception:
                                    tw, th = 0, 0
                            tx = x
                            if align == 'center':
                                tx = x - tw // 2
                            elif align == 'right':
                                tx = x - tw
                            print(f"[W2 PDF] Drawing field '{key}' at ({tx}, {y}): '{text}' align={align} size={fs}")
                            # outline (white) then fill (black)
                            draw.text((tx-1, y-1), text, font=font_draw, fill='white')
                            draw.text((tx+1, y-1), text, font=font_draw, fill='white')
                            draw.text((tx-1, y+1), text, font=font_draw, fill='white')
                            draw.text((tx+1, y+1), text, font=font_draw, fill='white')
                            draw.text((tx, y), text, font=font_draw, fill='black')
                    else:
                        # If no coords were provided, render a visible summary block
                        x, y = 40, 40
                        for k, v in (w2 or {}).items():
                            ln = f"{k}: {v}"
                            draw.text((x, y), ln, font=font, fill='black')
                            y += 16

                    # Save image as PDF at higher resolution
                    img.save(path, 'PDF', resolution=300.0)
                    print(f"[W2 PDF] PDF saved with template overlay: {path}")
                    return path
                except Exception as e:
                    print(f"[W2 PDF] ERROR during Pillow overlay: {e}")
                    # fall through to minimal pdf fallback
                    pass

        # Fall back to a minimally valid PDF if Pillow unavailable or template failed
        print("[W2 PDF] Falling back to minimal PDF output (no template overlay).")
        lines = [f"W-2 (templated) for {get_field(profile, 'full_name', '')}"]
        for k, v in (w2 or {}).items():
            lines.append(f"{k}: {v}")
        _write_minimal_pdf(path, lines)
        return path

        # Create PDF using letter points for easier mapping
        pdf = FPDF(orientation='P', unit='pt', format='letter')
        pdf.add_page()
        page_w = 612
        page_h = 792

        # If a template image exists, prefer using Pillow to draw text onto the image
        # at the correct native pixel coordinates and then save as PDF. This produces
        # higher-fidelity output for scanned templates.
        if template_path and os.path.exists(template_path):
            try:
                from PIL import Image, ImageDraw, ImageFont
            except Exception:
                Image = None

            if Image is not None:
                try:
                    img = Image.open(template_path).convert('RGB')
                    draw = ImageDraw.Draw(img)
                    # choose font
                    font = None
                    for fn in ('DejaVuSans.ttf', 'arial.ttf'):
                        try:
                            font = ImageFont.truetype(fn, 12)
                            break
                        except Exception:
                            font = None
                    if font is None:
                        font = ImageFont.load_default()

                    # coords may be a mapping or a wrapper {coords:{...}, image_size:{w,h}}
                    coords_map = {}
                    if isinstance(coords, dict) and 'coords' in coords:
                        coords_map = coords.get('coords') or {}
                    else:
                        coords_map = coords or {}

                    # If coords_map values look fractional (0..1), scale by image size
                    img_w, img_h = img.size
                    processed = {}
                    for k, v in coords_map.items():
                        if isinstance(v, dict):
                            x = v.get('x'); y = v.get('y'); align = v.get('align', 'left'); fs = int(v.get('font_size', 12))
                        elif isinstance(v, (list, tuple)):
                            x = v[0]; y = v[1]; align = v[2] if len(v) > 2 else 'left'; fs = v[3] if len(v) > 3 else 12
                        else:
                            # unknown format
                            continue

                        # if fractional
                        try:
                            if 0 < float(x) <= 1 and 0 < float(y) <= 1:
                                x = int(float(x) * img_w)
                                y = int(float(y) * img_h)
                            else:
                                x = int(x); y = int(y)
                        except Exception:
                            try:
                                x = int(x); y = int(y)
                            except Exception:
                                continue

                        processed[k] = {'x': x, 'y': y, 'align': align, 'font_size': int(fs)}

                    # Draw text with outline for readability
                    for key, info in processed.items():
                        text = str(get_field(w2, key, get_field(profile, key, '')))
                        x = info['x']; y = info['y']; fs = info.get('font_size', 12); align = info.get('align', 'left')
                        # load font at requested size if possible
                        try:
                            font = ImageFont.truetype('DejaVuSans.ttf', fs)
                        except Exception:
                            try:
                                font = ImageFont.truetype('arial.ttf', fs)
                            except Exception:
                                font = ImageFont.load_default()

                        # Measure text for alignment
                        tw, th = draw.textsize(text, font=font)
                        tx = x
                        if align == 'center':
                            tx = x - tw // 2
                        elif align == 'right':
                            tx = x - tw

                        # outline then fill
                        draw.text((tx-1, y-1), text, font=font, fill='white')
                        draw.text((tx+1, y-1), text, font=font, fill='white')
                        draw.text((tx-1, y+1), text, font=font, fill='white')
                        draw.text((tx+1, y+1), text, font=font, fill='white')
                        draw.text((tx, y), text, font=font, fill='black')

                    # Save as PDF
                    img.save(path, 'PDF', resolution=300.0)
                    return path
                except Exception:
                    # fallback to existing FPDF path if Pillow failed
                    pass
            else:
                # if Pillow not available, try to embed image with FPDF below
                try:
                    pdf.image(template_path, 0, 0, page_w, page_h)
                except Exception:
                    pass
        else:
            # Draw a simple form-like background: header and multiple boxes
            pdf.set_draw_color(0, 0, 0)
            pdf.set_line_width(0.5)
            # Title area
            pdf.set_font('Helvetica', 'B', 12)
            pdf.set_xy(40, 24)
            pdf.cell(0, 14, 'Form W-2 — Wage and Tax Statement', ln=True)
            # Draw standard boxes grid (approximate coordinates)
            start_x = 40
            start_y = 60
            box_w = 260
            box_h = 42
            # First row boxes (wages, fed tax)
            pdf.rect(start_x, start_y, box_w, box_h)
            pdf.rect(start_x + box_w + 16, start_y, box_w, box_h)
            # Second row
            pdf.rect(start_x, start_y + box_h + 12, box_w, box_h)
            pdf.rect(start_x + box_w + 16, start_y + box_h + 12, box_w, box_h)
            # Third row
            pdf.rect(start_x, start_y + 2*(box_h + 12), box_w, box_h)
            pdf.rect(start_x + box_w + 16, start_y + 2*(box_h + 12), box_w, box_h)
            # Additional small boxes to right
            pdf.rect(start_x + 2*(box_w + 16) + 8, start_y, 200, 180)

        # Overlay text into expected coordinates (these coordinates are approximate)
        def put(x, y, text, font='Courier', size=10):
            pdf.set_xy(x, y)
            pdf.set_font(font, size=size)
            pdf.cell(0, 12, str(text))


        # Default mapping for the 820x524 template image (approximate, tune as needed)
        # Each value: (x, y, align, font_size)
        default_coords = {
            'employer_id': (60, 45, 'left', 13),         # Box b (EIN)
            'employer_name': (60, 75, 'left', 13),       # Box c (Name/address)
            'employee_name': (60, 210, 'left', 13),      # Box e (Employee name)
            'ssn': (670, 45, 'left', 13),                # Top right, above box 1

            'wages': (610, 70, 'right', 13),                     # Box 1
            'federal_income_tax_withheld': (790, 70, 'right', 13), # Box 2
            'social_security_wages': (610, 110, 'right', 13),     # Box 3
            'social_security_tax_withheld': (790, 110, 'right', 13), # Box 4
            'medicare_wages': (610, 150, 'right', 13),            # Box 5
            'medicare_tax_withheld': (790, 150, 'right', 13),     # Box 6

            'dependent_care': (790, 230, 'right', 13),            # Box 10
            'retirement_deferrals': (790, 320, 'right', 13),      # Box 12a-d (approximate)

            'state': (60, 480, 'left', 13),                       # Box 15
            'state_tax_withheld': (300, 480, 'right', 13),        # Box 17
        }

        field_coords = coords or default_coords

        # Overlay primary fields with alignment handling
        for key, pos in field_coords.items():
            try:
                # Support dict-style coords: {'x':..,'y':..,'align':'right','font_size':12}
                if isinstance(pos, dict):
                    x = int(pos.get('x', 0)); y = int(pos.get('y', 0)); align = pos.get('align', 'left'); size = int(pos.get('font_size', 9))
                elif isinstance(pos, (list, tuple)):
                    x = int(pos[0]); y = int(pos[1]); align = pos[2] if len(pos) > 2 else 'left'; size = pos[3] if len(pos) > 3 else 9
                else:
                    x = int(pos[0]); y = int(pos[1]); align = 'left'; size = 9
            except Exception:
                continue
            val = get_field(w2, key, get_field(profile, key, ''))
            if val is None:
                val = ''

            # Choose font family heuristically
            if key in ('employee_name', 'employer_name'):
                font_name = 'Helvetica'
            else:
                font_name = 'Courier'

            # For PDF (FPDF) path, place at x,y; alignment handled in image/Pillow drawing
            put(x, y, val, font=font_name, size=size)

        pdf.output(path)
        return path
