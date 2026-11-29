from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

import pytest

from app.db import connect
from app.seed import seed

API = "/api/v1"
TODAY = lambda: datetime.now(timezone.utc).date()


def checkout_body(inventory, days=14):
    return {"copy_id": inventory["copy"]["id"], "member_id": inventory["member"]["id"],
            "due_date": str(TODAY() + timedelta(days=days))}


def test_health_docs_and_browser_cors(client):
    assert client.get("/health").json() == {"status": "ok", "database": "postgresql"}
    spec = client.get("/openapi.json").json()
    assert spec["info"]["version"] == "1.0.0"
    assert "/api/v1/loans/{loan_id}/return" in spec["paths"]
    assert client.get("/docs").status_code == 200
    response = client.options(API + "/loans", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:5173"
    assert "access-control-allow-origin" not in client.get(
        "/health", headers={"Origin": "https://unrelated.example"}
    ).headers


def test_catalog_search_and_update(client, inventory):
    book_id = inventory["book"]["id"]
    assert client.get(API + "/books?q=AUTHOR").json()["total"] == 1
    assert client.get(API + "/books?limit=1&offset=1").json()["items"] == []
    assert client.get(API + "/books?limit=101").status_code == 422
    assert client.get(API + "/books?offset=-1").status_code == 422
    updated = client.put(API + f"/books/{book_id}", json={"title": "Edited", "authors": "New Author"})
    assert updated.json()["title"] == "Edited"
    assert updated.json()["total_copies"] == 1
    assert updated.json()["available_copies"] == 1
    assert client.get(API + "/books/999999").status_code == 404


def test_checkout_return_and_cross_location(client, inventory):
    copy_id, book_id = inventory["copy"]["id"], inventory["book"]["id"]
    loan = client.post(API + "/loans", json=checkout_body(inventory))
    assert loan.status_code == 201, loan.text
    assert loan.json()["checkout_location_id"] == inventory["branch"]["id"]
    loan_id = loan.json()["id"]
    assert client.get(API + f"/books/{book_id}").json()["available_copies"] == 0
    assert client.get(API + "/copies?status=on_loan").json()["total"] == 1
    assert client.post(API + "/loans", json=checkout_body(inventory)).status_code == 409
    assert client.post(API + "/transfers", json={
        "copy_id": copy_id, "to_location_id": inventory["van"]["id"]
    }).status_code == 409
    assert client.patch(API + f"/copies/{copy_id}", json={"condition": "lost"}).status_code == 409
    target = {"location_id": inventory["community"]["id"]}
    returned = client.post(API + f"/loans/{loan_id}/return", json=target)
    assert returned.json()["status"] == "returned"
    repeat = client.post(API + f"/loans/{loan_id}/return", json=target)
    assert repeat.json()["returned_at"] == returned.json()["returned_at"]
    assert client.post(API + f"/loans/{loan_id}/return",
                       json={"location_id": inventory["branch"]["id"]}).status_code == 409
    assert client.get(API + f"/copies?book_id={book_id}").json()["items"][0]["location_id"] == target["location_id"]
    assert client.get(API + f"/books/{book_id}").json()["available_copies"] == 1


def test_overdue_calculated_from_utc_date(client, inventory):
    loan = client.post(API + "/loans", json=checkout_body(inventory)).json()
    with connect() as db:
        db.execute(
            "UPDATE loans SET checked_out_at=CURRENT_TIMESTAMP-INTERVAL '20 days', "
            "due_date=(CURRENT_TIMESTAMP AT TIME ZONE 'UTC')::date-1 WHERE id=%s", (loan["id"],)
        )
    result = client.get(API + "/loans?status=overdue").json()
    assert result["total"] == 1
    assert result["items"][0]["status"] == "overdue"
    assert client.get(API + "/loans?status=active").json()["total"] == 0


def test_inactive_member_and_past_due_date(client, inventory):
    member = inventory["member"]
    assert client.post(API + "/loans", json=checkout_body(inventory, -1)).status_code == 422
    client.put(API + f"/members/{member['id']}", json={
        "name": member["name"], "email": member["email"], "active": False
    })
    assert client.post(API + "/loans", json=checkout_body(inventory)).status_code == 409


def test_transfer_records_history_and_changes_availability_location(client, inventory):
    body = {"copy_id": inventory["copy"]["id"], "to_location_id": inventory["van"]["id"]}
    response = client.post(API + "/transfers", json=body)
    assert response.status_code == 201
    assert response.json()["from_location_id"] == inventory["branch"]["id"]
    assert client.get(API + f"/copies?location_id={body['to_location_id']}").json()["total"] == 1
    assert client.get(API + "/transfers").json()["total"] == 1
    assert client.post(API + "/transfers", json=body).status_code == 409


@pytest.mark.parametrize("condition", ["lost", "retired"])
def test_unavailable_copy_cannot_be_borrowed_or_transferred(client, inventory, condition):
    copy_id = inventory["copy"]["id"]
    assert client.patch(API + f"/copies/{copy_id}", json={"condition": condition}).json()["status"] == condition
    assert client.post(API + "/loans", json=checkout_body(inventory)).status_code == 409
    assert client.post(API + "/transfers", json={
        "copy_id": copy_id, "to_location_id": inventory["van"]["id"]
    }).status_code == 409
    assert client.patch(API + f"/copies/{copy_id}", json={"condition": "circulating"}).json()["status"] == "available"


def test_stop_schedule_validation_and_cancellation(client, inventory):
    start = datetime.now(timezone.utc) + timedelta(days=7)
    body = {"mobile_location_id": inventory["van"]["id"],
            "community_location_id": inventory["community"]["id"],
            "starts_at": start.isoformat(), "ends_at": (start + timedelta(hours=2)).isoformat(),
            "notes": "Saturday community visit"}
    response = client.post(API + "/stops", json=body)
    assert response.status_code == 201, response.text
    assert client.post(API + "/stops", json=body).status_code == 409
    assert client.post(API + "/stops", json={**body, "mobile_location_id": inventory["branch"]["id"]}).status_code == 422
    assert client.post(API + "/stops", json={**body, "ends_at": body["starts_at"]}).status_code == 422
    assert client.post(API + "/stops", json={**body, "starts_at": "2030-01-01T12:00:00"}).status_code == 422
    adjacent = {**body, "starts_at": body["ends_at"], "ends_at": (start + timedelta(hours=3)).isoformat()}
    assert client.post(API + "/stops", json=adjacent).status_code == 201
    assert client.delete(API + f"/stops/{response.json()['id']}").status_code == 204
    assert client.get(API + "/stops").json()["total"] == 1


def test_bad_references_unique_fields_and_unknown_input(client, inventory):
    assert client.post(API + "/copies", json={
        "book_id": 999999, "barcode": "MISSING", "location_id": inventory["branch"]["id"]
    }).status_code == 404
    assert client.post(API + "/members", json={
        "name": "Duplicate", "email": inventory["member"]["email"].upper()
    }).status_code == 409
    assert client.post(API + "/books", json={"title": " ", "authors": "Author"}).status_code == 422
    assert client.post(API + "/books", json={"title": "Title", "authors": "Author", "typo": True}).status_code == 422
    assert client.post(API + "/copies", json={
        "book_id": inventory["book"]["id"], "barcode": "TEST-1", "location_id": inventory["branch"]["id"]
    }).status_code == 409


def test_concurrent_checkouts_have_one_winner(client, inventory):
    body = checkout_body(inventory)
    with ThreadPoolExecutor(max_workers=2) as executor:
        other = client.post(API + "/members", json={"name": "Other Reader", "email": "other@example.test"}).json()
        requests = [body, {**body, "member_id": other["id"]}]
        responses = list(executor.map(lambda request: client.post(API + "/loans", json=request), requests))
    assert sorted(r.status_code for r in responses) == [201, 409]
    assert client.get(API + "/loans").json()["total"] == 1


def test_full_csv_import_is_repeatable_without_resetting_inventory(client):
    first = seed()
    assert first["books_added"] == 10000
    assert first["books_total"] == 10000
    copies = client.get(API + "/copies").json()
    assert copies["total"] == 50
    assert client.get(API + "/members").json()["total"] == 5
    assert client.get(API + "/locations").json()["total"] == 3
    member = client.get(API + "/members").json()["items"][0]
    copy = copies["items"][0]
    loan = client.post(API + "/loans", json={
        "copy_id": copy["id"], "member_id": member["id"],
        "due_date": str(TODAY() + timedelta(days=14)),
    })
    assert loan.status_code == 201
    second = seed()
    assert second["books_added"] == 0
    assert second["books_total"] == 10000
    assert client.get(API + "/copies").json()["total"] == 50
    assert client.get(API + "/loans").json()["total"] == 1
    assert client.get(API + "/copies?status=on_loan").json()["total"] == 1


def test_failed_return_rolls_back_and_leaves_loan_open(client, inventory):
    loan = client.post(API + "/loans", json=checkout_body(inventory)).json()
    response = client.post(API + f"/loans/{loan['id']}/return", json={"location_id": 999999})
    assert response.status_code == 404
    assert client.get(API + "/loans?status=active").json()["total"] == 1
    copy = client.get(API + "/copies").json()["items"][0]
    assert copy["status"] == "on_loan"
    assert copy["location_id"] == inventory["branch"]["id"]


def test_concurrent_stops_cannot_double_book_van(client, inventory):
    start = datetime.now(timezone.utc) + timedelta(days=7)
    body = {"mobile_location_id": inventory["van"]["id"],
            "community_location_id": inventory["community"]["id"],
            "starts_at": start.isoformat(), "ends_at": (start + timedelta(hours=2)).isoformat()}
    with ThreadPoolExecutor(max_workers=2) as executor:
        responses = list(executor.map(lambda _: client.post(API + "/stops", json=body), range(2)))
    assert sorted(r.status_code for r in responses) == [201, 409]
    assert client.get(API + "/stops").json()["total"] == 1
