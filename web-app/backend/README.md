# Stock Cycle Tracker — backend

The Python service behind both clients. It owns the database, the cycle engine,
the market-data providers and the JSON API.

```bash
python -m venv .venv
.venv/Scripts/activate
pip install -e .
python run_app.py --port 8000
```

Set `DATABASE_URL` for Postgres; unset means SQLite. See the repository README
for the full configuration table.
