from pydantic import BaseModel, Field,model_validator
from typing import Literal
from datetime import date

Category = Literal["fuel", "parking", "spare_parts", "meals", "other"]
class ExtractedExpense(BaseModel):
    amount: float | None = Field(description="The amount paid. Return null if it is missing or unclear. Never guess or estimate it.")
    category: Category=Field(..., description="The category of the expense.")
    description: str| None = Field( max_length=100, description="A brief description of the expense. Maximum length is 100 characters.")
    expense_date: date| None = Field( description="The date of the expense. Return null if no date is mentioned. Never guess it.")

class SavedExpense(BaseModel):
   technician_id: str
   message_id: str
   amount: float = Field(gt=0)
   category: Category
   description: str | None
   expense_date: date

class ExtractionResult(BaseModel):
    expenses: list[ExtractedExpense]
    question: str | None = Field(description="Question in Egyptian Arabic if anything is unclear.")
    answers_unclear: bool = Field(description="True only if the new message completes the earlier unclear message given in the context.")
    cancel_pending: bool = Field(description="True only if the user asks to cancel or forget the expenses waiting for an amount.")

class UserInput(BaseModel):
    technician_id: str=Field(..., description="Unique identifier for the technician." ,min_length=1)
    text: str | None = None
    images: list[bytes] = Field(default_factory=list)

    @model_validator(mode="after")
    def check_text_or_image(self):
        has_text = bool(self.text and self.text.strip())
        if not has_text and not self.images:
            raise ValueError("Write a message or attach a receipt image.")
        return self