import json
import os
from datetime import date as Date
from decimal import Decimal
from pathlib import Path

from dotenv import load_dotenv
from groq import Groq
from pydantic import BaseModel, Field
from rich import print
from rich.traceback import install

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

client = Groq(api_key=os.getenv("GROQ_API_KEY"))

install()


class Receipt(BaseModel):
    name: str
    date: Date | None = None
    amount: Decimal | None = Field(default=None, gt=0)
    category: list[str]


instructions = """
        You are an assistant who will send back a very sepcific strucutere,which goes like,
        1. name: Extract the merchant or business name.
        2. date: Extract the receipt date.
        3. amount: Extract the final amount paid, not the subtotal or tax.
        4. category: Identify the purchase category (e.g., groceries, food, electronics).
        now that you know what to extract,remember two Rules:
        "
        - Never invent information that isn't present in the receipt.
        - If information is missing or ambiguous, don't guess.
        "
        """

reciept_text = """ Usama Kariaana Store
                Date: 2026-12-10

                Milk              $3.50
                Bread             $2.00
                Eggs              $4.50

                Subtotal:        $10.00
                Tax:               $0.80
                Total:            $10.80

                Thank you for shopping! """
incomplete_data = """
        CITY MART

        Milk                 $3.50
        Bread                $2.00
        Eggs                 $4.50

        Subtotal:           $10.00
        Tax:                  $0.80

        Thank you for shopping!
"""
another_text = """
QUICK SHOP
Branch #04 — Lahore

Date: 2026-14-45
Receipt No: QS-9081

Item                  Amount
Cooking Oil           Rs. 850
Sugar                 Rs. 180
Rice                  Rs. 620

Subtotal:             Rs. 1,650
Discount:             Rs. 100
Tax:                  Rs. 75
TOTAL PAID:           Rs. 1,625

Customer Copy
Thank you for shopping!
Visit us again.
"""

receipts = [reciept_text, incomplete_data, another_text]

prompt = f""" {instructions}  
            Reciept Text : "{reciept_text}"      
"""
# print("prompt is : " + prompt)


model = "openai/gpt-oss-120b"
for receipt_text in receipts:
    prompt = f"""
    {instructions}

    Receipt Text:
    {receipt_text}
    """

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.3,
        reasoning_effort="low",
        max_completion_tokens=400,
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "receipt",
                "strict": True,
                "schema": {
                    "type": "object",
                    "properties": {
                        "name": {"type": "string"},
                        "date": {"type": ["string", "null"]},
                        "amount": {"type": ["number", "null"]},
                        "category": {"type": "array", "items": {"type": "string"}},
                    },
                    "required": ["name", "date", "amount", "category"],
                    "additionalProperties": False,
                },
            },
        },
    )

    receipt_answer = response.choices[0].message.content

    if receipt_answer is None:
        raise ValueError("LLM returned no content")

    receipt_data = json.loads(receipt_answer)

    print(receipt_data)

    receipt = Receipt.model_validate(receipt_data)

    print(receipt)
