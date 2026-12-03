# Hane Pharmacy

Hane Pharmacy is a full-stack online pharmacy and wellness e-commerce project. It uses React + Vite for the responsive storefront and operations dashboard, Django REST Framework for APIs, and PostgreSQL in deployment.

## Delivered functionality

- Premium responsive pastel medical UI: dynamic home banner, category/brand/product carousels, offers, search/filter/sort, hoverable cards, responsive navigation, logo, chatbot, and an Apollo-inspired multi-column footer.
- 12 required storefront pages: Home, Shop, product detail, categories, Cart, Checkout, Auth, Account, Tracking, Contact, About/FAQ, Privacy, Terms, plus newsletter unsubscribe.
- Database-backed CMS: the global storefront-copy record, hero banners, medical brands and logos, categories, products/images/prices/stock/salts, coupons, FAQ/About/Contact/legal content, footer text and social links. These can be changed from the React admin JSON editor or Django admin.
- Fully modelled cart/order/payment flow; tax/shipping/coupon calculation; Razorpay order creation and signature verification; payment records; stock decrement.
- Saved products are available from the header heart and persist in the current browser; cart counts update immediately, and route changes return the view to the page top.
- Email OTP registration and password reset; Brevo HTTP API or SMTP HTML delivery for welcome, order/payment confirmation, processing/shipping/delivery/cancellation/delay updates, newsletter subscription/unsubscribe confirmations, and abandoned carts.
- Prescription upload/OCR hook, pharmacist approval workflow, duplicate salt/interaction warnings, salt alternative recommendations, symptom search, chat support, demand/refill foundations.
- Admin dashboard for sales/orders/customers/low stock/forecast; CRUD access to content and catalog; order fulfilment status, tracking number/link, and customer note management; payment/contact/newsletter/customer management; pharmacist prescription review queue.
- Database-backed FAQ responses in the chatbot, searchable customer conversation history, and editable product gallery image URLs.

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

The seed creates **100 India-tagged personal-care listings** from Open Beauty Facts, with bundled product photos and product-source links, plus categories, banners and coupons. The catalog is community-contributed and may be inaccurate; it is not a medicine catalog. Prices, tax and stock are placeholders, stock starts at zero, and demo listings are blocked from checkout until an admin verifies them and clears the `is_demo` flag. The importer keeps existing catalog records and deactivates the old seeded `HANE-001`–`HANE-100` demo items. Product image/data attribution and license links are in `frontend/public/products/OPEN-BEAUTY-FACTS-ATTRIBUTION.txt`; Open Beauty Facts warns that packaging artwork, trademarks and other third-party rights may apply, so review rights for your intended use before publishing or selling. The documented test accounts are created only when `DEBUG=True`; a production run (`DEBUG=False`) does not create accounts with the known demo password.

### Uploaded media and database content

The database stores the content fields and image URLs/file references; image bytes should live in object storage, not inside PostgreSQL. Local development uses Django's local media folder. For persistent Render uploads, create a Cloudinary account and set its `CLOUDINARY_URL` secret on the backend service. New image uploads through Django admin will then use Cloudinary storage. The React admin can manage image URLs for products, product galleries, banners, brands, categories, and CMS records. Existing locally stored files are not copied automatically; upload them again after configuring Cloudinary.

### Run the frontend

Open a second PowerShell terminal from the repository root:

```powershell
cd frontend
npm ci
npm run dev
```

Open the Vite URL shown in the terminal (normally `http://localhost:5173`). Keep the backend running in the first terminal.

Test credentials (change or remove before public deployment):

| Role | Email | Password |
| --- | --- | --- |
| Admin | `admin@hanepharmacy.test` | `HaneDemo@123` |
| Pharmacist | `pharmacist@hanepharmacy.test` | `HaneDemo@123` |
| Customer | `customer@hanepharmacy.test` | `HaneDemo@123` |

For the local admin dashboard, sign in at `http://localhost:5173/auth`, then open `http://localhost:5173/admin`. The Django admin site is at `http://127.0.0.1:8000/django-admin/`. The demo admin credentials above work locally after `python manage.py seed_data` with `DEBUG=True`; they are not production credentials.

### 2. Configure Brevo

1. In Brevo, verify a sender email address and create an API key.
2. Set `BREVO_API_KEY` and `DEFAULT_FROM_EMAIL=Hane Pharmacy <your_verified_sender@gmail.com>`. The HTTP API is recommended for Render Free; if this key is set, it takes precedence over SMTP.
3. If using a host that allows SMTP, leave `BREVO_API_KEY` empty and set the Brevo SMTP login/key in `BREVO_SMTP_LOGIN` and `BREVO_SMTP_KEY`.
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

Set `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in `backend/.env` locally or the Render backend's environment for a hosted demo. Use the matching Razorpay Test Mode pair and enable automatic capture in the Razorpay dashboard. The backend verifies the signature, order reference, amount, currency, and captured status before marking an order paid.

In **Shop → Prescription (Rx)**, choose **Prescription checkout test item**. The fixture is visible to customers only when Razorpay test credentials are configured, and it must be ordered by itself. Upload a JPG, PNG, or WebP with fictional details in checkout, then submit for review. In the staff panel, approve the image under **Rx approval**, then review and approve its order under **Orders**. The open checkout page picks up approval automatically. Customers returning later can select **Pay now** under **My Account → Orders**. No item is shipped for this fixture.

### 4. Start the React app

```powershell
cd frontend
Copy-Item .env.example .env
npm.cmd install
npm.cmd run dev
```

Open `http://localhost:5173`. The default API is `http://127.0.0.1:8000/api`; update `VITE_API_URL` for deployment.

## PostgreSQL deployment configuration

Set `DATABASE_URL` on the Django host to the connection string for a PostgreSQL database dedicated to Hane:

```text
DATABASE_URL=postgresql://USER:PASSWORD@HOST:5432/DBNAME
```

Keep the connection string private; do not commit it or paste it into source files. The Render Blueprint declares `DATABASE_URL` as a manually configured secret and does not create a Render database. After configuring the URL, the backend build runs migrations and seeds personal-care demo listings with bundled image URLs. Verify each product, supplier, packaging-photo rights, price, tax and stock before offering it for sale; update the records in the admin panel and set `is_demo` to false only after review. The seed command skips its predictable test accounts when `DEBUG=False`.

## Deployment outline

1. Push the repository to GitHub (commands below).
2. Create or sync a Blueprint from the repository's `render.yaml`. It manages the existing `Hane_Pharmacy` backend and `Hane_Pharmacy-1` static site.
3. Create a separate PostgreSQL database for Hane (for example, a Neon project) and set its connection string as the backend's `DATABASE_URL` secret in Render. The Blueprint will not provision another Render database. Never point Hane at the unrelated `coursecontentgenerator` database.
4. Enter `BREVO_API_KEY`, `DEFAULT_FROM_EMAIL`, and Razorpay secrets in Render. New prescription images are stored in PostgreSQL and are accessed through an authenticated owner/staff endpoint. Set `CLOUDINARY_URL` if you need durable public product and CMS uploads. OpenAI is optional.
5. After deployment, verify `https://hane-pharmacy.onrender.com/api/health/`, the product API, and the storefront. Before real sales, verify the product catalog and image rights, set real price/tax/stock data, clear `is_demo` only for reviewed products, and replace placeholder legal, pharmacy, contact, and licensing content with reviewed information.

Render Free web services sleep when idle and block SMTP ports 25, 465, and 587. Configure `BREVO_API_KEY` to send Brevo email through HTTPS from that plan; SMTP is only a fallback for hosts that permit it. Check your database provider's backup, retention, and availability limits before relying on the service for real orders or prescriptions.

## Git commands

For an existing clone, commit and push your changes from the repository root:

```powershell
git status --short
git add -u
git add .github\workflows\abandoned-cart-reminders.yml frontend\src\components\AnnouncementBar.css frontend\src\pages\ProductGallery.css frontend\src\pages\AdminEditor.css
git status --short
git commit -m "Complete pharmacy submission readiness"
git push
```

Never commit `.env`, payment keys, `CLOUDINARY_URL`, SMTP keys, database URLs, or uploaded production prescriptions. Check `git status` before staging; do not stage unrelated local files.

## Submission checklist

- [ ] Put a real Brevo API key and sender plus Razorpay test keys in `.env`; run the email test command.
- [ ] Add GitHub Actions repository secrets `HANE_DATABASE_URL`, `DJANGO_SECRET_KEY`, `BREVO_API_KEY`, `DEFAULT_FROM_EMAIL`, and (if using uploads) `CLOUDINARY_URL` to enable the scheduled abandoned-cart workflow.
- [ ] Set `CLOUDINARY_URL` in Render before relying on uploaded media across deploys.
- [ ] Replace CMS legal/licence/contact placeholder text with your approved pharmacy details.
- [ ] Create a production admin account and remove the documented demo accounts.
- [ ] Test OTP, Rx upload/review, cart safety warning, payment success/failure, every email, unsubscribe link, status update, mobile layout, and all footer/nav links.
- [ ] Submit the frontend URL, admin access (provided privately), database configuration details, and this README.
