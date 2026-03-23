import gspread

from models.expense import Expense


def append_expense(worksheet: gspread.Worksheet, expense: Expense) -> int:
    # Append one expense as a row in column order A–J; returns the row number written
    row = [
        expense.date,                       # A: date
        expense.description,                # B: description
        expense.category,                   # C: category
        expense.amount,                     # D: amount
        expense.currency,                   # E: currency
        expense.paid_by,                    # F: paid_by
        ",".join(expense.split_with),       # G: split_with (comma-joined)
        expense.my_share,                   # H: my_share
        expense.raw_message,                # I: raw_message
        expense.logged_at,                  # J: logged_at
    ]
    result = worksheet.append_row(row, value_input_option="USER_ENTERED")

    # Parse the row number from the API response range string e.g. "Expenses!A7:J7"
    try:
        updated_range = result.get("updates", {}).get("updatedRange", "")
        row_num = int(updated_range.split("A")[1].split(":")[0])
    except (IndexError, ValueError, AttributeError):
        row_num = -1

    return row_num


def delete_last_row(worksheet: gspread.Worksheet) -> bool:
    # Delete the bottom-most data row (used by /undo); returns False if the sheet has no data rows
    all_values = worksheet.get_all_values()
    if len(all_values) <= 1:  # only header or completely empty
        return False
    last_row_index = len(all_values)  # 1-indexed; includes header row
    worksheet.delete_rows(last_row_index)
    return True
