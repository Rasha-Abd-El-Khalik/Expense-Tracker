from datetime import date
from uuid import uuid4

from app.llm import LLMError, extract_expenses
from app.schemas import SavedExpense, UserInput
from app.storage import StorageError, save_expenses

# Expenses still waiting for an amount, one entry per technician
PENDING: dict[str, dict] = {}


def build_context(pending: dict) -> str:
    items = "; ".join(
        item.model_dump_json(exclude={"amount"}) for item in pending["missing"]
    )
    return (
        f"These expenses are still waiting for an amount: {items}. "
        f"You asked: {pending['question']} "
        "If the new message answers this, return only these expenses, with amounts. "
        "If it is about something else, return only the new expenses."
    )


def handle_message(user_input: UserInput) -> str:
    pending = PENDING.get(user_input.technician_id)
    context = build_context(pending) if pending else None

    try:
        result = extract_expenses(user_input, context)
    except LLMError as e:
        return str(e)

    if not result.expenses:
        if pending:
            names = ", ".join(item.category for item in pending["missing"])
            return f"Nothing was saved. I still need the amount for: {names}."
        return "Nothing was saved. " + (result.question or "No expenses found.")

    message_id = str(uuid4())
    complete = []
    missing = []

    for expense in result.expenses:
        if expense.amount is None or expense.amount <= 0:
            missing.append(expense)
            continue

        complete.append(
            SavedExpense(
                technician_id=user_input.technician_id,
                message_id=message_id,
                amount=expense.amount,
                category=expense.category,
                description=expense.description,
                expense_date=expense.expense_date or date.today(),
            )
        )

    if complete:
        try:
            save_expenses(complete)
        except StorageError as e:
            return str(e)

    # Old pending expenses that the new message did not mention
    dropped = []
    if pending:
        returned = {item.category for item in result.expenses}
        dropped = [item for item in pending["missing"] if item.category not in returned]

    if missing:
        PENDING[user_input.technician_id] = {"missing": missing, "question": result.question}
    else:
        PENDING.pop(user_input.technician_id, None)

    lines = [f"Saved: {item.category} {item.amount:g} EGP" for item in complete]
    lines += [f"NOT saved (amount missing): {item.category}" for item in missing]
    lines += [
        f"NOT saved: {item.category}. Send it again with its amount."
        for item in dropped
    ]

    if missing:
        lines.append(result.question or "How much did you pay?")

    return "\n".join(lines)