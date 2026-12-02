# Hane Pharmacy

Hane Pharmacy is a full-stack online pharmacy and wellness e-commerce project. It uses React + Vite for the responsive storefront and operations dashboard, Django REST Framework for APIs, and PostgreSQL in deployment.

## Delivered functionality

- Premium responsive pastel medical UI: dynamic home banner, category/brand/product carousels, offers, search/filter/sort, hoverable cards, responsive navigation, logo, chatbot, and an Apollo-inspired multi-column footer.
- 12 required storefront pages: Home, Shop, product detail, categories, Cart, Checkout, Auth, Account, Tracking, Contact, About/FAQ, Privacy, Terms, plus newsletter unsubscribe.
- Database-backed CMS: hero banners, medical brands and logos, categories, products/images/prices/stock/salts, coupons, FAQ/About/Contact/legal content, footer text and social links. These can be changed from the React admin JSON editor or Django admin.
- Fully modelled cart/order/payment flow; tax/shipping/coupon calculation; Razorpay order creation and signature verification; payment records; stock decrement.
- Email OTP registration and password reset; Brevo SMTP HTML templates for welcome, order/payment confirmation, shipment/status updates, newsletter subscription/unsubscribe, and abandoned carts.
- Prescription upload/OCR hook, pharmacist approval workflow, duplicate salt/interaction warnings, salt alternative recommendations, symptom search, chat support, demand/refill foundations.
- Admin dashboard for sales/orders/customers/low stock/forecast; CRUD access to content and catalog; order/status/payment/contact/newsletter/customer management; pharmacist prescription review queue.

## Local quick start

### 1. Configure the backend

```powershell
cd backend
Copy-Item .env.example .env
# Edit .env with your values. DATABASE_URL may be omitted for local SQLite.
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

If PowerShell blocks activation, run the interpreter explicitly instead:

```powershell
.\.venv\Scripts\python.exe manage.py runserver
```

The seed creates **100 demonstration products**, categories, fictional demo brands, external image URLs, banners and coupons. Product names, pricing and images are illustrative, and are not verified medicine records; ingredient and dosage data is intentionally omitted. Use a pharmacist-reviewed catalog and a reliable drug-interaction database before any real dispensing. External images require network access and may become unavailable. Existing product records are preserved when the seed is rerun.

Test credentials (change or remove before public deployment):

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@hanepharmacy.test` | `HaneDemo@123` |
| Pharmacist | `pharmacist@hanepharmacy.test` | `HaneDemo@123` |
| Customer | `customer@hanepharmacy.test` | `HaneDemo@123` |

### 2. Configure Brevo

1. In Brevo, verify a single sender email address (a Gmail address works; a custom domain is not required).
2. Put Brevo’s SMTP login and SMTP key in `BREVO_SMTP_LOGIN` and `BREVO_SMTP_KEY`.
3. Set `DEFAULT_FROM_EMAIL=Hane Pharmacy <your_verified_sender@gmail.com>`.
4. Test real delivery:

```powershell
cd backend
.\.venv\Scripts\python.exe manage.py test_brevo_email your-email@example.com
```

Schedule this command every 15 minutes using a platform cron service, Celery Beat, APScheduler wrapper, or Windows Task Scheduler:

```powershell
.\.venv\Scripts\python.exe manage.py send_abandoned_carts
```

### 3. Configure Razorpay

Set `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in `backend/.env`; use `rzp_test_...` keys for evaluation. The checkout creates a Razorpay order, opens Checkout SDK, and verifies the returned signature server-side. Do not use live keys until legal, business, pharmacy-license, and secure-hosting requirements are satisfied.

### 4. Start the React app

```powershell
cd frontend
Copy-Item .env.example .env
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`. The default API is `http://127.0.0.1:8000/api`; update `VITE_API_URL` for deployment.

## PostgreSQL deployment configuration

Set one environment variable on the Django host:

```text
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
```

Then run `python manage.py migrate`. Run `python manage.py seed_data` only for a demonstration database. Do not seed demo products or demo accounts into a public store. Also set production values for `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`, `CORS_ALLOWED_ORIGINS`, `FRONTEND_URL`, Brevo, and Razorpay keys. Collect static assets with `python manage.py collectstatic --noinput`.

## Deployment outline

1. Push the repository to GitHub (commands below).
2. Deploy `backend` to Render/Railway with build command `pip install -r requirements.txt && python manage.py collectstatic --noinput && python manage.py migrate` and start command `gunicorn hane_pharmacy.wsgi:application` (add `gunicorn` to requirements for that host).
3. Provision PostgreSQL on the same platform and paste its `DATABASE_URL` into the backend’s environment variables.
4. Deploy `frontend` to Vercel/Netlify as a Vite project: build command `npm run build`, publish directory `dist`, environment variable `VITE_API_URL=https://YOUR-BACKEND/api`.
5. Update backend CORS/CSRF/FRONTEND_URL to the exact frontend HTTPS URL, redeploy both, load a verified catalog, then test the full signup → cart → checkout → tracking journey.

## Git commands

```powershell
git init
git add .
git commit -m "Build Hane Pharmacy full-stack ecommerce"
git branch -M main
git remote add origin https://github.com/YOUR_USERNAME/hane-pharmacy.git
git push -u origin main
```

Never commit `.env`, payment keys, SMTP keys, the local database, or uploaded production prescriptions.

## Submission checklist

- [ ] Put real Brevo sender and Razorpay test keys in `.env`; run the SMTP test command.
- [ ] Replace CMS legal/licence/contact placeholder text with your approved pharmacy details.
- [ ] Create a production admin account and remove the documented demo accounts.
- [ ] Test OTP, Rx upload/review, cart safety warning, payment success/failure, every email, unsubscribe link, status update, mobile layout, and all footer/nav links.
- [ ] Submit the frontend URL, admin access (provided privately), database configuration details, and this README.
