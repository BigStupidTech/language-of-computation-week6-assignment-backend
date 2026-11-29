import os
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Annotated, Literal

import psycopg
from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from psycopg import sql

from app.db import connect, initialize
from app.models import (
    Book, BookInput, Copy, CopyCondition, CopyInput, Health, Loan, LoanInput,
    Location, LocationInput, Member, MemberInput, Page, ReturnInput,
    Stop, StopInput, Transfer, TransferInput,
)


@asynccontextmanager
async def lifespan(app):
    initialize()
    yield


app = FastAPI(
    title="Community Library API",
    version="1.0.0",
    description="Books, members and loans, with optional traveling-library locations, transfers and stops.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=[x.strip() for x in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",") if x.strip()],
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
    allow_headers=["Content-Type"],
)


def connection():
    with connect() as db:
        yield db


DB = Annotated[psycopg.Connection, Depends(connection, scope="function")]
Limit = Annotated[int, Query(ge=1, le=100)]
Offset = Annotated[int, Query(ge=0)]
Prefix = "/api/v1"


@app.exception_handler(psycopg.errors.UniqueViolation)
async def duplicate_handler(request, exc):
    return JSONResponse(status_code=409, content={"detail": "That unique value or active loan already exists."})


@app.exception_handler(psycopg.errors.ForeignKeyViolation)
async def missing_reference_handler(request, exc):
    return JSONResponse(status_code=404, content={"detail": "The referenced book, member, copy or location does not exist."})


@app.exception_handler(psycopg.errors.CheckViolation)
async def constraint_handler(request, exc):
    return JSONResponse(status_code=422, content={"detail": "The values violate a database rule."})


def required(db, table, row_id, lock=False):
    query = sql.SQL("SELECT * FROM {} WHERE id = %s" + (" FOR UPDATE" if lock else ""))
    row = db.execute(query.format(sql.Identifier(table)), (row_id,)).fetchone()
    if row is None:
        raise HTTPException(404, f"{table.rstrip('s').capitalize()} not found.")
    return row


def insert(db, table, model):
    values = model.model_dump()
    query = sql.SQL("INSERT INTO {} ({}) VALUES ({}) RETURNING *").format(
        sql.Identifier(table), sql.SQL(",").join(map(sql.Identifier, values)),
        sql.SQL(",").join(sql.Placeholder() for _ in values),
    )
    return db.execute(query, tuple(values.values())).fetchone()


def replace(db, table, row_id, model):
    required(db, table, row_id, lock=True)
    values = model.model_dump()
    query = sql.SQL("UPDATE {} SET {} WHERE id = %s RETURNING *").format(
        sql.Identifier(table),
        sql.SQL(",").join(sql.SQL("{} = %s").format(sql.Identifier(key)) for key in values),
    )
    return db.execute(query, (*values.values(), row_id)).fetchone()


def page(db, query, params, limit, offset):
    count = db.execute("SELECT count(*) AS n FROM (" + query + ") AS results", params).fetchone()["n"]
    rows = db.execute(query + " ORDER BY id LIMIT %s OFFSET %s", (*params, limit, offset)).fetchall()
    return {"items": rows, "total": count, "limit": limit, "offset": offset}


BOOK_SELECT = """SELECT b.*,
    (SELECT count(*) FROM copies c WHERE c.book_id=b.id) AS total_copies,
    (SELECT count(*) FROM copies c WHERE c.book_id=b.id AND c.condition='circulating'
     AND NOT EXISTS (SELECT 1 FROM loans l WHERE l.copy_id=c.id AND l.returned_at IS NULL))
    AS available_copies FROM books b"""
COPY_SELECT = """SELECT c.*,
    CASE WHEN EXISTS (SELECT 1 FROM loans l WHERE l.copy_id=c.id AND l.returned_at IS NULL)
    THEN 'on_loan' WHEN c.condition='circulating' THEN 'available' ELSE c.condition END AS status
    FROM copies c"""
LOAN_SELECT = """SELECT l.*,
    CASE WHEN returned_at IS NOT NULL THEN 'returned'
    WHEN due_date < (CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::date THEN 'overdue'
    ELSE 'active' END AS status FROM loans l"""


def has_loan(db, copy_id):
    return db.execute(
        "SELECT 1 FROM loans WHERE copy_id=%s AND returned_at IS NULL", (copy_id,)
    ).fetchone() is not None


def available_copy(db, copy_id):
    copy = required(db, "copies", copy_id, lock=True)
    if copy["condition"] != "circulating" or has_loan(db, copy_id):
        raise HTTPException(409, "Copy is not available.")
    return copy


@app.get("/health", response_model=Health, tags=["System"])
def health(db: DB):
    db.execute("SELECT 1")
    return {"status": "ok", "database": "postgresql"}


@app.get(Prefix + "/books", response_model=Page[Book], tags=["Books"])
def books(db: DB, q: str | None = Query(default=None, max_length=200),
          limit: Limit = 20, offset: Offset = 0):
    query = BOOK_SELECT
    params = ()
    if q:
        query += " WHERE b.title ILIKE %s OR b.authors ILIKE %s OR b.isbn=%s OR b.isbn13=%s"
        params = (f"%{q}%", f"%{q}%", q, q)
    return page(db, query, params, limit, offset)


@app.get(Prefix + "/books/{book_id}", response_model=Book, tags=["Books"])
def book_detail(book_id: int, db: DB):
    required(db, "books", book_id)
    return db.execute(BOOK_SELECT + " WHERE b.id=%s", (book_id,)).fetchone()


@app.post(Prefix + "/books", response_model=Book, status_code=201, tags=["Books"])
def create_book(body: BookInput, db: DB):
    book = insert(db, "books", body)
    return {**book, "total_copies": 0, "available_copies": 0}


@app.put(Prefix + "/books/{book_id}", response_model=Book, tags=["Books"])
def update_book(book_id: int, body: BookInput, db: DB):
    replace(db, "books", book_id, body)
    return db.execute(BOOK_SELECT + " WHERE b.id=%s", (book_id,)).fetchone()


@app.get(Prefix + "/members", response_model=Page[Member], tags=["Members"])
def members(db: DB, limit: Limit = 20, offset: Offset = 0):
    return page(db, "SELECT * FROM members", (), limit, offset)


@app.get(Prefix + "/members/{member_id}", response_model=Member, tags=["Members"])
def member_detail(member_id: int, db: DB):
    return required(db, "members", member_id)


@app.post(Prefix + "/members", response_model=Member, status_code=201, tags=["Members"])
def create_member(body: MemberInput, db: DB):
    return insert(db, "members", body)


@app.put(Prefix + "/members/{member_id}", response_model=Member, tags=["Members"])
def update_member(member_id: int, body: MemberInput, db: DB):
    return replace(db, "members", member_id, body)


@app.get(Prefix + "/locations", response_model=Page[Location], tags=["Traveling library"])
def locations(db: DB, limit: Limit = 20, offset: Offset = 0):
    return page(db, "SELECT * FROM locations", (), limit, offset)


@app.post(Prefix + "/locations", response_model=Location, status_code=201, tags=["Traveling library"])
def create_location(body: LocationInput, db: DB):
    return insert(db, "locations", body)


@app.get(Prefix + "/copies", response_model=Page[Copy], tags=["Copies"])
def copies(db: DB, book_id: int | None = None, location_id: int | None = None,
           status: Literal["available", "on_loan", "lost", "retired"] | None = None,
           limit: Limit = 20, offset: Offset = 0):
    filters, params = [], []
    for key, value in (("book_id", book_id), ("location_id", location_id), ("status", status)):
        if value is not None:
            filters.append(key + "=%s")
            params.append(value)
    query = "SELECT * FROM (" + COPY_SELECT + ") AS inventory"
    if filters:
        query += " WHERE " + " AND ".join(filters)
    return page(db, query, tuple(params), limit, offset)


@app.post(Prefix + "/copies", response_model=Copy, status_code=201, tags=["Copies"])
def create_copy(body: CopyInput, db: DB):
    return {**insert(db, "copies", body), "status": "available"}


@app.patch(Prefix + "/copies/{copy_id}", response_model=Copy, tags=["Copies"])
def change_copy_condition(copy_id: int, body: CopyCondition, db: DB):
    required(db, "copies", copy_id, lock=True)
    if has_loan(db, copy_id):
        raise HTTPException(409, "Return the active loan before changing the copy condition.")
    db.execute("UPDATE copies SET condition=%s WHERE id=%s", (body.condition, copy_id))
    return db.execute(COPY_SELECT + " WHERE c.id=%s", (copy_id,)).fetchone()


@app.get(Prefix + "/loans", response_model=Page[Loan], tags=["Loans"])
def loans(db: DB, member_id: int | None = None, copy_id: int | None = None,
          status: Literal["active", "overdue", "returned"] | None = None,
          limit: Limit = 20, offset: Offset = 0):
    filters, params = [], []
    for key, value in (("member_id", member_id), ("copy_id", copy_id), ("status", status)):
        if value is not None:
            filters.append(key + "=%s")
            params.append(value)
    query = "SELECT * FROM (" + LOAN_SELECT + ") AS borrowing"
    if filters:
        query += " WHERE " + " AND ".join(filters)
    return page(db, query, tuple(params), limit, offset)


@app.post(Prefix + "/loans", response_model=Loan, status_code=201, tags=["Loans"])
def checkout(body: LoanInput, db: DB):
    if body.due_date < datetime.now(timezone.utc).date():
        raise HTTPException(422, "due_date cannot be before today (UTC).")
    member = required(db, "members", body.member_id, lock=True)
    if not member["active"]:
        raise HTTPException(409, "Member is inactive.")
    copy = available_copy(db, body.copy_id)
    row = db.execute(
        "INSERT INTO loans(copy_id,member_id,due_date,checkout_location_id) "
        "VALUES (%s,%s,%s,%s) RETURNING id",
        (body.copy_id, body.member_id, body.due_date, copy["location_id"]),
    ).fetchone()
    return db.execute(LOAN_SELECT + " WHERE l.id=%s", (row["id"],)).fetchone()


@app.post(Prefix + "/loans/{loan_id}/return", response_model=Loan, tags=["Loans"])
def return_book(loan_id: int, body: ReturnInput, db: DB):
    loan = required(db, "loans", loan_id)
    required(db, "copies", loan["copy_id"], lock=True)
    loan = required(db, "loans", loan_id, lock=True)
    required(db, "locations", body.location_id)
    if loan["returned_at"]:
        if loan["return_location_id"] != body.location_id:
            raise HTTPException(409, "Loan was already returned at a different location.")
        return db.execute(LOAN_SELECT + " WHERE l.id=%s", (loan_id,)).fetchone()
    db.execute(
        "UPDATE loans SET returned_at=CURRENT_TIMESTAMP, return_location_id=%s WHERE id=%s",
        (body.location_id, loan_id),
    )
    db.execute("UPDATE copies SET location_id=%s WHERE id=%s", (body.location_id, loan["copy_id"]))
    return db.execute(LOAN_SELECT + " WHERE l.id=%s", (loan_id,)).fetchone()


@app.get(Prefix + "/transfers", response_model=Page[Transfer], tags=["Traveling library"])
def transfers(db: DB, copy_id: int | None = None, limit: Limit = 20, offset: Offset = 0):
    query = "SELECT * FROM transfers" + (" WHERE copy_id=%s" if copy_id is not None else "")
    return page(db, query, (copy_id,) if copy_id is not None else (), limit, offset)


@app.post(Prefix + "/transfers", response_model=Transfer, status_code=201, tags=["Traveling library"])
def transfer_copy(body: TransferInput, db: DB):
    copy = available_copy(db, body.copy_id)
    required(db, "locations", body.to_location_id)
    if copy["location_id"] == body.to_location_id:
        raise HTTPException(409, "Copy is already at that location.")
    row = db.execute(
        "INSERT INTO transfers(copy_id,from_location_id,to_location_id) VALUES (%s,%s,%s) RETURNING *",
        (body.copy_id, copy["location_id"], body.to_location_id),
    ).fetchone()
    db.execute("UPDATE copies SET location_id=%s WHERE id=%s", (body.to_location_id, body.copy_id))
    return row


@app.get(Prefix + "/stops", response_model=Page[Stop], tags=["Traveling library"])
def stops(db: DB, mobile_location_id: int | None = None, limit: Limit = 20, offset: Offset = 0):
    query = "SELECT * FROM stops" + (" WHERE mobile_location_id=%s" if mobile_location_id is not None else "")
    return page(db, query, (mobile_location_id,) if mobile_location_id is not None else (), limit, offset)


@app.post(Prefix + "/stops", response_model=Stop, status_code=201, tags=["Traveling library"])
def create_stop(body: StopInput, db: DB):
    mobile = required(db, "locations", body.mobile_location_id, lock=True)
    community = required(db, "locations", body.community_location_id)
    if mobile["kind"] != "mobile" or community["kind"] != "community":
        raise HTTPException(422, "A stop needs a mobile location and a community destination.")
    overlap = db.execute(
        "SELECT 1 FROM stops WHERE mobile_location_id=%s AND starts_at < %s AND ends_at > %s",
        (body.mobile_location_id, body.ends_at, body.starts_at),
    ).fetchone()
    if overlap:
        raise HTTPException(409, "The mobile library already has a stop during this time.")
    return insert(db, "stops", body)


@app.delete(Prefix + "/stops/{stop_id}", status_code=204, tags=["Traveling library"])
def cancel_stop(stop_id: int, db: DB):
    required(db, "stops", stop_id, lock=True)
    db.execute("DELETE FROM stops WHERE id=%s", (stop_id,))
