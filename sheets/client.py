import json

import gspread

from config import GOOGLE_SERVICE_ACCOUNT_JSON, GOOGLE_SERVICE_ACCOUNT_FILE

# Column headers written when a new Expenses tab is auto-created
SHEET_HEADERS = [
    "date", "description", "category", "amount", "currency",
    "paid_by", "split_with", "my_share", "raw_message", "logged_at",
]


def _get_client() -> gspread.Client:
    # Build an authenticated gspread client from env var JSON string or a local file
    if GOOGLE_SERVICE_ACCOUNT_JSON:
        info = json.loads(GOOGLE_SERVICE_ACCOUNT_JSON)
        return gspread.service_account_from_dict(info)
    return gspread.service_account(filename=GOOGLE_SERVICE_ACCOUNT_FILE)


def get_worksheet(sheet_id: str, tab_name: str = "Expenses") -> gspread.Worksheet:
    # Return the named worksheet; create it with headers if it does not exist yet
    gc = _get_client()
    spreadsheet = gc.open_by_key(sheet_id)
    try:
        return spreadsheet.worksheet(tab_name)
    except gspread.WorksheetNotFound:
        ws = spreadsheet.add_worksheet(title=tab_name, rows=1000, cols=10)
        ws.append_row(SHEET_HEADERS)
        return ws
