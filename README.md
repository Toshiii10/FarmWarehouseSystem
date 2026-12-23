# Farm Warehouse System

A local-first Django web application for farm inventory, suppliers, stock receipts and withdrawals, low-stock alerts, and CSV export. Built with Django 5.2, Bootstrap 5, and HTMX 2. Assets are stored locally; normal forms work without JavaScript.

## Run on Windows

From this folder in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Open http://127.0.0.1:8000 and sign in. On subsequent runs use `powershell -ExecutionPolicy Bypass -File .\start.ps1` or the runserver command above. Manage users at `/admin/`; application access requires an active staff account. All staff can view and manage inventory; finer role separation is not implemented.

For a fictional trial in an **empty inventory**, run `manage.py seed_demo` with the virtual environment Python. It creates sample products, a supplier, opening receipts, and a `demo` staff account with a randomly generated password printed once. It refuses to overwrite existing inventory or a demo account. To reset the password run `manage.py changepassword demo`. Delete or deactivate the demo account before real use.

## Workflow

1. Add suppliers and products. Set a unit, location, current unit cost, and reorder level.
2. Record stock receipts, including opening stock. New products begin at zero.
3. Record withdrawals. Quantities must be positive, with up to three decimal places. Insufficient stock is rejected.
4. Review low-stock products on the dashboard or in filtered inventory. Alerts are on-screen only.
5. Export the full inventory as CSV. Unit costs use one organization-wide currency; no currency is assumed by the interface.

Stock movements preserve the actor, timestamp, reference, notes, and balance after the movement. The UI and admin do not allow editing or deleting movements. Correct mistakes with a new compensating movement and an explanatory reference. Product SKU and unit cannot be changed through forms once movements exist. Stock value is quantity multiplied by the current unit cost, not an accounting valuation or a historical cost ledger.

## Database

SQLite is the default for a single-computer trial (`db.sqlite3`). For multiple concurrent staff, use PostgreSQL before entering real data:

```powershell
$env:POSTGRES_DB = 'farmwarehouse'
$env:POSTGRES_USER = 'postgres'
$env:POSTGRES_PASSWORD = 'your-password'
$env:POSTGRES_HOST = 'localhost'
$env:POSTGRES_PORT = '5432'
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Create the PostgreSQL database first. Switching settings does not copy SQLite data. PostgreSQL stock updates lock the product row and run in a transaction; a conditional update prevents over-withdrawal. SQLite is intended for local evaluation and may report database locks with concurrent writers. Back up the database regularly; source files do not contain your inventory.

## Validation

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test
```

Tests cover decimal stock balances, failed withdrawals, staff access, CSRF, form submissions, filtering, pagination, CSV formula escaping, and main-page rendering. PostgreSQL concurrency requires separate validation against an actual PostgreSQL server.

## Deployment

This setup uses Django's local development server. Before hosting, configure PostgreSQL, a production WSGI server, HTTPS, static-file serving, backups, and environment variables: `DJANGO_DEBUG=false`, a random `DJANGO_SECRET_KEY`, and comma-separated `DJANGO_ALLOWED_HOSTS`. Run `collectstatic` and `check --deploy`. No public deployment is included.

Batch/expiry tracking, purchase orders, multiple warehouses, barcode scanning, and offline synchronization are not included in this first version.
