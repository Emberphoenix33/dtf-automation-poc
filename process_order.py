#!/usr/bin/env python3
"""
DTF Production Automation - Proof of Concept
Processes a job folder: parses invoice, matches files, generates report
"""

import os
import sys
import re
from pathlib import Path
from typing import List, Dict, Tuple, Optional
import fitz  # PyMuPDF
import pdfplumber
from PIL import Image
import imagehash
import io
import json
from datetime import datetime


class InvoiceItem:
    """Represents a single line item from the invoice"""
    def __init__(self, item_number: int, description: str, size: str, quantity: int,
                 thumbnail: Optional[Image.Image] = None):
        self.item_number = item_number
        self.description = description
        self.size = size
        self.quantity = quantity
        self.thumbnail = thumbnail
        self.thumbnail_hash = None
        if thumbnail:
            self.thumbnail_hash = imagehash.average_hash(thumbnail)

    def __repr__(self):
        return f"Item {self.item_number}: {self.description} - {self.size} (Qty: {self.quantity})"


class PrintFile:
    """Represents a print file in the job folder"""
    def __init__(self, filepath: Path):
        self.filepath = filepath
        self.filename = filepath.name
        self.thumbnail = None
        self.thumbnail_hash = None
        self._load_thumbnail()

    def _load_thumbnail(self):
        """Load and create thumbnail of the print file"""
        try:
            with Image.open(self.filepath) as img:
                # Convert to RGB if needed
                if img.mode not in ('RGB', 'L'):
                    img = img.convert('RGB')
                # Create thumbnail (max 300x300 for faster processing)
                img.thumbnail((300, 300))
                self.thumbnail = img.copy()
                self.thumbnail_hash = imagehash.average_hash(self.thumbnail)
        except Exception as e:
            print(f"Warning: Could not load {self.filename}: {e}")

    def __repr__(self):
        return f"PrintFile: {self.filename}"


class Match:
    """Represents a match between an invoice item and a print file"""
    def __init__(self, invoice_item: InvoiceItem, print_file: PrintFile,
                 confidence: float, match_type: str):
        self.invoice_item = invoice_item
        self.print_file = print_file
        self.confidence = confidence
        self.match_type = match_type  # 'visual', 'text', 'hybrid'

    def __repr__(self):
        return f"Match: {self.invoice_item.description} → {self.print_file.filename} ({self.confidence:.0%})"


def parse_invoice_with_structured_data(pdf_path: Path) -> Tuple[str, List[InvoiceItem]]:
    """
    Parse invoice PDF with structured data section (preferred method)
    """
    print(f"\n📄 Parsing invoice (structured data): {pdf_path.name}")

    doc = fitz.open(pdf_path)

    # Extract images
    images = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        for img_info in page.get_images(full=True):
            try:
                base_image = doc.extract_image(img_info[0])
                image = Image.open(io.BytesIO(base_image["image"]))
                if image.width > 100 and image.height > 100:
                    images.append(image.copy())
            except:
                pass

    # Extract all text
    all_text = ""
    for page in doc:
        all_text += page.get_text()
    doc.close()

    print(f"   Extracted {len(images)} product images")

    # Look for structured data
    match = re.search(
        r'---ORDER_DATA_START---\s*(.+?)\s*---ORDER_DATA_END---',
        all_text,
        re.DOTALL
    )

    if not match:
        print("   ⚠️  No structured data found, using fallback parser")
        return parse_invoice_pdf_fallback(pdf_path)

    structured_section = match.group(1)
    print("   ✅ Found structured data section")

    # Parse order number
    order_number = "Unknown"
    order_match = re.search(r'ORDER_NUMBER:\s*(\d+)', structured_section)
    if order_match:
        order_number = order_match.group(1)
    print(f"   Order Number: #{order_number}")

    # Parse line items
    items = []
    # Use DOTALL flag to match across newlines
    item_pattern = r'ITEM:\s*(\d+)\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|\s*(\d+)'

    sequential_index = 0  # Track sequential position for thumbnail matching
    for match in re.finditer(item_pattern, structured_section, re.DOTALL):
        item_number = int(match.group(1))
        description = match.group(2).strip()
        size_variant = match.group(3).strip()
        quantity = int(match.group(4))

        # Remove line breaks from description and size (PDF may have wrapped text)
        description = ' '.join(description.split())
        size_variant = ' '.join(size_variant.split())

        # Extract size from description if present (format: "Description - Size")
        size = size_variant
        if ' - ' in description and 'inch' in description.lower():
            parts = description.rsplit(' - ', 1)
            if len(parts) == 2 and 'inch' in parts[1].lower():
                size = parts[1]

        # Associate with thumbnail using SEQUENTIAL index, not item number
        # This handles cases where item numbers have gaps (1,2,3,5,6... skipping 4)
        thumbnail = None
        if sequential_index < len(images):
            thumbnail = images[sequential_index]

        sequential_index += 1

        item = InvoiceItem(item_number, description, size, quantity, thumbnail)
        items.append(item)
        print(f"   ✓ Found: {item}")

    print(f"\n   Total items parsed: {len(items)}")
    return order_number, items


def parse_invoice_pdf_fallback(pdf_path: Path) -> Tuple[str, List[InvoiceItem]]:
    """
    Fallback parser when structured data is not found
    """
    print("   Using basic fallback parser")

    doc = fitz.open(pdf_path)
    first_page = doc[0]
    text = first_page.get_text()

    # Try to get order number
    order_match = re.search(r'#(\d+)', text)
    order_number = order_match.group(1) if order_match else "Unknown"

    doc.close()

    print(f"   Order Number: #{order_number}")
    print("   ⚠️  No items parsed - structured data required")

    return order_number, []


def parse_invoice_pdf(pdf_path: Path) -> Tuple[str, List[InvoiceItem]]:
    """
    Parse invoice PDF to extract order info and line items with thumbnails
    """
    print(f"\n📄 Parsing invoice: {pdf_path.name}")

    order_number = "Unknown"
    items = []

    # Use PyMuPDF for images
    doc = fitz.open(pdf_path)

    # Extract order number
    first_page = doc[0]
    text = first_page.get_text()
    order_match = re.search(r'#(\d+)', text)
    if order_match:
        order_number = order_match.group(1)

    print(f"   Order Number: #{order_number}")

    # Extract all images from the PDF
    images = []
    for page_num in range(len(doc)):
        page = doc[page_num]
        image_list = page.get_images(full=True)

        for img_index, img_info in enumerate(image_list):
            xref = img_info[0]
            try:
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                image = Image.open(io.BytesIO(image_bytes))

                # Skip very small images (likely logos/icons)
                if image.width > 100 and image.height > 100:
                    images.append(image.copy())
            except:
                continue

    print(f"   Extracted {len(images)} product images from invoice")

    doc.close()

    # Try to extract tables from PDF (works better for structured data)
    item_rows = []

    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            # Try table extraction first
            tables = page.extract_tables()
            if tables:
                for table in tables:
                    for row in table:
                        if row and len(row) >= 3:
                            # Table likely has columns: [QC, Product/Image, Quantity, Item, Device, Price]
                            item_rows.append(row)

            # Also get plain text as fallback
            text = page.extract_text()
            # Split by checkbox to find items
            segments = text.split('☐')
            for seg in segments:
                if 'inch' in seg.lower():
                    item_rows.append([seg])  # Store as single-element row

    # Parse the collected rows
    item_number = 0

    for row in item_rows:
        # Try to find quantity, description, and size from the row
        # Join all cells if multiple columns
        row_text = ' '.join(str(cell) for cell in row if cell)

        # Look for pattern: QUANTITY ... DESCRIPTION ... SIZE inches
        match = re.search(r'(\d+)\s+(.+?)\s*-?\s*(\d+)\s*inch', row_text, re.IGNORECASE)

        if match:
            quantity = int(match.group(1))
            description = match.group(2).strip()
            size = match.group(3) + " inches"

            # Clean description
            description = re.sub(r'\s+', ' ', description)  # Normalize whitespace
            description = re.sub(r'\$[\d.]+', '', description)  # Remove prices
            description = description.strip(' -$')

            # Skip if too short or contains skip words
            if len(description) < 3:
                continue

            skip_patterns = ['Quantity', 'Item', 'Device', 'Price', 'Product', 'Image', 'QC',
                           'Arrives', 'by:', 'Jan', 'Feb', 'None']
            if any(pattern in description for pattern in skip_patterns):
                continue

            # Skip numeric-only descriptions
            if description.replace('.', '').replace(' ', '').isdigit():
                continue

            item_number += 1

            # Associate with thumbnail
            thumbnail = None
            if item_number <= len(images):
                thumbnail = images[item_number - 1]

            item = InvoiceItem(item_number, description, size, quantity, thumbnail)
            items.append(item)
            print(f"   ✓ Found: {item}")

    print(f"\n   Total items parsed: {len(items)}")
    return order_number, items


def find_print_files(folder_path: Path) -> List[PrintFile]:
    """
    Find all print files in the job folder (excluding invoice PDF and QC tags)
    """
    print(f"\n📁 Scanning for print files in: {folder_path.name}")

    print_files = []
    qc_tag = None
    image_extensions = {'.png', '.jpg', '.jpeg', '.pdf', '.tif', '.tiff'}

    for file in folder_path.iterdir():
        if file.is_file():
            ext = file.suffix.lower()

            # Skip invoice PDFs
            if 'invoice' in file.name.lower() or 'order' in file.name.lower():
                if ext == '.pdf':
                    continue

            # Detect QC tag (STOP-EARTHLINE file)
            if 'STOP-EARTHLINE' in file.name or 'stop-earthline' in file.name.lower():
                qc_tag = file
                print(f"   🏷️  QC Tag detected (will add to all jobs): {file.name}")
                continue

            if ext in image_extensions:
                pf = PrintFile(file)
                if pf.thumbnail:  # Only add if we could load it
                    print_files.append(pf)
                    print(f"   ✓ {pf.filename}")

    print(f"\n   Total print files found: {len(print_files)}")
    if qc_tag:
        print(f"   QC Tag: {qc_tag.name} (will be added to all productions)")

    return print_files


def normalize_text_for_matching(text: str) -> str:
    """Normalize text for comparison"""
    text = text.lower()
    text = re.sub(r'[_\-\.]', ' ', text)
    text = re.sub(r'[^\w\s]', ' ', text)
    text = re.sub(r'\d+', ' ', text)
    text = ' '.join(text.split())
    return text


def extract_keywords_for_matching(text: str) -> set:
    """Extract meaningful keywords"""
    normalized = normalize_text_for_matching(text)
    words = normalized.split()
    stop_words = {'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to', 'for',
                  'of', 'with', 'is', 'are', 'was', 'were', 'inch', 'inches', 'dtf',
                  'transfer', 'custom', 'trimmed', 'trimmy', 'png', 'pdf', 'jpeg', 'jpg'}
    keywords = {w for w in words if len(w) > 2 and w not in stop_words}
    return keywords


def text_similarity_score(text1: str, text2: str) -> float:
    """Calculate text similarity (0-1)"""
    from difflib import SequenceMatcher

    norm1 = normalize_text_for_matching(text1)
    norm2 = normalize_text_for_matching(text2)

    overall_sim = SequenceMatcher(None, norm1, norm2).ratio()

    keywords1 = extract_keywords_for_matching(text1)
    keywords2 = extract_keywords_for_matching(text2)

    if not keywords1 or not keywords2:
        keyword_sim = 0
    else:
        common = keywords1 & keywords2
        keyword_sim = len(common) / max(len(keywords1), len(keywords2))

    # Weight keyword matching heavily
    score = (keyword_sim * 0.8) + (overall_sim * 0.2)
    return score


def match_items_to_files(items: List[InvoiceItem], files: List[PrintFile]) -> List[Match]:
    """
    Match invoice items to print files using image similarity
    """
    print(f"\n🔍 Matching {len(items)} invoice items to {len(files)} print files...")

    matches = []
    used_files = set()

    for item in items:
        best_match = None
        best_score = 0

        # Compare to all unused files using TEXT SIMILARITY
        for pf in files:
            if pf.filename in used_files:
                continue

            # Calculate text similarity between description and filename
            filename_base = pf.filepath.stem  # Remove extension
            text_score = text_similarity_score(item.description, filename_base)

            if text_score > best_score:
                best_score = text_score
                best_match = pf

        if best_match and best_score > 0.3:  # Minimum threshold
            match = Match(item, best_match, best_score, 'text')
            matches.append(match)
            used_files.add(best_match.filename)

            emoji = "🟢" if best_score > 0.7 else "🟡" if best_score > 0.5 else "🟠"
            print(f"   {emoji} {item.description[:40]:40} → {best_match.filename[:40]:40} ({best_score:.0%})")
        else:
            print(f"   ❌ No match found for: {item.description}")

    print(f"\n   Matched {len(matches)} out of {len(items)} items")
    return matches


def generate_html_report(order_number: str, matches: List[Match],
                         output_path: Path, job_folder: Path):
    """
    Generate an HTML report showing all matches
    """
    print(f"\n📊 Generating HTML report...")

    # Create output directory for thumbnails
    thumbs_dir = output_path.parent / "report_thumbnails"
    thumbs_dir.mkdir(exist_ok=True)

    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>DTF Production Report - Order #{order_number}</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Arial, sans-serif;
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
            background: #f5f5f5;
        }}
        h1 {{
            color: #333;
            border-bottom: 3px solid #007bff;
            padding-bottom: 10px;
        }}
        .summary {{
            background: white;
            padding: 20px;
            border-radius: 8px;
            margin: 20px 0;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }}
        .match-container {{
            display: flex;
            flex-wrap: wrap;
            gap: 20px;
        }}
        .match {{
            background: white;
            border-radius: 8px;
            padding: 15px;
            width: calc(50% - 10px);
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
            box-sizing: border-box;
        }}
        .match-header {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 15px;
            padding-bottom: 10px;
            border-bottom: 2px solid #eee;
        }}
        .item-number {{
            background: #007bff;
            color: white;
            padding: 5px 12px;
            border-radius: 4px;
            font-weight: bold;
        }}
        .confidence {{
            padding: 5px 12px;
            border-radius: 4px;
            font-weight: bold;
        }}
        .confidence-high {{ background: #28a745; color: white; }}
        .confidence-med {{ background: #ffc107; color: black; }}
        .confidence-low {{ background: #dc3545; color: white; }}
        .match-images {{
            display: flex;
            gap: 15px;
            margin: 15px 0;
        }}
        .image-box {{
            flex: 1;
            text-align: center;
        }}
        .image-box img {{
            max-width: 100%;
            height: 200px;
            object-fit: contain;
            border: 2px solid #ddd;
            border-radius: 4px;
            background: #fafafa;
        }}
        .image-label {{
            margin-top: 8px;
            font-size: 12px;
            color: #666;
            font-weight: bold;
        }}
        .details {{
            background: #f8f9fa;
            padding: 12px;
            border-radius: 4px;
            margin-top: 10px;
        }}
        .detail-row {{
            display: flex;
            justify-content: space-between;
            margin: 5px 0;
            padding: 5px 0;
        }}
        .detail-label {{
            font-weight: bold;
            color: #555;
        }}
        .detail-value {{
            color: #333;
        }}
        .filename {{
            font-family: 'Courier New', monospace;
            font-size: 11px;
            background: #e9ecef;
            padding: 4px 8px;
            border-radius: 3px;
            word-break: break-all;
        }}
    </style>
</head>
<body>
    <h1>🎨 DTF Production Automation - Proof of Concept</h1>

    <div class="summary">
        <h2>Order Summary</h2>
        <div class="detail-row">
            <span class="detail-label">Order Number:</span>
            <span class="detail-value">#{order_number}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Job Folder:</span>
            <span class="detail-value">{job_folder.name}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Total Items:</span>
            <span class="detail-value">{len(matches)}</span>
        </div>
        <div class="detail-row">
            <span class="detail-label">Generated:</span>
            <span class="detail-value">{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</span>
        </div>
    </div>

    <h2>Matched Items</h2>
    <div class="match-container">
"""

    # Generate matches
    for match in matches:
        # Save thumbnails
        invoice_thumb_path = thumbs_dir / f"invoice_item_{match.invoice_item.item_number}.png"
        file_thumb_path = thumbs_dir / f"file_{match.invoice_item.item_number}_{match.print_file.filename}"

        if match.invoice_item.thumbnail:
            match.invoice_item.thumbnail.save(invoice_thumb_path)
        if match.print_file.thumbnail:
            match.print_file.thumbnail.save(file_thumb_path)

        # Confidence styling
        if match.confidence > 0.85:
            conf_class = "confidence-high"
            conf_emoji = "🟢"
        elif match.confidence > 0.70:
            conf_class = "confidence-med"
            conf_emoji = "🟡"
        else:
            conf_class = "confidence-low"
            conf_emoji = "🔴"

        html += f"""
        <div class="match">
            <div class="match-header">
                <span class="item-number">Item #{match.invoice_item.item_number}</span>
                <span class="confidence {conf_class}">{conf_emoji} {match.confidence:.0%} Confidence</span>
            </div>

            <div class="match-images">
                <div class="image-box">
                    <img src="report_thumbnails/{invoice_thumb_path.name}" alt="Invoice Thumbnail">
                    <div class="image-label">📄 Invoice Thumbnail</div>
                </div>
                <div class="image-box">
                    <img src="report_thumbnails/{file_thumb_path.name}" alt="Print File">
                    <div class="image-label">🖨️ Print File</div>
                </div>
            </div>

            <div class="details">
                <div class="detail-row">
                    <span class="detail-label">Description:</span>
                    <span class="detail-value">{match.invoice_item.description}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Size:</span>
                    <span class="detail-value">{match.invoice_item.size}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Quantity:</span>
                    <span class="detail-value">{match.invoice_item.quantity}</span>
                </div>
                <div class="detail-row">
                    <span class="detail-label">Matched File:</span>
                    <span class="filename">{match.print_file.filename}</span>
                </div>
            </div>
        </div>
"""

    html += """
    </div>
</body>
</html>
"""

    # Write report
    with open(output_path, 'w') as f:
        f.write(html)

    print(f"   ✓ Report saved: {output_path}")
    print(f"   ✓ Thumbnails saved: {thumbs_dir}")


def main():
    """Main POC workflow"""

    print("=" * 70)
    print("DTF PRODUCTION AUTOMATION - PROOF OF CONCEPT")
    print("=" * 70)

    # Use sample folder
    job_folder = Path("/Users/kyleking/projects/Shopify /Hot folder automation/35132")

    if not job_folder.exists():
        print(f"❌ Error: Job folder not found: {job_folder}")
        return 1

    print(f"\n📂 Processing job folder: {job_folder.name}")

    # Find invoice PDF
    invoice_pdf = None
    for file in job_folder.iterdir():
        if file.suffix.lower() == '.pdf' and ('invoice' in file.name.lower() or 'order' in file.name.lower()):
            invoice_pdf = file
            break

    if not invoice_pdf:
        print("❌ Error: No invoice PDF found in folder")
        return 1

    # Step 1: Parse invoice (using structured data)
    order_number, items = parse_invoice_with_structured_data(invoice_pdf)

    # Step 2: Find print files
    files = find_print_files(job_folder)

    # Step 3: Match items to files
    matches = match_items_to_files(items, files)

    # Step 4: Generate report
    output_path = Path("/Users/kyleking/projects/dtf-automation-poc/report.html")
    generate_html_report(order_number, matches, output_path, job_folder)

    print("\n" + "=" * 70)
    print("✅ POC COMPLETE!")
    print("=" * 70)
    print(f"\n📊 Open the report: {output_path}")
    print(f"\n   Summary:")
    print(f"   - Order: #{order_number}")
    print(f"   - Items: {len(items)}")
    print(f"   - Files: {len(files)}")
    print(f"   - Matches: {len(matches)}")
    if len(items) > 0:
        print(f"   - Success Rate: {len(matches)/len(items)*100:.0f}%")
    else:
        print(f"   - Success Rate: N/A (no items parsed)")

    # Calculate confidence breakdown
    high_conf = sum(1 for m in matches if m.confidence > 0.85)
    med_conf = sum(1 for m in matches if 0.70 < m.confidence <= 0.85)
    low_conf = sum(1 for m in matches if m.confidence <= 0.70)

    print(f"\n   Confidence Breakdown:")
    print(f"   - High (>85%): {high_conf} matches 🟢")
    print(f"   - Medium (70-85%): {med_conf} matches 🟡")
    print(f"   - Low (<70%): {low_conf} matches 🔴")

    return 0


if __name__ == "__main__":
    sys.exit(main())
