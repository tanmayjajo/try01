import json
import os
from typing import Optional

# Path to the users file, relative to this module
USERS_FILE = os.path.join(os.path.dirname(__file__), "users.json")


def _load() -> dict:
    # Read the full users dict from disk
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, "r") as f:
        return json.load(f)


def _save(data: dict) -> None:
    # Write the full users dict back to disk
    with open(USERS_FILE, "w") as f:
        json.dump(data, f, indent=2)


def get_user(telegram_id: str) -> Optional[dict]:
    # Return the user record for a given Telegram ID, or None if not registered
    return _load().get(str(telegram_id))


def register_user(telegram_id: str, sheet_id: str) -> None:
    # Create a new user entry with default budget limits and settings
    data = _load()
    data[str(telegram_id)] = {
        "telegram_id": int(telegram_id),
        "sheet_id": sheet_id,
        "timezone": "Asia/Kolkata",
        "currency": "INR",
        "budgets": {
            "Food": 5000,
            "Transport": 2000,
            "Entertainment": 3000,
            "Shopping": 4000,
            "Health": 2000,
            "Utilities": 1500,
            "Rent": 15000,
            "Other": 2000,
        },
        "_last_row": -1,
    }
    _save(data)


def save_last_row(telegram_id: str, row_num: int) -> None:
    # Store the most recently written row number to support /undo
    data = _load()
    if str(telegram_id) in data:
        data[str(telegram_id)]["_last_row"] = row_num
        _save(data)
