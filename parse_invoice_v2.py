#!/usr/bin/env python3
"""
Improved invoice parser - handles the table format better
Uses manual text pattern matching optimized for your specific invoice layout
"""

import re
import fitz  # PyMuPDF
import pdfplumber
from PIL import Image
import io
from pathlib import Path
from typing import List, Tuple


def parse_invoice_improved(pdf_path: Path):
    """
    Improved parser specifically for Earthline Customs invoice format
    """
    print(f"\n📄 Parsing invoice (v2): {pdf_path.name}")

    # Extract order number and images with PyMuPDF
    doc = fitz.open(pdf_path)
    first_page = doc[0]
    text = first_page.get_text()

    order_match = re.search(r'#(\d+)', text)
    order_number = order_match.group(1) if order_match else "Unknown"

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
    doc.close()

    print(f"   Order: #{order_number}")
    print(f"   Images: {len(images)}")

    # Extract text with pdfplumber for better formatting
    all_text = ""
    with pdfplumber.open(pdf_path) as pdf:
        for page in pdf.pages:
            all_text += page.extract_text() + "\n\n"

    # DEBUG: Show what we're working with
    print("\n   📝 Raw text extraction (first 50 lines):")
    lines = all_text.split('\n')
    for i, line in enumerate(lines[:50]):
        if line.strip():
            print(f"      {i:3d}: {line[:80]}")

    # Parse line items with improved logic
    items = []
    item_number = 0

    # Strategy: Look for checkbox markers as item delimiters
    segments = all_text.split('☐')

    for seg in segments:
        seg = seg.strip()
        if len(seg) < 10:  # Too short to be an item
            continue

        # Try to extract: quantity, description, size
        # Patterns we're looking for:
        # "1 Description text - 12 inches $1.75"
        # "2 Description text - 8 inches $1.23"

        # Look for the pattern with size
        match = re.search(r'(\d+)\s+(.+?)\s+(\d+)\s*inch', seg, re.IGNORECASE | re.DOTALL)

        if match:
            quantity = int(match.group(1))
            description = match.group(2).strip()
            size = match.group(3) + " inches"

            # Clean up description
            # Remove line breaks and normalize spaces
            description = ' '.join(description.split())

            # Remove prices
            description = re.sub(r'\$[\d.]+', '', description)

            # Remove "Arrives by: Date" text
            description = re.sub(r'Arrives\s+by:?\s*\w+\s*\d*', '', description, flags=re.IGNORECASE)

            # Remove dash at start/end
            description = description.strip(' -$')

            # Skip if too short or contains skip words
            if len(description) < 3:
                continue

            skip_words = ['Quantity', 'Item', 'Device', 'Price', 'QC', 'Product Image']
            if any(word in description for word in skip_words):
                continue

            # Skip if only numbers
            if description.replace('.', '').replace(' ', '').isdigit():
                continue

            item_number += 1
            items.append({
                'item_number': item_number,
                'quantity': quantity,
                'description': description,
                'size': size,
                'thumbnail': images[item_number - 1] if item_number <= len(images) else None
            })

            print(f"   ✓ Item {item_number}: {description} - {size} (Qty: {quantity})")

    print(f"\n   Total parsed: {len(items)} items")
    return order_number, items, images


if __name__ == "__main__":
    pdf_path = Path("/Users/kyleking/projects/Shopify /Hot folder automation/35132/Order #35132.pdf")
    order_number, items, images = parse_invoice_improved(pdf_path)

    print("\n" + "="*70)
    print(f"RESULTS: Order #{order_number}")
    print(f"  Items parsed: {len(items)}")
    print(f"  Images extracted: {len(images)}")
    print("="*70)
