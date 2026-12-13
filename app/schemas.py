from datetime import date
from typing import Literal

from pydantic import BaseModel, Field


class TransactionCreate(BaseModel):
    type: Literal["expense", "income"]
    category: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)
    description: str | None = None
    payment_method: str | None = None
    transaction_date: date

class BudgetCreate(BaseModel):
    category: str = Field(..., min_length=1)
    amount: float = Field(..., gt=0)