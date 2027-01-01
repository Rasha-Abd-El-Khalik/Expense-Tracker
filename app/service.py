from datetime import date
from uuid import uuid4

from app.llm import LLMError, extract_expenses
from app.schemas import SavedExpense, UserInput
from app.storage import StorageError, save_expenses

# Expenses still waiting for an amount, one entry per technician
PENDING: dict[str, dict] = {}


def build_context(pending: dict) -> str:
    parts = []
    if pending["missing"]:
        items = "; ".join(
            item.model_dump_json(exclude={"amount"}) for item in pending["missing"]
        )
        parts.append(f"These expenses are still waiting for an amount: {items}.")
    if pending["unclear"]:
        parts.append(
            f"This earlier message was unclear and nothing was saved from it: {pending['unclear']}. "
            "If the new message completes it, combine both and set answers_unclear to true."
        )
    parts.append(
        f"You asked: {pending['question']} "
        "If the new message is about something else, return only the new expenses. "
        "If the user wants to cancel what is waiting, set cancel_pending to true "
        "and do not return it."
    )
    return " ".join(parts)


def handle_message(user_input: UserInput) -> str:
    pending = PENDING.get(user_input.technician_id)
    context = build_context(pending) if pending else None

    try:
        result = extract_expenses(user_input, context)
    except LLMError as e:
        return str(e)

    cancelled = []
    if pending and result.cancel_pending:
        cancelled = [f"Cancelled: {item.category}" for item in pending["missing"]]
        if pending["unclear"]:
            cancelled.append(f"Cancelled: {pending['unclear']}")
        PENDING.pop(user_input.technician_id, None)
        pending = None

    if not result.expenses:
        if cancelled:
            return "\n".join(cancelled)
        if pending and pending["missing"]:
            names = ", ".join(item.category for item in pending["missing"])
            return f"Nothing was saved. I still need the amount for: {names}."
        # Remember the message so the answer to the question can complete it
        if result.question and user_input.text:
            PENDING[user_input.technician_id] = {
                "missing": [],
                "question": result.question,
                "unclear": user_input.text,
            }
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

    # Keep old pending expenses that the new message did not mention
    question = result.question if missing else None
    if pending:
        returned = {item.category for item in result.expenses}
        kept = [item for item in pending["missing"] if item.category not in returned]
        if kept:
            missing += kept
            question = question or pending["question"]

    unclear = None
    if pending and pending["unclear"] and not result.answers_unclear:
        unclear = pending["unclear"]
        question = question or pending["question"]

    if missing or unclear:
        PENDING[user_input.technician_id] = {"missing": missing, "question": question, "unclear": unclear}
    else:
        PENDING.pop(user_input.technician_id, None)

    lines = cancelled + [f"Saved: {item.category} {item.amount:g} EGP" for item in complete]
    lines += [f"NOT saved (amount missing): {item.category}" for item in missing]
    if unclear:
        lines.append(f"Still waiting: {unclear}")

    if missing or unclear:
        lines.append(question or "How much did you pay?")

    return "\n".join(lines)