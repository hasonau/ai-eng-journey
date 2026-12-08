from datetime import date
from decimal import Decimal

from pydantic import BaseModel, Field
from rich import print
from rich.traceback import install

install()

class Receipt(BaseModel):
    name : str
    date : date
    amount : Decimal = Field(gt=0)
    category: list[str]


receipt = Receipt(
    name="hasona",
    date=date.today(),
    amount=Decimal("23.3"),
    category=["Groceries"]
)

print(receipt)
print("-------------------------------------------")
print(type(receipt))
print("------------------------------------------------------------------------------------")
print(receipt.model_dump())
print("-------------------------------------------")
print("-------------------------------------------")
