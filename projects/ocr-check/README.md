# Replaying an OCR collision

Read **OCR-and-the-wrong-lamp.pdf** for the one-page write-up or **sample.md** for the editable text.

## Repeat the decisions

Use Python 3.10 or later. These commands use only the standard library, work offline and leave the capture intact.

```sh
python -B replay.py
python -B -m unittest -v
```

The first command reads the raw words and their bounding boxes from `words.json`. It locates each word in the known two-column layout, joins words within each cell from left to right and compares two policies. The catalog comes from `items.csv`. The row position supplies the expected answer only after both policies have made their decisions. Compare your results with `report.json`.

The tests cover all 16 independent inputs and isolate one collision in a two-product catalog. They also exercise missing fields, unknown codes and a pair of mutually consistent wrong fields. Two fields can agree and still identify the wrong item.

| Policy | Correct | Wrong | Review |
|---|---:|---:|---:|
| SKU alone | 12 | 2 | 2 |
| Require code and description to agree | 12 | 0 | 4 |

These are deliberately chosen synthetic cases. The controls and six pairs of similar-looking codes share a single rendered image. Each row represents a separate one-unit order for an in-stock item. This isolates identification from multi-line checks such as duplicate detection.

The two collisions were found by filtering for successful lookups whose returned code differed from the printed one. They occurred on rows 1 and 3. The fourteenth and fifteenth codes included spurious spaces and underscores. Every recognized description survived intact.

## Optional fresh OCR run

The saved capture was generated locally with Python 3.13.15, Pillow 12.3.0, Arial, Windows 10.0.26300 and the Windows English (US) OCR model. `Recognize.cs` uses the Windows Runtime OCR API. No documents are transmitted.

Work in a **copy** of this folder for the next command. It overwrites the synthetic CSV, PNG and word boxes. It needs 64-bit Windows with the local .NET Framework C# compiler, installed en-US OCR support, Arial and Pillow. It temporarily builds an OCR reader from the provided C# source. The build directory is removed after recognition.

```sh
python -B fixture.py
python -B replay.py
```

Font rendering and OCR models can change the fresh readings. The regression tests target the original capture. If another system reads different characters, compare its full report with the saved one.

The original 32 decisions were also checked against a separate quote engine. The included Python replay isolates just the two policies. It does not depend on the quote engine. The sample and test code were AI-generated and verified locally with synthetic data.
