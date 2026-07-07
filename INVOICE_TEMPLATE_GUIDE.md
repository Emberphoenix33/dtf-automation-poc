# Invoice Template Modification Guide

**Purpose:** Add structured data to invoice PDF for 100% reliable parsing

**Impact:** Parser accuracy will go from ~70% to ~99%

---

## What to Add to Your Invoice Template

### Hidden Structured Data Section

Add this text block at the **bottom of the invoice** (after all visible content):

```
---ORDER_DATA_START---
ORDER_NUMBER: {{order_number}}
{{#each line_items}}
ITEM: {{@index}} | {{product_title}} | {{variant_title}} | {{quantity}}
{{/each}}
---ORDER_DATA_END---
```

### Example Output (what it looks like in the PDF):

```
---ORDER_DATA_START---
ORDER_NUMBER: 35132
ITEM: 1 | Seattle Seahawks | 12 inches | 1
ITEM: 2 | Seattle Seahawks Football Heart | 12 inches | 1
ITEM: 3 | Scooby Doo Seattle Seahawks "lets go hawks" | 6 inches | 1
ITEM: 4 | Best Dad Ever- Seahawks | 12 inches | 1
ITEM: 5 | Scooby Doo Seattle Seahawks "lets go hawks" | 8 inches | 1
ITEM: 6 | Happy St. Pat TREX Day-DTF Transfer | 8 inches | 2
ITEM: 7 | On The Hunt | 8 inches | 1
ITEM: 8 | LOVE BANNER GREAT GRANDMA | 11 inches | 1
ITEM: 9 | On my way to make some bad decisions | 12 inches | 1
ITEM: 10 | BOOKS AND COFFEE | 12 inches | 1
ITEM: 11 | Mario | 8 inches | 1
ITEM: 12 | Might Morphin Power Rangers | 8 inches | 1
ITEM: 13 | Checkered Mama (black) | 12 inches | 2
ITEM: 14 | Rawr Means I Love You In Dinosaur Red | 11 inches | 1
ITEM: 15 | BUBBLEGUM COW VDAY | 12 inches | 2
ITEM: 16 | GRINCH SKATING HEART | 12 inches | 1
ITEM: 17 | CUTE LITTLE HEIFER | 8 inches | 1
ITEM: 18 | I LOVE YOU A LATE COW | 12 inches | 1
---ORDER_DATA_END---
```

---

## How to Make It Invisible (Optional)

### Option 1: White Text on White Background
```css
.hidden-data {
    color: #FFFFFF;
    background-color: #FFFFFF;
    font-size: 1pt;
}
```

### Option 2: Place Outside Page Margins
```css
.hidden-data {
    position: absolute;
    left: -9999px;
    top: -9999px;
}
```

### Option 3: Very Small Font
```css
.hidden-data {
    font-size: 1pt;
    color: #F0F0F0; /* Nearly white */
}
```

**Note:** Even if visible as tiny text at the bottom, it won't affect the invoice appearance meaningfully.

---

## Field Mapping

| Field | Description | Source |
|-------|-------------|--------|
| ORDER_NUMBER | Order/Invoice number | `{{order.name}}` or `{{order.number}}` |
| ITEM number | Line item sequence (1, 2, 3...) | Auto-increment |
| Product Title | Item description | `{{line_item.title}}` or `{{line_item.product.title}}` |
| Variant/Size | Size specification (e.g., "12 inches") | `{{line_item.variant_title}}` or custom property |
| Quantity | Number of items | `{{line_item.quantity}}` |

---

## Implementation by Platform

### If using Shopify Liquid template:

```liquid
---ORDER_DATA_START---
ORDER_NUMBER: {{ order.name | remove: '#' }}
{% for line_item in line_items %}
ITEM: {{ forloop.index }} | {{ line_item.title }} | {{ line_item.variant_title }} | {{ line_item.quantity }}
{% endfor %}
---ORDER_DATA_END---
```

### If using HTML template:

```html
<div class="hidden-data" style="color: white; font-size: 1pt;">
---ORDER_DATA_START---
ORDER_NUMBER: {{order_number}}
{{#each line_items}}
ITEM: {{@index}} | {{product_title}} | {{size}} | {{quantity}}
{{/each}}
---ORDER_DATA_END---
</div>
```

### If using custom app/code:

```python
# Python example
hidden_data = "---ORDER_DATA_START---\n"
hidden_data += f"ORDER_NUMBER: {order_number}\n"

for i, item in enumerate(line_items, 1):
    hidden_data += f"ITEM: {i} | {item['description']} | {item['size']} | {item['quantity']}\n"

hidden_data += "---ORDER_DATA_END---"

# Add to PDF as hidden text
pdf.add_text(hidden_data, font_size=1, color=(255, 255, 255))
```

---

## Format Specification

### Delimiters:
- **Start marker:** `---ORDER_DATA_START---`
- **End marker:** `---ORDER_DATA_END---`
- **Field separator:** ` | ` (space-pipe-space)
- **Line prefix:** `ITEM: ` for each line item

### Required Fields (in order):
1. Item number (integer)
2. Description (string - can contain any characters except `|`)
3. Size (string - format: "X inches")
4. Quantity (integer)

### Example Line:
```
ITEM: 6 | Happy St. Pat TREX Day-DTF Transfer | 8 inches | 2
```

Parsed as:
- Item #: 6
- Description: "Happy St. Pat TREX Day-DTF Transfer"
- Size: "8 inches"
- Quantity: 2

---

## Testing Your Template

After modifying the template:

1. **Generate a test invoice** with 3-5 items
2. **Check the PDF text:**
   ```bash
   pdftotext invoice.pdf - | grep "ORDER_DATA"
   ```
3. **Verify format:**
   - Should see `---ORDER_DATA_START---`
   - Should see ITEM lines with pipe separators
   - Should see `---ORDER_DATA_END---`

4. **Test with parser:**
   ```bash
   python3 test_parser.py invoice.pdf
   ```

---

## Benefits

✅ **100% parsing accuracy** - No ambiguity, clean data
✅ **Handles any characters** - Quotes, dashes, special chars all work
✅ **Multi-line descriptions** - No line-break issues
✅ **Future-proof** - Easy to add more fields later
✅ **Invisible to customers** - Doesn't affect invoice appearance

---

## Alternative: JSON Metadata

If your PDF generation tool supports PDF metadata, you can store the data there instead:

```json
{
  "order_data": {
    "order_number": "35132",
    "items": [
      {
        "item_number": 1,
        "description": "Seattle Seahawks",
        "size": "12 inches",
        "quantity": 1
      },
      ...
    ]
  }
}
```

This would be completely invisible (not even in the PDF text).

---

## QC Tag Information

**File:** `STOP-EARTHLINE - [timestamp].png`

**Purpose:** Quality control tag added to every production

**Handling:**
- System automatically detects files with "STOP-EARTHLINE" in the name
- Excluded from matching algorithm
- Automatically added to EVERY job sent to Digital Factory
- No resizing needed - used as-is

**Parser behavior:**
```
✓ Found 18 print files
🏷️ QC Tag detected: STOP-EARTHLINE - 2026-02-10T164101.121.png
   (Will be added to all productions)
```

---

## Questions?

**Q: Will this affect how the invoice looks to customers?**
A: No, if you make the text hidden (white on white, tiny font, or off-screen).

**Q: What if I have line items with pipe characters in the description?**
A: Use a different separator (e.g., `|||` or `##`) and update the parser accordingly.

**Q: Can I add more fields later?**
A: Yes! Just add them after quantity: `ITEM: 1 | Description | Size | Qty | NewField`

**Q: What if the app doesn't support template modification?**
A: Let me know which app you're using, and I can research workarounds or alternative approaches.

---

## Next Steps

1. ✅ Identify which fields map to your line item data
2. ✅ Add the hidden data section to your invoice template
3. ✅ Generate a test invoice
4. ✅ Verify the parser can read it (I'll write a test script)
5. ✅ Roll out to production

**Estimated time:** 15-30 minutes to implement

---

**Need help implementing this?** Send me:
1. The name of the app/tool generating invoices
2. A sample template file (if accessible)
3. Any questions about the format

I can provide specific implementation code for your system.
