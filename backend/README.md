# Hane Pharmacy backend

## Local setup

1. Create `backend/.env` from `.env.example` and fill PostgreSQL/Brevo/Razorpay values. Without `DATABASE_URL`, Django uses local SQLite for fast development.
2. Create and activate a virtual environment, then run `pip install -r requirements.txt`.
3. Run `python manage.py makemigrations core`, `python manage.py migrate`, then `python manage.py seed_data`.
4. Start API server: `python manage.py runserver`.

## Brevo checks

Verify the sender address in Brevo, add its SMTP login/key to `.env`, then run:

`python manage.py test_brevo_email your-email@example.com`

Schedule `python manage.py send_abandoned_carts` every 15 minutes through Celery Beat, Render Cron, Railway Cron, or Windows Task Scheduler.

Seed accounts: `admin@hanepharmacy.test`, `pharmacist@hanepharmacy.test`, `customer@hanepharmacy.test` — password `HaneDemo@123`. Change these before any public deployment.
