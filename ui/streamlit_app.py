import httpx
import streamlit as st

API_URL = "http://127.0.0.1:8000"
# Must be longer than all the model retries on the server
TIMEOUT_SECONDS = 120


def show_text(text: str) -> None:
    """Show plain text and keep its line breaks."""
    st.text(text)


def send_expense(technician_id: str, text: str, images: list) -> tuple[bool, str]:
    """Send a message to the API. Returns (got_reply, message)."""
    data = {"technician_id": technician_id}
    if text:
        data["text"] = text
    files = [("images", (image.name, image.getvalue(), image.type)) for image in images]

    try:
        response = httpx.post(
            f"{API_URL}/expenses",
            data=data,
            files=files or None,
            timeout=TIMEOUT_SECONDS,
        )
        response.raise_for_status()
        return True, response.json()["reply"]
    except httpx.ConnectError:
        return False, "The server is not running. Nothing was saved, please try again later."
    except httpx.HTTPStatusError as e:
        if e.response.status_code == 422:
            return False, "Nothing was saved. Write a message or attach a receipt image."
        return False, "Something went wrong. Check Saved expenses before sending again."
    except (httpx.HTTPError, ValueError, KeyError):
        # The request may have reached the server, so do not claim nothing was saved
        return False, "No clear answer from the server. Check Saved expenses before sending again."


def chat_page(technician_id: str) -> None:
    st.title("Send an expense")

    if "messages" not in st.session_state:
        st.session_state.messages = []

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            if message.get("error"):
                st.error(message["text"])
            else:
                show_text(message["text"])
            for image in message.get("images", []):
                st.image(image, width=200)

    if not technician_id:
        st.info("Enter your technician ID in the sidebar to start.")

    prompt = st.chat_input(
        "Write an expense or attach a receipt",
        accept_file="multiple",
        file_type=["png", "jpg", "jpeg"],
        disabled=not technician_id,
    )
    if not prompt:
        return

    text = prompt.text.strip()
    images = list(prompt.files)
    st.session_state.messages.append(
        {"role": "user", "text": text, "images": [image.getvalue() for image in images]}
    )

    with st.spinner("Reading your expense..."):
        got_reply, reply = send_expense(technician_id, text, images)

    st.session_state.messages.append(
        {"role": "assistant", "text": reply, "error": not got_reply}
    )
    st.rerun()


def saved_page() -> None:
    st.title("Saved expenses")

    try:
        response = httpx.get(f"{API_URL}/expenses", timeout=10)
        response.raise_for_status()
        expenses = response.json()["expenses"]
    except (httpx.HTTPError, ValueError, KeyError):
        st.error("Could not load the expenses. Make sure the server is running, then refresh.")
        return

    if not expenses:
        st.info("No expenses saved yet.")
        return

    total = sum(float(expense["amount"]) for expense in expenses)
    st.metric("Total (EGP)", f"{total:,.2f}")
    st.dataframe(expenses, hide_index=True)


st.set_page_config(page_title="Tareeq Expenses", page_icon="🧾")

page = st.sidebar.radio("Page", ["Send an expense", "Saved expenses"])
technician_id = st.sidebar.text_input("Technician ID").strip()

if page == "Send an expense":
    chat_page(technician_id)
else:
    saved_page()