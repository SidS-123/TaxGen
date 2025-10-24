W-2 Coords Tuner

How to use

1. Open the HTML file in your browser (double-click or serve from a local static server):

   - c:\Users\16367\TaxAnalysisGen\scripts\w2_coords_tuner.html

2. The page loads the template image at `data/w2_template_42.png` by default. If your template is elsewhere, update the path in the "Template image path" field and click Load.

3. Use the Fields dropdown to add a draggable label for each field you want to place. Drag the label over the template where it should appear.

4. When finished, click Save JSON to download a `w2_coords.json` file containing the pixel coordinates and font sizes.

5. Copy the `coords` object from the JSON into your call to `export_w2_template(..., coords=YOUR_COORDS)` or replace the default coords_map in `scripts/sfg/formatters/pdf_formatter.py`.

Notes

- The tuner produces pixel coordinates relative to the template image's natural size (so it will work even if the browser scales the displayed image).
- You can also click "Download Overlay PNG" to get a quick visual of where labels will appear on the template.
