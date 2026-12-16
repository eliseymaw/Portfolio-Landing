# The OCR read a valid SKU. It picked the wrong lamp.

An order for an amber lamp came back from OCR with the code `LP-0214`. That code existed in the catalog. It belonged to a blue lamp.

The original was `LP-O214`. The letter O had become a zero. A catalog lookup would have let the blue lamp straight into a draft quote.

## What the importer actually saw

The test ran Windows OCR locally in US English on a two-column PNG of 16 synthetic items. Six pairs of codes differed by one easily confused character. Four other items served as controls. This was a deliberately difficult test, so the counts below say nothing about typical OCR accuracy.

The test assigned each recognized word to a cell by the center of its bounding box. It used the known table layout, with no character repairs. Each row ran as a separate one-item order. Otherwise, a duplicate check could catch two rows that collapsed onto the same code and mask the lookup problem.

| Printed code | OCR code | OCR description | Product found by code |
|---|---|---|---|
| `LP-O214` | `LP-0214` | Amber lamp | Blue lamp |
| `DR-I075` | `DR-1075` | Outdoor driver | Indoor driver |

Two other codes came back with stray spaces and underscores. Those were easy to catch. Neither existed in the catalog.

## One assertion worth keeping

For a scanned order, require both fields before accepting a match. Keep the original reading available for review. Here is the smallest version of the check.

```python
catalog = {"LP-O214": "Amber lamp", "LP-0214": "Blue lamp"}

def select_sku(code, description):
    key = (code or "").strip().upper()
    name = (description or "").strip().casefold()
    if key in catalog and name and catalog[key].casefold() == name:
        return key
    return None

assert select_sku("LP-0214", "Amber lamp") is None
```

| Policy | Correct picks | Wrong picks | Sent to review |
|---|---:|---:|---:|
| Use the code alone | 12 | 2 | 2 |
| Require agreement with the description | 12 | 0 | 4 |

The extra check cost two more reviews. Both were orders that would otherwise have quoted the wrong item. The same 16 inputs produced the same decisions in a separate Python quote engine when run once with descriptions and once without them.

That engine accepts a known SKU on its own for structured orders. If OCR drops the description, passing an empty string silently restores that behavior. Reject the missing field at the OCR boundary. And if both fields describe the same wrong item, this check cannot help. Keep the source image linked to the draft.

*AI was used to generate this sample and its test harness. The OCR readings and decisions came from local runs on synthetic data. No customer documents were used.*
