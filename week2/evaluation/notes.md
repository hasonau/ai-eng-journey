# Receipt Extractor — Evaluation Notes

## 1. Objective

Evaluate the receipt extractor using 10 test receipts to assess:

- Structured output validity.
- Extraction accuracy.
- Handling of missing and ambiguous information.
- Category classification consistency.

## 2. Evaluation Setup

Three files were used:

- `receipts.json` — test receipt data.
- `expected_outputs.json` — manually defined expected results (ground truth).
- `evaluate.py` — runs extraction, validates output, and compares actual results against expected results.

Each result was classified as:

- **Valid:** Schema is valid and extracted values match expected values.
- **Valid-but-wrong:** Schema is valid, but one or more extracted values are incorrect.
- **Invalid:** JSON parsing or Pydantic validation fails.

## 3. Evaluation Iterations

| Iteration                     |       Result | Main finding                                                        |
| ----------------------------- | -----------: | ------------------------------------------------------------------- |
| Initial baseline              |   8/10 (80%) | Ambiguous date and category classification issues                   |
| Date and amount improvements  |   9/10 (90%) | Model inferred a total when none was explicitly printed             |
| Category policy clarification |   9/10 (90%) | Overlapping category definitions caused inconsistent classification |
| Explicit category examples    | 10/10 (100%) | All test cases matched expected outputs                             |

## 4. Problems Identified and Solutions

### A. Ambiguous dates

**Problem:** The model interpreted `04/05/2026` as a definite date.

**Solution:** Added an instruction to return `null` when a numeric date is ambiguous and its format cannot be established.

### B. Inferred final amount

**Problem:** The model calculated the final amount using subtotal and tax, even though the receipt did not explicitly show a final total.

**Solution:** Added instructions to extract the amount only when the receipt explicitly states the final amount paid or total. The model must not calculate it from other figures.

### C. Inconsistent category classification

**Problem:** The model inconsistently classified electronic products and accessories.

**Root cause:** Category definitions overlapped, and the prompt did not sufficiently explain when multiple categories should apply.

**Solution:** Clarified the category taxonomy and added explicit examples.

Final category policy:

- **Electronics:** Devices and electronic equipment.
- **Accessories:** Add-ons and peripherals used with devices.
- **Both:** Items qualifying under both categories receive both labels.

Examples:

| Item           | Expected categories      |
| -------------- | ------------------------ |
| Charger        | electronics, accessories |
| Earbuds        | electronics, accessories |
| USB-C hub      | electronics, accessories |
| Wireless mouse | electronics, accessories |
| Laptop stand   | accessories              |

## 5. Key Learnings

1. Valid structured output does not guarantee correct extraction.
2. Pydantic validates data structure and types, not semantic correctness.
3. Ground truth is necessary to evaluate extraction accuracy.
4. Mathematically correct answers can still violate extraction requirements.
5. Ambiguous instructions can produce inconsistent model behaviour.
6. Prompt improvements should address root causes rather than individual outputs.
7. When classification policies change, expected outputs must be updated accordingly.
8. A perfect score on a small test set does not guarantee production reliability.

## 6. Final Results

- Total test receipts: 10
- Valid: 10
- Valid-but-wrong: 0
- Invalid: 0
- Accuracy on this test set: 100%

**Important:** This result represents performance on these 10 test cases only. More diverse, unseen receipts are needed to assess generalization and reliability.

## 7. Final Status

**Section 3 — Evaluation and Reliability Testing: Completed**

The receipt extractor was evaluated against 10 test cases. Identified issues were investigated, prompt instructions were refined, and the final evaluation passed all 10 cases.
