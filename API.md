# API notes for the frontend

Version 1.0.0. Base URL: http://localhost:8000/api/v1.
The live [OpenAPI file](http://localhost:8000/openapi.json) and [Try it out docs](http://localhost:8000/docs) show all fields and types.

All list responses are `{"items": [...], "total": 10000, "limit": 20, "offset": 0}`.
Lists are ordered by id. Limit defaults to 20 and must be 1–100. Offset starts at 0. Ask for more pages when needed.

| Method and path | What it does |
| --- | --- |
| GET /books | Catalog; optional q searches title/author, or exact source ISBN text |
| GET /books/{id} | One book, with total_copies and available_copies |
| POST /books | Add a title; required title and authors |
| PUT /books/{id} | Replace editable book fields |
| GET /members | List members |
| GET /members/{id} | One member |
| POST /members | Add name, email and optional active (default true) |
| PUT /members/{id} | Replace name, email and active; deactivate instead of deleting |
| GET /locations | List branch, mobile and community locations |
| POST /locations | Add name, kind and optional address |
| GET /copies | Filter by book_id, location_id, status |
| POST /copies | Add book_id, barcode and location_id |
| PATCH /copies/{id} | Set condition: circulating, lost or retired |
| GET /loans | Filter by member_id, copy_id or status |
| POST /loans | Check out copy_id to member_id with due_date (YYYY-MM-DD) |
| POST /loans/{id}/return | Return it; body has location_id |
| GET /transfers | Movement history; optional copy_id |
| POST /transfers | Record completed move: copy_id and to_location_id |
| GET /stops | Scheduled visits; optional mobile_location_id |
| POST /stops | Add mobile_location_id, community_location_id, starts_at, ends_at, optional notes |
| DELETE /stops/{id} | Cancel a scheduled visit (204, no response body) |

Books also have optional isbn, isbn13, publication_year, language_code, average_rating and image_url. ISBNs are source text, not validated keys. publication_year is numeric because of the source data; image_url may be an external link. Imported source_book_id is read-only; manually created books have null there. PUT replaces all editable fields: omitted optional fields return to their defaults. Do not send id or computed counts back in a PUT.

Members use unique email addresses ignoring case. All demo members are fictional. A deactivated member can return books but cannot start another loan. There is no member login.

A copy's status is available, on_loan, lost or retired. Its stored condition is circulating, lost or retired. An active loan takes precedence when calculating status. Marking a copy lost or retired is allowed only after its open loan is returned; there is no lost-loan settlement feature in this version.

A loan's status is active (unreturned and not yet overdue), overdue, or returned. To show *all* books still out, include active and overdue; do not treat the active filter alone as every open loan. Due dates and overdue calculations use UTC calendar days. A loan becomes overdue the day after due_date. Timestamps are timezone-aware. New checkouts cannot have past due dates.

A copy must be circulating and have no open loan before checkout or transfer. Transactions lock the copy, and PostgreSQL has a unique constraint on unreturned loans. Two simultaneous checkouts cannot both succeed.

Returns can go to any existing location and update the copy's location. The loan keeps its checkout and return locations. Repeating the same return at the same location returns the original result; trying a different return location afterward gives 409.

A transfer records a **completed** move and updates the copy immediately. It is not a delivery order or an in-transit workflow. A return at a different location is recorded in the loan, not duplicated as a transfer.

A stop requires a mobile location and a community destination. Use ISO timestamps with a timezone, for example 2030-01-05T10:00:00-06:00. End must be after start. Stops for the same van cannot overlap, but one may start exactly when another ends. No inventory movement or checkout happens just because a stop is scheduled. The copy may stay assigned to the van while patrons borrow at a visit.

Examples:

~~~json
{"copy_id": 1, "member_id": 1, "due_date": "2030-01-20"}
~~~

~~~json
{"location_id": 3}
~~~

Use actual ids returned by your own API, not assumed ids. Choose a due date today or later.

Successful creates return 201 with the created row. Reads, replacements, condition changes and returns use 200. Errors use 404 for missing records, 409 for conflicting state or duplicate unique values, and 422 for invalid input. Most application errors are `{"detail": "message"}`; validation errors have a detail array. Show these to the person using the UI. Unknown input fields are rejected so spelling mistakes do not silently disappear.

There is no destructive delete for catalog, members, copies or loan history. Use member.active and copy.condition. No authentication, reservations, renewals, fines, GPS tracking or automated reminders are included.
