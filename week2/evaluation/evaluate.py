import json
import os
from datetime import date as Date
from decimal import Decimal
from pathlib import Path
from typing import Any

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field, ValidationError
from rich import print
from rich.traceback import install

install()

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR.parent.parent / ".env")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))


class Receipt(BaseModel):
    name: str | None = None
    date: Date | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    category: list[str]


# Load test data
with open(BASE_DIR / "receipts.json", encoding="utf-8") as file:
    receipts = json.load(file)

with open(BASE_DIR / "expected_outputs.json", encoding="utf-8") as file:
    expected_outputs = json.load(file)


instructions = """
Extract these fields from the receipt:
1. name: Merchant or business name.
2. date: Receipt date in YYYY-MM-DD format.
3. amount: Final amount paid, not subtotal or tax.
4. category: Purchase category as a list of strings.

Rules:
- Never invent information.
- If information is missing or ambiguous, return null.
- Never use an empty string or zero for missing values.
- If the date is invalid, return null.
- If the final amount cannot be determined, return null.
- If a numeric date is ambiguous (e.g. 04/05/2026)
  and its date format cannot be established, return null.
- Extract the amount only when the receipt explicitly states the final amount paid or total.
- Do not calculate the amount using subtotal, tax, discount, or individual item prices.
- If no explicit final total is shown, return null.
- Classify the purchased items based on their contents.
- Examples:
  groceries: food, milk, rice, vegetables.
  electronics: phones, computers, electronic devices, chargers.
  accessories: peripherals and add-ons such as USB hubs, wireless mice,
               laptop stands, cables, and device cases.
  food: prepared meals and restaurant purchases.
  household: cleaning supplies and home products.
  clothing: shirts, jeans, shoes.
  personal care: soap, toothpaste, hygiene products.

- A receipt may have multiple applicable categories.
- Return every category that meaningfully describes the purchased items.
- Use electronics for electronic devices and equipment.
- Use accessories for peripherals and add-ons used with other devices.
- An item may belong to both electronics and accessories when both
  descriptions apply.
- Return an empty array only when the category genuinely cannot be determined.

One very important detail : electronics means : "Devices and electronic equipment",
                            Accessories means : "Add-ons and peripherals used with devices."
                            - Both: If an item qualifies as both, assign both categories.
        Examples of items belonging to both categories:
            - USB-C hubs: electronics and accessories.
            - Wireless mice: electronics and accessories.
            - Chargers: electronics and accessories.
            - Earbuds: electronics and accessories.

            Laptop stands: accessories only.

"""

response_format: Any = {
    "type": "json_schema",
    "json_schema": {
        "name": "receipt",
        "strict": True,
        "schema": {
            "type": "object",
            "properties": {
                "name": {"type": ["string", "null"]},
                "date": {"type": ["string", "null"]},
                "amount": {"type": ["number", "null"]},
                "category": {"type": "array", "items": {"type": "string"}},
            },
            "required": ["name", "date", "amount", "category"],
            "additionalProperties": False,
        },
    },
}

model = "openai/gpt-oss-120b"

results = []

for item in receipts:
    receipt_id = item["id"]

    expected = next(output for output in expected_outputs if output["id"] == receipt_id)

    prompt = f"""
    {instructions}

    Receipt:
    {item["text"]}
    """

    try:
        response = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.3,
            reasoning_effort="low",
            max_completion_tokens=400,
            response_format=response_format,
        )

        answer = response.choices[0].message.content

        if answer is None:
            raise ValueError("LLM returned no content")

        extracted_data = json.loads(answer)
        extracted = Receipt.model_validate(extracted_data)

        actual = extracted.model_dump(mode="json")

        expected_values = {key: value for key, value in expected.items() if key != "id"}

        if actual["amount"] is not None:
            actual["amount"] = Decimal(actual["amount"])

        if expected_values["amount"] is not None:
            expected_values["amount"] = Decimal(str(expected_values["amount"]))

        correct = actual == expected_values

        classification = "Valid" if correct else "Valid-but-wrong"

        results.append(
            {
                "id": receipt_id,
                "schema_valid": True,
                "correct": correct,
                "classification": classification,
                "expected": expected_values,
                "actual": actual,
            }
        )

    except (ValueError, json.JSONDecodeError, ValidationError) as error:
        results.append(
            {
                "id": receipt_id,
                "schema_valid": False,
                "correct": False,
                "classification": "Invalid",
                "error": str(error),
            }
        )


print("\n[bold]EVALUATION RESULTS[/bold]\n")

for result in results:
    print(result)

print("\n[bold]SUMMARY[/bold]")
print(f"Total receipts: {len(results)}")
print(f"Valid: {sum(r['classification'] == 'Valid' for r in results)}")
print(
    f"Valid-but-wrong: {sum(r['classification'] == 'Valid-but-wrong' for r in results)}"
)
print(f"Invalid: {sum(r['classification'] == 'Invalid' for r in results)}")
