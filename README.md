# Module 6 library backend

This is my Module 6 assignment for MSAI-5523. I own the backend for our team. Ricky built Books, Members and Loans. John added Locations and Transfers and is preparing the presentation.

This is a general library API: books, physical copies, members, checkouts and returns. It also supports a traveling community library with a book van, inventory transfers and scheduled stops. The frontend can use either idea.

## Start here (Windows or Mac)

Install Git and [Docker Desktop](https://www.docker.com/products/docker-desktop/). On Windows, use Docker Desktop's WSL 2 / Linux containers setup. On Mac, choose the installer for Apple silicon or Intel. Open Docker Desktop and wait for its engine to run. Python and PostgreSQL do not need to be installed on your computer.

Before cloning, check for an existing week6-assignment-backend folder. If it is this team's repository, use it and run `git pull --ff-only` instead. If it is the professor's demo, preserve it first. On Mac, from ~/workspace/language-of-computation, use this only if week6-demo-backend does not already exist:

~~~bash
mv week6-assignment-backend week6-demo-backend
~~~

On Windows, rename the demo folder in File Explorer to an unused name. You can also use a different parent folder for both team repositories. Keep backend and frontend beside each other.

On Mac, open Docker Desktop from Applications or run:

~~~bash
open -a Docker
~~~

On either system, run `docker info`. Wait until it shows a Server section without a connection error before running Compose. Having the Docker command installed does not mean the engine is running.

Open **PowerShell** on Windows and run:

~~~powershell
New-Item -ItemType Directory -Force "$HOME/workspace/language-of-computation" | Out-Null
Set-Location "$HOME/workspace/language-of-computation"
git clone https://github.com/BigStupidTech/language-of-computation-week6-assignment-backend.git week6-assignment-backend
Set-Location week6-assignment-backend
~~~

On Mac, open **Terminal** and run:

~~~bash
mkdir -p ~/workspace/language-of-computation
cd ~/workspace/language-of-computation
git clone https://github.com/BigStupidTech/language-of-computation-week6-assignment-backend.git week6-assignment-backend
cd week6-assignment-backend
~~~

If you already cloned this repository, open its folder and run `git pull --ff-only` instead. If that folder contains the professor's demo, keep that demo elsewhere first. Do not clone this inside the frontend folder. The folders should be siblings:

~~~text
language-of-computation/
  week6-assignment-backend/
  week6-assignment-frontend/
~~~

Then run these commands on either operating system:

~~~text
docker compose up -d --build --wait
docker compose exec -T api python -m app.seed
~~~

The first build needs internet and may take a few minutes. No .env file is needed for local defaults. The seed command should report **10,000 books added** on the first run and **0** on later runs. It also adds 50 physical copies, 5 fictional members and 3 locations. The catalog is larger than the physical inventory. New titles need copies before anyone can borrow them.

Open these addresses:

- [Health check](http://localhost:8000/health): should say `{"status":"ok","database":"postgresql"}`.
- [Interactive API docs](http://localhost:8000/docs): expand an endpoint and use **Try it out**.
- [OpenAPI contract](http://localhost:8000/openapi.json): the actual request and response schemas for the frontend.
- [Book list](http://localhost:8000/api/v1/books?limit=5): five books and a total of 10,000.

Each teammate runs a separate local database. My localhost is not a shared hosted server.

## Try it and build the frontend

[TEAM-HANDOFF.md](TEAM-HANDOFF.md) has a short checkout, return and traveling-library walkthrough. [API.md](API.md) lists the endpoints, fields and rules.

For React/Vite, put this in the **frontend's** .env.local file:

~~~text
VITE_API_URL=http://localhost:8000/api/v1
~~~

A simple request:

~~~javascript
const response = await fetch(
  `${import.meta.env.VITE_API_URL}/books?q=${encodeURIComponent("Tolkien")}&limit=20`
);
if (!response.ok) throw new Error(`Request failed: ${response.status}`);
const data = await response.json();
console.log(data.items, data.total);
~~~

CORS allows http://localhost:5173 and http://127.0.0.1:5173. If Vite starts on another port, either free 5173 or add its actual origin to CORS_ORIGINS in the backend's .env, then run `docker compose up -d --build --wait`. Restart Vite after changing its environment file.

## Run tests

From the backend folder, with Docker running:

~~~text
docker compose exec -T api python -m pytest -q -p no:cacheprovider
~~~

Tests use real PostgreSQL and create temporary isolated schemas. They do not clear or change your working library data. They cover repeated CSV imports, checkout conflicts, returns, overdue status, transfers, stops, validation, concurrent checkouts, and CORS. See [TESTING.md](TESTING.md) for the recorded result.

## Updating and stopping

When I push a change, pull and rebuild:

~~~text
git pull --ff-only
docker compose up -d --build --wait
docker compose exec -T api python -m app.seed
~~~

The seed is repeatable. It adds missing source books and demo rows, but does not overwrite edited books, move existing copies, or reset loans. Pulling code does not copy another person's database.

~~~text
docker compose ps
docker compose logs --tail=80 api
docker compose logs --tail=80 db
docker compose down
~~~

`docker compose down` stops this project and keeps its database volume. Avoid adding `-v` unless you mean to erase this project's local library data. The initial schema is created automatically; future changes to existing columns will need an explicit migration, not just a change to schema.sql.

If port 8000 is busy, copy .env.example to .env, change API_PORT to 8001, and restart with the command above. Then use port 8001 in your browser and frontend URL. PostgreSQL has no published host port, so it will not conflict with another local database.

If Docker says it cannot connect to the daemon, open Docker Desktop. For a failed build or startup, check the logs above. If the seed reports a different CSV checksum, restore the unchanged books.csv from Git rather than editing the checksum.

## Data and design

[Goodbooks-10k by Zygmunt Zajac](https://github.com/zygmuntz/goodbooks-10k) supplies the original books.csv used in our earlier modules. The file is unchanged. Its Creative Commons Attribution-ShareAlike 4.0 license notice is preserved in DATASET-LICENSE. Its SHA-256 is:

~~~text
4d21d0e0433128657c752e3a3d0405ac0ec11675d6c70c64cb0abf4ab1acb76a
~~~

This catalog imports all 10,000 source records, using the source book_id as source_book_id. It is not a rerun of the Module 4 ISBN rejection pipeline. ISBN fields remain source text, including scientific notation or damaged values; they are not verified identifiers. Empty values become null in the database. Use the API's id for relationships, not ISBN. Authors remain the source's display string. The complete original columns remain in books.csv; the API stores the catalog fields listed in API.md.

A book is a catalog title and a copy is a physical item. A copy can have many loans over time but only one unreturned loan at a time. Transfers keep a record of movements between locations. A van is a mobile location; stops schedule its visits to community locations. Scheduling a stop does not move inventory automatically.

This is a local classroom application with fictional members. It does not have login or roles, and is not a production service for real patron records. It binds the API to localhost. Default database credentials are only local demo settings.

Useful implementation references: [FastAPI CORS](https://fastapi.tiangolo.com/tutorial/cors/), [Compose startup health checks](https://docs.docker.com/compose/how-tos/startup-order/) and [Psycopg transactions](https://www.psycopg.org/psycopg3/docs/basic/transactions.html).

## Assignment handoff

The backend repository, FastAPI application, PostgreSQL Docker setup, original dataset and Mac/Windows run instructions are here. The frontend remains a separate team deliverable. Teammates still need to test on their computers, build their UI on their own branches and merge into their frontend's main branch.

For Canvas, each of us submits **both actual repository links**, one per line. The backend link is:

https://github.com/BigStupidTech/language-of-computation-week6-assignment-backend

Frontend: https://github.com/ricky-wooten/language-of-computation-week6-assignment-frontend

Module 6 is due December 9, 2026 at 11:59 PM. John clarified that December 30 was a typo for November 30, the original backend target.

Ricky and John have now reported successful Mac runs with the frontend. Their reports are recorded in TESTING.md. For the presentation, see [my backend summary](docs/backend-summary.md) and [draft speaking notes](docs/presentation-notes.md). The summary is a retrospective, not an exported conversation.
