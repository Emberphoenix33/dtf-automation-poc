# Invoice Template Update Instructions

## Step-by-Step Guide

### 1. Open Your Template File

File location: `/Users/kyleking/projects/Shopify /order-printer-invoice.liquid`

Open in text editor (TextEdit, VS Code, Sublime, etc.)

---

### 2. Scroll to the Very End

Current last line (137): `</div>`

---

### 3. Add This Code AFTER Line 137

```liquid
<!-- Hidden structured data for automation system -->
<div style="color: #FFFFFF; background-color: #FFFFFF; font-size: 1pt; position: absolute; left: -9999px;">
---ORDER_DATA_START---
ORDER_NUMBER: {{ order.order_name | remove: '#' }}
{% assign item_index = 0 %}
{% for line_item in shopify_migrated_line_items %}
{% assign item_index = item_index | plus: 1 %}
ITEM: {{ item_index }} | {{ line_item.title }} | {{ line_item.variant_title | default: "standard" }} | {{ line_item.quantity }}
{% endfor %}
---ORDER_DATA_END---
</div>
<!-- End of hidden structured data -->
```

---

### 4. The Complete End of Your Template Should Look Like:

```liquid
... (previous content)

<p style="font-weight: bold; background-color: #FF0000; color: #FFFFFF; padding: 0.5em 1em; -webkit-print-color-adjust: exact; print-color-adjust: exact;">If you have any issues with your order, snap a photo and send us an email @ <u>earthlinecustoms@outlook.com</u> before making cuts or pressing.</p>
</div>

<!-- Hidden structured data for automation system -->
<div style="color: #FFFFFF; background-color: #FFFFFF; font-size: 1pt; position: absolute; left: -9999px;">
---ORDER_DATA_START---
ORDER_NUMBER: {{ order.order_name | remove: '#' }}
{% assign item_index = 0 %}
{% for line_item in shopify_migrated_line_items %}
{% assign item_index = item_index | plus: 1 %}
ITEM: {{ item_index }} | {{ line_item.title }} | {{ line_item.variant_title | default: "standard" }} | {{ line_item.quantity }}
{% endfor %}
---ORDER_DATA_END---
</div>
<!-- End of hidden structured data -->
```

---

### 5. Save the Template

Save the file with the same name: `order-printer-invoice.liquid`

---

### 6. Test the Template

**Upload to your invoice generation app:**
1. Go to your Shopify invoice app settings
2. Upload the modified template
3. Generate a test invoice (use any existing order)

---

### 7. Verify the Structured Data

**Option A: Check PDF text (Mac):**
```bash
pdftotext test-invoice.pdf - | grep "ORDER_DATA"
```

**Option B: Open PDF in text editor:**
1. Open the PDF in Preview
2. Select All (Cmd+A)
3. Copy
4. Paste in TextEdit
5. Search for "ORDER_DATA"

You should see something like:
```
---ORDER_DATA_START---
ORDER_NUMBER: 35132
ITEM: 1 | Seattle Seahawks | 12 inches | 1
ITEM: 2 | Seattle Seahawks Football Heart | 12 inches | 1
ITEM: 3 | Scooby Doo Seattle Seahawks "lets go hawks" | 6 inches | 1
...
---ORDER_DATA_END---
```

---

### 8. Test with Parser

Once you have a test invoice PDF:

```bash
cd /Users/kyleking/projects/dtf-automation-poc
python3 parse_structured.py "/path/to/test-invoice.pdf"
```

Expected output:
```
✅ Successfully parsed all items!
Order Number: #35132
Items Parsed: 18
```

---

## What This Code Does

### The Hidden Div:
```html
<div style="color: #FFFFFF; background-color: #FFFFFF; font-size: 1pt; position: absolute; left: -9999px;">
```

**Style breakdown:**
- `color: #FFFFFF` - White text
- `background-color: #FFFFFF` - White background
- `font-size: 1pt` - Tiny font (nearly invisible)
- `position: absolute; left: -9999px` - Positioned off-screen

**Result:** Completely invisible to humans, but text is in the PDF for parsing

---

### The Data Structure:

```liquid
---ORDER_DATA_START---
```
Start marker for parser

```liquid
ORDER_NUMBER: {{ order.order_name | remove: '#' }}
```
Extracts order number (e.g., "35132" from "#35132")

```liquid
{% assign item_index = 0 %}
{% for line_item in shopify_migrated_line_items %}
{% assign item_index = item_index | plus: 1 %}
```
Loop through all line items with index counter

```liquid
ITEM: {{ item_index }} | {{ line_item.title }} | {{ line_item.variant_title | default: "standard" }} | {{ line_item.quantity }}
```
Output each item in format:
- Item number
- Title (e.g., "Seattle Seahawks")
- Variant/Size (e.g., "12 inches")
- Quantity (e.g., "1")

```liquid
---ORDER_DATA_END---
```
End marker for parser

---

## Field Mapping

| Parser Needs | Shopify Field | Example |
|--------------|---------------|---------|
| Order Number | `order.order_name` | "#35132" → "35132" |
| Item Description | `line_item.title` | "Seattle Seahawks" |
| Size/Variant | `line_item.variant_title` | "12 inches" |
| Quantity | `line_item.quantity` | "1" or "2" |

---

## Troubleshooting

### Issue: Parser can't find structured data

**Check:**
1. Is the code at the very end of the template?
2. Did you save the file?
3. Did you upload the new template to the app?
4. Did you regenerate the invoice (old invoices won't have it)?

### Issue: variant_title is blank

Some items might not have a variant. The template uses:
```liquid
{{ line_item.variant_title | default: "standard" }}
```

This outputs "standard" if no variant exists. Parser can handle this.

### Issue: Visible text appears on invoice

The hidden div should be completely invisible. If you see text:
- Check the CSS styling is correct
- Ensure position: absolute; left: -9999px is present

---

## Alternative: If Variant Title Doesn't Contain Size

If `line_item.variant_title` doesn't contain "X inches", you might need to extract it from properties.

Looking at your template, size info might be in the properties. Let me know if variant_title doesn't have the size, and I'll update the code.

**To check:** Generate a test invoice and look at what appears in the "Item" column. That's `line_item.title`. The size is usually there or in `line_item.variant_title`.

---

## Next Steps

1. ✅ Add code to template
2. ✅ Save and upload
3. ✅ Generate test invoice
4. ✅ Verify structured data is present
5. ✅ Test with parser
6. ✅ Let me know the results!

---

## Questions?

If anything is unclear or doesn't work as expected, send me:
1. A test invoice PDF
2. Any error messages
3. Screenshot of the template code (if needed)

I'll help troubleshoot immediately.
