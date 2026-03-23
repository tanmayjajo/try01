from dataclasses import dataclass, field
from typing import List, Optional


@dataclass
class Expense:
    date: str
    description: str
    category: str
    amount: float
    currency: str
    paid_by: str
    split_with: List[str]
    my_share: float
    raw_message: str
    logged_at: str
    is_expense: bool
    uncertain: bool

    @classmethod
    def from_dict(cls, data: dict) -> "Expense":
        # Build an Expense from a raw dict, safely handling None values from Claude
        return cls(
            date=data.get("date") or "",
            description=data.get("description") or "",
            category=data.get("category") or "Other",
            amount=float(data.get("amount") or 0),
            currency=data.get("currency") or "INR",
            paid_by=data.get("paid_by") or "me",
            split_with=data.get("split_with") or [],
            my_share=float(data.get("my_share") or 0),
            raw_message=data.get("raw_message") or "",
            logged_at=data.get("logged_at") or "",
            is_expense=bool(data.get("is_expense", True)),
            uncertain=bool(data.get("uncertain", False)),
        )
