# 🏥 Hane Pharmacy - Complete Project Documentation

## 📋 Table of Contents

1. [Project Overview](#project-overview)
2. [Features](#features)
3. [Technology Stack](#technology-stack)
4. [Project Structure](#project-structure)
5. [Installation & Setup](#installation--setup)
6. [Environment Configuration](#environment-configuration)
7. [Database Models](#database-models)
8. [API Endpoints](#api-endpoints)
9. [Key Features Implementation](#key-features-implementation)
10. [Testing](#testing)
11. [Deployment](#deployment)
12. [Troubleshooting](#troubleshooting)
13. [Contributing](#contributing)

---

## 📌 Project Overview

**Hane Pharmacy** is a full-stack e-commerce platform for pharmaceutical products with advanced features including:
- Prescription management with pharmacist approval workflow
- AI-powered prescription OCR and drug interaction checking
- Integrated payment gateway (Razorpay)
- Email notifications for all order states
- Admin panel for comprehensive management
- Customer account management with order tracking

### 🎯 Project Goals

- Provide a secure and compliant platform for online pharmacy operations
- Streamline prescription verification and approval process
- Ensure safe medication dispensing with drug interaction checks
- Deliver excellent customer experience with real-time order tracking
- Enable efficient pharmacy management through comprehensive admin tools

---

## ✨ Features

### 🛒 Customer Features

- **User Authentication**
  - OTP-based registration and password reset
  - JWT token authentication
  - Email verification
  - Secure password storage

- **Product Browsing**
  - Search and filter products
  - Category-based navigation
  - Featured and trending products
  - Product details with usage instructions and warnings

- **Shopping Cart**
  - Add/remove items
  - Quantity management
  - Real-time stock validation
  - Abandoned cart email reminders

- **Prescription Management**
  - Upload prescription images (JPG, PNG, PDF)
  - AI-powered OCR for prescription text extraction
  - Prescription status tracking
  - Prescription expiry management

- **Checkout & Payment**
  - Multiple address management
  - Coupon code support
  - Razorpay payment integration (test and live modes)
  - Prescription approval workflow for Rx items
  - Automatic payment gateway opening after approval

- **Order Management**
  - Real-time order tracking
  - Order history
  - Email notifications for all order states:
    - Order placed
    - Processing
    - Shipped
    - Out for delivery
    - Delivered
  - Order cancellation support

### 👨‍⚕️ Pharmacist/Admin Features

- **Django Admin Panel**
  - Product management
  - Category and brand management
  - Prescription review and approval/rejection
  - Order management with status updates
  - User management
  - Payment transaction tracking

- **Prescription Review**
  - View uploaded prescription images
  - Approve or reject prescriptions with notes
  - Bulk prescription approval
  - Automatic order release for payment upon approval

- **Order Fulfillment**
  - Update order status
  - Add tracking information
  - Trigger email notifications
  - View order items and payment history

- **Content Management**
  - CMS for site text editing
  - Hero banner management
  - Newsletter subscriber management
  - Contact message review

### 🤖 AI Features

- **Prescription OCR**
  - Tesseract-based text extraction
  - Medicine name recognition
  - Structured data parsing

- **Drug Interaction Checking**
  - scikit-learn based interaction detection
  - Safety warnings for cart items
  - Prescription validation

- **Symptom Search**
  - AI-powered product recommendations
  - OpenAI integration for natural language queries

- **Chatbot**
  - Customer support automation
  - Product information queries
  - Order status inquiries

### 📧 Email Notifications

Powered by **Brevo (Sendinblue)**:
- Registration OTP
- Password reset OTP
- Welcome email
- Order confirmation
- Prescription review status
- Payment ready notification
- Order status updates (5 states)
- Newsletter subscription/unsubscription
- Abandoned cart reminders

---

## 🛠 Technology Stack

### Backend

- **Framework**: Django 5.1+ (Python web framework)
- **API**: Django REST Framework 3.15+
- **Authentication**: djangorestframework-simplejwt (JWT tokens)
- **Database**: PostgreSQL (production) / SQLite (development)
- **Image Processing**: Pillow 10.4+, OpenCV 4.10+
- **OCR**: Tesseract (pytesseract 0.3.13+)
- **AI/ML**: scikit-learn 1.5+, numpy 1.26+, OpenAI 1.0+
- **Payment**: Razorpay SDK 1.4+
- **Email**: Brevo API
- **Server**: Gunicorn 23.0+ (production)
- **Static Files**: WhiteNoise 6.8+ (with Brotli compression)
- **Cloud Storage**: django-cloudinary-storage 0.3.0+

### Frontend

- **Framework**: React 18.3+
- **Build Tool**: Vite 5.4+
- **Routing**: React Router DOM 6.28+
- **HTTP Client**: Axios 1.7+
- **Icons**: Lucide React 0.468+
- **Notifications**: React Hot Toast 2.4+
- **Styling**: Custom CSS with animations

### DevOps & Tools

- **Version Control**: Git + GitHub
- **Deployment**: Render / Railway / Vercel
- **Environment Management**: python-dotenv
- **CORS**: django-cors-headers
- **Database Migrations**: Django ORM

---

## 📁 Project Structure

```
final_project1/
├── backend/
│   ├── core/                          # Main Django app
│   │   ├── admin.py                   # Django admin configuration
│   │   ├── ai_services.py            # AI features (OCR, interactions, chatbot)
│   │   ├── email_service.py          # Brevo email integration
│   │   ├── models.py                 # Database models
│   │   ├── serializers.py            # DRF serializers
│   │   ├── views.py                  # API views
│   │   ├── urls.py                   # API URL routing
│   │   ├── permissions.py            # Custom permissions
│   │   ├── signals.py                # Django signals (email triggers)
│   │   ├── tests.py                  # Unit tests
│   │   ├── catalog/
│   │   │   └── open-beauty-facts-catalog.json  # Product catalog data
│   │   ├── management/
│   │   │   └── commands/
│   │   │       ├── seed_data.py              # Seed demo data
│   │   │       ├── seed_pharmacy_products.py # Seed real products
│   │   │       ├── generate_product_images.py
│   │   │       ├── send_abandoned_carts.py   # Cron job
│   │   │       ├── test_brevo_email.py       # Email testing
│   │   │       └── debug_rx_orders.py        # Debug tool
│   │   └── migrations/               # Database migrations
│   ├── hane_pharmacy/                # Django project settings
│   │   ├── settings.py               # Main settings
│   │   ├── settings_test.py          # Test settings
│   │   ├── urls.py                   # Project URL routing
│   │   ├── wsgi.py                   # WSGI config
│   │   └── asgi.py                   # ASGI config
│   ├── media/                        # Uploaded files (dev)
│   ├── manage.py                     # Django management script
│   ├── requirements.txt              # Python dependencies
│   ├── .env                          # Environment variables (not in git)
│   ├── .env.example                  # Environment template
│   ├── db.sqlite3                    # SQLite database (dev)
│   └── README.md
│
├── frontend/
│   ├── src/
│   │   ├── components/               # Reusable React components
│   │   │   ├── Navbar.jsx
│   │   │   ├── Footer.jsx
│   │   │   ├── ProductCard.jsx
│   │   │   ├── PrescriptionUploadForm.jsx
│   │   │   └── ...
│   │   ├── pages/                    # Page components
│   │   │   ├── Home.jsx
│   │   │   ├── Shop.jsx
│   │   │   ├── ProductDetail.jsx
│   │   │   ├── Cart.jsx
│   │   │   ├── Checkout.jsx
│   │   │   ├── Account.jsx
│   │   │   ├── Auth.jsx              # Login/Register
│   │   │   ├── Admin.jsx
│   │   │   └── ...
│   │   ├── services/                 # API and utility services
│   │   │   ├── api.js                # Axios configuration
│   │   │   └── auth.js               # Auth helpers
│   │   ├── App.jsx                   # Main app component
│   │   ├── main.jsx                  # Entry point
│   │   ├── styles.css                # Global styles
│   │   └── StorefrontMotion.css      # Animation styles
│   ├── public/                       # Static assets
│   ├── index.html                    # HTML template
│   ├── package.json                  # Node dependencies
│   ├── vite.config.js                # Vite configuration
│   └── README.md
│
├── .github/
│   └── workflows/
│       └── abandoned-cart-reminders.yml  # GitHub Actions cron
├── .gitignore
├── README.md
└── DOCUMENTATION.md
```

---

## 🚀 Installation & Setup

### Prerequisites

- **Python**: 3.10+ (recommended 3.12)
- **Node.js**: 16+ (recommended 18+)
- **npm**: 8+ or yarn
- **PostgreSQL**: 14+ (optional, for production)
- **Git**: Latest version

### Backend Setup

```bash
# 1. Navigate to backend directory
cd backend

# 2. Create virtual environment
python -m venv .venv

# 3. Activate virtual environment
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

# 4. Install dependencies
pip install -r requirements.txt

# 5. Create .env file from example
copy .env.example .env  # Windows
cp .env.example .env    # macOS/Linux

# 6. Edit .env with your configuration (see Environment Configuration section)

# 7. Run database migrations
python manage.py makemigrations core
python manage.py migrate

# 8. Seed database with demo data
python manage.py seed_data

# 9. (Optional) Seed real pharmaceutical products
python manage.py seed_pharmacy_products

# 10. Create superuser for admin access
python manage.py shell -c "from core.models import User; User.objects.create_superuser(email='admin@hanepharmacy.com', password='Admin@123', first_name='Admin', last_name='User')"

# 11. Start development server
python manage.py runserver
```

Backend will be available at: **http://localhost:8000**

Django Admin: **http://localhost:8000/django-admin/**

### Frontend Setup

```bash
# 1. Navigate to frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Start development server
npm run dev
```

Frontend will be available at: **http://localhost:5173**

---

## 🔧 Environment Configuration

### Backend `.env` File

Create `backend/.env` with the following variables:

```env
# Django Settings
SECRET_KEY=your-secret-key-here-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (optional - omit for SQLite)
# DATABASE_URL=postgresql://user:password@localhost:5432/hane_pharmacy

# CORS Settings
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

# Razorpay Payment Gateway
RAZORPAY_KEY_ID=rzp_test_XXXXXXXXXXXXXXXX
RAZORPAY_KEY_SECRET=XXXXXXXXXXXXXXXXXXXXXXXX
RAZORPAY_TEST_MODE=True

# Brevo Email Service
BREVO_API_KEY=xkeysib-XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX
BREVO_SENDER_EMAIL=noreply@yourdomain.com
BREVO_SENDER_NAME=Hane Pharmacy

# OpenAI (for AI features - optional)
OPENAI_API_KEY=sk-XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX

# Cloudinary (for media storage - optional)
CLOUDINARY_CLOUD_NAME=your-cloud-name
CLOUDINARY_API_KEY=your-api-key
CLOUDINARY_API_SECRET=your-api-secret

# Tesseract OCR (path to executable)
# Windows example:
TESSERACT_CMD=C:\Program Files\Tesseract-OCR\tesseract.exe
# macOS/Linux usually auto-detected
```

### Frontend Configuration

Frontend API endpoint is configured in `frontend/src/services/api.js`:

```javascript
const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000/api';
```

To override, create `frontend/.env`:

```env
VITE_API_URL=http://localhost:8000/api
```

---

*[Continue with remaining sections from the full documentation artifact...]*

---

**Version**: 1.0.0  
**Last Updated**: December 2026  
**Authors**: Hane Pharmacy Development Team
