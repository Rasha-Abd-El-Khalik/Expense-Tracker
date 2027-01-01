# Expense Tracker

A chat app that records technician expenses. Write a message in Arabic or attach a receipt image, and Gemini extracts the expenses and saves them.

## Features

- Extracts several expenses from one message, from text or PNG/JPEG receipts.
- Categories: `fuel`, `parking`, `spare_parts`, `meals`, `other`.
- Never saves an expense without an amount. It keeps it pending and asks again until you send the amount or cancel.
- Cancels pending expenses when you ask, for example `الغي` or `لا خلاص`.
- Retries temporary AI service errors.
- Shows the saved expenses and their total.

## Tech stack

Python 3.11+, FastAPI, Streamlit, Google Gemini (`google-genai`), Pydantic, CSV storage, uv.

## Setup

```bash
git clone https://github.com/Rasha-Abd-El-Khalik/Expense-Tracker.git
cd Expense-Tracker
uv sync
```

Copy `.env.example` to `.env` and fill it in:

```env
GEMINI_API_KEY=your_key_here
GEMINI_MODEL_ID=gemini-3.5-flash-lite
```

## Run

Start the API in one terminal:

```bash
uv run uvicorn app.api:app
```

Start the UI in a second terminal:

```bash
uv run streamlit run ui/streamlit_app.py
```

Open the URL that Streamlit prints, enter a technician ID in the sidebar, and send an expense.

## Example

| You send         | The app does                                  |
| ---------------- | --------------------------------------------- |
| `ركنت`           | Keeps parking pending and asks for the amount |
| `دفعت 150 بنزين` | Saves fuel, then asks about parking again     |
| `100`            | Saves parking                                 |

A sample receipt is available in `tests/test_receipt.png`.

## API

| Method | Path        | Description                                    |
| ------ | ----------- | ---------------------------------------------- |
| POST   | `/expenses` | Form fields: `technician_id`, `text`, `images` |
| GET    | `/expenses` | All saved expenses                             |
| GET    | `/health`   | Health check                                   |

## Project structure

```text
Expense-Tracker/
├── app/
│   ├── __init__.py
│   ├── api.py            FastAPI endpoints
│   ├── config.py         Settings
│   ├── llm.py            Gemini extraction
│   ├── schemas.py        Data models
│   ├── service.py        Message handling and pending expenses
│   └── storage.py        CSV read and write
├── src/
│   └── expense_tracker/
│       └── __init__.py   Default uv entry point (not used by the app)
├── tests/
│   └── test_receipt.png  Sample receipt
├── ui/
│   └── streamlit_app.py  Chat and saved expenses pages
├── .env.example
├── .gitignore
├── .python-version
├── pyproject.toml
├── README.md
└── uv.lock
```

Expenses are saved to `data/expenses.csv`.

## Limitations

- No authentication. Anyone who can reach the API can read all expenses.
- Pending expenses are kept in memory and are lost when the server restarts.
- There are no automated tests yet.
