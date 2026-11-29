from datetime import date, datetime
from typing import Generic, Literal, TypeVar

from pydantic import BaseModel, ConfigDict, Field, model_validator

ID = int


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class BookInput(Input):
    title: str = Field(min_length=1, max_length=1000)
    authors: str = Field(min_length=1, max_length=1000)
    isbn: str | None = Field(default=None, max_length=100)
    isbn13: str | None = Field(default=None, max_length=100)
    publication_year: float | None = None
    language_code: str | None = Field(default=None, max_length=20)
    average_rating: float | None = Field(default=None, ge=0, le=5)
    image_url: str | None = Field(default=None, max_length=2000)


class Book(BookInput):
    id: int
    source_book_id: int | None
    total_copies: int
    available_copies: int


class MemberInput(Input):
    name: str = Field(min_length=1, max_length=200)
    email: str = Field(min_length=3, max_length=254, pattern=r"^[^\s@]+@[^\s@]+\.[^\s@]+$")
    active: bool = True


class Member(MemberInput):
    id: int


class LocationInput(Input):
    name: str = Field(min_length=1, max_length=200)
    kind: Literal["branch", "mobile", "community"]
    address: str = Field(default="", max_length=1000)


class Location(LocationInput):
    id: int


class CopyInput(Input):
    book_id: int = Field(gt=0)
    barcode: str = Field(min_length=1, max_length=100)
    location_id: int = Field(gt=0)


class CopyCondition(Input):
    condition: Literal["circulating", "lost", "retired"]


class Copy(CopyInput):
    id: int
    condition: Literal["circulating", "lost", "retired"]
    status: Literal["available", "on_loan", "lost", "retired"]


class LoanInput(Input):
    copy_id: int = Field(gt=0)
    member_id: int = Field(gt=0)
    due_date: date


class ReturnInput(Input):
    location_id: int = Field(gt=0)


class Loan(LoanInput):
    id: int
    checked_out_at: datetime
    returned_at: datetime | None
    checkout_location_id: int
    return_location_id: int | None
    status: Literal["active", "overdue", "returned"]


class TransferInput(Input):
    copy_id: int = Field(gt=0)
    to_location_id: int = Field(gt=0)


class Transfer(TransferInput):
    id: int
    from_location_id: int
    transferred_at: datetime


class StopInput(Input):
    mobile_location_id: int = Field(gt=0)
    community_location_id: int = Field(gt=0)
    starts_at: datetime
    ends_at: datetime
    notes: str = Field(default="", max_length=2000)

    @model_validator(mode="after")
    def valid_window(self):
        if self.starts_at.tzinfo is None or self.ends_at.tzinfo is None:
            raise ValueError("Stop times must include a timezone, such as Z or -06:00.")
        if self.ends_at <= self.starts_at:
            raise ValueError("ends_at must be later than starts_at.")
        return self


class Stop(StopInput):
    id: int


class Health(BaseModel):
    status: str
    database: str


T = TypeVar("T")


class Page(BaseModel, Generic[T]):
    items: list[T]
    total: int
    limit: int
    offset: int
