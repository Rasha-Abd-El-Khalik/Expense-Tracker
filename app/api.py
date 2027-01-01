from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from pydantic import ValidationError

from app.schemas import UserInput
from app.service import handle_message
from app.storage import StorageError, load_expenses

app = FastAPI()
@app.post("/expenses")
def create_expense(
    technician_id: str = Form(...),
    text: str | None = Form(None),
    images: list[UploadFile] = File(default=[]),
):
    try:
        user_input = UserInput(
            technician_id=technician_id,
            text=text,
            images=[image.file.read() for image in images],
        )
    except ValidationError as e:
        raise HTTPException(status_code=422, detail="Write a message or attach a receipt image.") from e

    return {"reply": handle_message(user_input)}
@app.get("/expenses")
def get_expenses():
    try:
        return {"expenses": load_expenses()}
    except StorageError as e:
        raise HTTPException(status_code=500, detail=str(e)) from e


@app.get("/health")
def health_check():
    return {"status": "ok"}