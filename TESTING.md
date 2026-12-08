# Backend checks

Checked November 28, 2026 on Windows with Docker Desktop and Linux containers.

The application uses Python 3.13, FastAPI 0.165.0 and PostgreSQL 17. The first startup completed with both containers healthy. The unchanged source CSV loaded 10,000 catalog records, plus 50 copies, 5 fictional members and 3 locations.

Command:

~~~text
docker compose exec -T api python -m pytest -q -p no:cacheprovider
~~~

Result: **14 passed**. One dependency deprecation warning reports that Starlette's test client plans to replace httpx with httpx2. It does not fail the tests or affect the running API.

The tests cover:

- Health, OpenAPI, Swagger docs and the Vite CORS origin.
- Catalog search, paging and updates.
- Checkout, repeat-checkout rejection, returns and returns at another location.
- Overdue status, inactive members and invalid due dates.
- Completed transfers and copy locations.
- Lost and retired copies.
- Stop timezones, overlaps, adjacent visits and cancellation.
- Missing references, duplicate values and invalid request fields.
- Simultaneous checkouts by different members and simultaneous stop bookings.
- A failed return rolling back without moving the copy or closing the loan.
- Importing the complete CSV twice without duplicates or resetting an existing loan.

Every test uses its own temporary PostgreSQL schema. The working library remains separate.

At the November 28 check, physical Mac testing had not happened yet. Since then, the team reported:

- John, December 3: the backend ran on his Apple-silicon MacBook Air with Docker Desktop, loaded 10,000 books, and served Ricky's Books, Members and Loans screens at localhost:5173. He suggested clearer Docker startup and existing demo-folder instructions.
- Ricky, December 7: he reported no Mac setup issues and said the frontend worked with this backend.

These are teammate reports from our group chat, not tests performed on their computers by the Windows test runner. This documentation update adds the suggested setup clarifications. The revised instructions have not yet been retested on a Mac.

A fresh clone from the public GitHub repository was also built as a separate Docker Compose project with a new database. Startup and the 10,000-book seed succeeded, and the same 14 tests passed there. All 100 catalog pages were requested through the running API: 10,000 records were returned without response-validation errors. The main project's containers remained healthy.
