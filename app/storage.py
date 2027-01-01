import csv

from app.config import DATA_PATH
from app.schemas import SavedExpense

FIELDS = list(SavedExpense.model_fields)


class StorageError(Exception):
    pass


def save_expenses(expenses: list[SavedExpense]) -> None:
    try:
        DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
        write_header = not DATA_PATH.exists() or DATA_PATH.stat().st_size == 0

        with DATA_PATH.open("a", newline="", encoding="utf-8-sig") as file:
            writer = csv.DictWriter(file, fieldnames=FIELDS)
            if write_header:
                writer.writeheader()
            writer.writerows(expense.model_dump(mode="json") for expense in expenses)
    except OSError as e:
        raise StorageError("Could not save your expenses. Please send them again.") from e


def load_expenses() -> list[dict]:
    if not DATA_PATH.exists():
        return []

    try:
        with DATA_PATH.open(newline="", encoding="utf-8-sig") as file:
            return list(csv.DictReader(file))
    except OSError as e:
        raise StorageError("Could not read the saved expenses.") from e