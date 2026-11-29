# Ricky and John: getting started

Backend: https://github.com/BigStupidTech/language-of-computation-week6-assignment-backend

Follow the Windows or Mac clone commands in README.md. Keep the backend beside your frontend folder. Open Docker Desktop, then run these from the backend folder:

~~~text
docker compose up -d --build --wait
docker compose exec -T api python -m app.seed
docker compose exec -T api python -m pytest -q -p no:cacheprovider
~~~

Open http://localhost:8000/docs. No account or API key is needed. The contract is at http://localhost:8000/openapi.json.

## Quick test in the docs

1. GET /api/v1/books: check total is 10,000. Try q=Tolkien.
2. GET /api/v1/copies with status=available: choose a copy id. The first 50 source books have demo copies; most catalog books do not.
3. GET /api/v1/members: choose a member id.
4. POST /api/v1/loans: send those ids and a future due_date. Save the returned loan id.
5. Repeat that checkout: it should return 409 because the copy is already out.
6. GET /api/v1/locations: choose another location id.
7. POST /api/v1/loans/{loan_id}/return: send that location_id. The copy should be available at that location now.
8. POST /api/v1/transfers: move the available copy to the book van's location id.
9. POST /api/v1/stops: schedule that mobile location at a community location. Use a future start and end with a timezone. Repeating the same time should return 409.

Everything above changes only your own local demo database. The automated tests create separate temporary schemas.

## Frontend starting points

Ricky can choose the layout. A basic version could have a book search, members screen and checkout/return screen. A traveling version can add a van inventory view and a list of community stops. The API supports both.

Use the API ids for relationships. Use copies for checkout, not book ids. Read data.items for list results. API.md explains status names and errors. Vite port 5173 is allowed by default.

John can show this flow in the presentation: search a book, borrow its physical copy, return it to a different place, then move it onto the van and schedule a community visit. The useful point is that the same backend serves different frontend screens through the API.

Please send back your operating system, whether the startup/test commands worked, and any endpoint or field you need changed. For a failure, include the endpoint, request body, status code and response. Use fictional member data.

## Updating

When the backend changes, pull and rebuild:

~~~text
git pull --ff-only
docker compose up -d --build --wait
docker compose exec -T api python -m app.seed
~~~

I will need to tell the group when endpoint changes are pushed. The frontend must be tested and merged into its own main branch before we submit both repository links.
