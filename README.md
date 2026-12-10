# Snip: link shortener with analytics

React + Tailwind frontend, FastAPI backend, SQLite.

## Run it
Needs Python 3.10+ and Node 20.19+ (or 22.12+).

```
python run.py          # use python3 on macOS/Linux
```
This creates a virtualenv, installs dependencies, builds the frontend, adds demo data and serves http://localhost:8000.
The first run needs internet access. On Debian/Ubuntu you may need `sudo apt install python3-venv`.

**AI titles and summaries (local Ollama):** install and start Ollama, then make sure the model is available:
```
ollama pull gemma3:4b
ollama run gemma3:4b
```
Keep Ollama running in the background. The app calls its local API at `http://localhost:11434` and needs no Gemini key. The default model is `gemma3:4b`; change `OLLAMA_MODEL` in `.env` if you use another model. AI work runs after link creation in a background worker, so creating links and redirecting users do not wait for the model. If Ollama is stopped, slow, or returns an invalid response, the app falls back to the webpage's own title and description. The page fetch itself still needs internet access for public websites.

**Tests:** after one run, `cd backend`, then `../.venv/bin/python -m pytest` (Windows: `..\.venv\Scripts\python -m pytest`).

## Design decisions
| Layer | File |
|---|---|
| Routes | `backend/app/main.py` |
| Business rules | `backend/app/service.py` |
| All SQL | `backend/app/repository.py` |

- **No collisions.** `code` has a `UNIQUE` constraint, which is the real guarantee, even across processes. Generated codes are 7 random base62 characters (about 3.5 trillion), retried on a clash. A taken custom code returns 409. Insert-then-catch avoids the race in check-then-insert.
- **Fast redirects.** A redirect reads from an in-memory cache and adds to an in-memory counter. A background thread writes the counts in one transaction every 0.5 s. SQLite runs in WAL mode.
- **302, not 301**, so browsers don't cache the redirect and hide later clicks.
- **Compact analytics.** Clicks are stored as counts per 15 minutes and grouped into days in the viewer's timezone (15 minutes handles offsets like +05:30).
- **Page fetching** happens after the link is created, with timeouts and a size limit. Private and local addresses are refused on every redirect hop. A failed AI call falls back to page tags; a failed fetch shows a retry button.
- **Insights** ("Clicks at least doubled on Tuesday") are simple rules, not AI, so the numbers can't be made up.

Measured locally (one process, 8 concurrent clients): 2,000 redirects, p99 2.9 ms, all 2,000 clicks recorded.

## Trade-offs
- No accounts: "your links" means everything in this installation. Don't deploy it publicly without adding sign-in and rate limiting.
- A crash can lose the last 0.5 s of clicks (more if the database is failing).
- Every GET counts, including bots and link previews.
- The address check does not fully stop DNS rebinding. In production, page fetching should run in an isolated network.
- The list shows up to 100 links.
- Local Ollama inference depends on Ollama being installed and running; if it is unavailable, the app falls back to webpage metadata.

## Handling 100x more traffic
1. Move to PostgreSQL. Only the database and repository layers change.
2. Run several stateless app instances behind a load balancer. Links never change, so caching is safe; add Redis as a shared cache.
3. Send click events to a durable queue (Redis Streams or Kafka) and have a separate worker batch them, so a crash loses nothing.
4. Split popular links' counters or aggregate them in the worker to avoid hot rows.
5. Serve redirects from a separate service or edge, and move page fetching to a job queue.

## With more time
Accounts and ownership, rate limiting, editing and deleting links, bot filtering, referrer and device breakdowns, cursor pagination, frontend tests.

## How AI was used
The initial code and README were generated with Claude from the task brief, with React specified by me. I then replaced the optional Gemini integration with local Ollama (`gemma3:4b`) so the AI feature does not require an external API key. I tested the local Ollama endpoint separately. I should also run the complete application and tests after this integration before submission.

**One place the AI got it wrong:** it named a repository method `list`. Inside the class, that hid Python's built-in `list`, so a later type hint `list[tuple[int, int]]` raised `TypeError: 'function' object is not subscriptable` and the tests could not even import the app. The fix was renaming it to `list_page`.
