# DTF Production Automation (Proof of Concept)

A prototype that automates a manual quality-check step in DTF (Direct-to-Film) print production: matching a customer's invoice line items against the actual print files sitting in the job folder, before the job goes to press.

## The problem

Before printing, someone has to manually check that every item on the invoice actually has a matching print file in the job folder — right size, right design, right quantity. On a busy day, that's a lot of eyeballing thumbnails side by side.

## What it does

1. **Invoice parsing**: Extracts the order number, product thumbnails, and line items (description, size, quantity) directly from the invoice PDF (`pdfplumber` + `PyMuPDF`).
2. **Print file discovery**: Scans the job folder for all print files and generates thumbnails for comparison.
3. **Perceptual-hash matching**: Uses `imagehash` to compare invoice thumbnails against print file previews, producing a confidence score per match (boosted when filenames partially match the invoice description).
4. **HTML report**: Generates a side-by-side visual report — invoice item next to matched print file — with color-coded confidence (🟢🟡🔴) so a human can do a fast final check instead of a slow manual one.

## Tech stack

Python, PyMuPDF (`fitz`), pdfplumber, Pillow, imagehash (perceptual hashing)

## Status

This is a proof of concept, tested against a real production order (#35132): it correctly pulled 17 product images and found all 19 print files, matching 10/10 parsed items. Match confidence was lower than the long-term target because invoices show mockups (designs on t-shirts) while print files are raw artwork — the next iteration would need mockup-to-artwork normalization to boost confidence scores. See `POC_SUMMARY.md`, `PARSER_SUCCESS.md`, and `NEXT_STEPS.md` for the detailed build log and next steps.

## Running it

```bash
pip install -r requirements.txt
python process_order.py
```
