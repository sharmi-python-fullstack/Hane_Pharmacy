# 🏥 Hane Pharmacy - Full-Stack E-Commerce Platform

> A modern, feature-rich pharmaceutical e-commerce platform with prescription management, AI-powered features, and integrated payment processing.

[![Python](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![Django](https://img.shields.io/badge/Django-5.1-green.svg)](https://www.djangoproject.com/)
[![React](https://img.shields.io/badge/React-18.3-blue.svg)](https://reactjs.org/)
[![Vite](https://img.shields.io/badge/Vite-5.4-purple.svg)](https://vitejs.dev/)

---

## ✨ Key Features

🔐 **Secure Authentication** - OTP-based registration, JWT authentication  
💊 **Prescription Management** - Upload, review, and approve prescriptions  
🤖 **AI-Powered** - OCR for prescriptions, drug interaction checking, chatbot  
💳 **Razorpay Integration** - Seamless payment processing with test/live modes  
📧 **Email Notifications** - Brevo-powered emails for all order states  
🛒 **Smart Shopping Cart** - Real-time stock validation, abandoned cart recovery  
👨‍⚕️ **Pharmacist Workflow** - Admin panel for prescription approval and order management  
📊 **CMS & Analytics** - Content management and dashboard insights  

---

## 🚀 Quick Start

### Prerequisites

- Python 3.10+ (recommended 3.12)
- Node.js 16+
- PostgreSQL (optional, uses SQLite by default)

### Backend Setup

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate  # Windows
source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
copy .env.example .env  # Configure your environment
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

**Backend**: http://localhost:8000  
**Django Admin**: http://localhost:8000/django-admin/

### Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

**Frontend**: http://localhost:5173

---

## 🎯 Demo Accounts

### Customer Account
```
Email: sharminelofar786@gmail.com
Password: Test@123
```

### Admin Account
```
Email: admin@hanepharmacy.com
Password: Admin@123
```

Access Django admin at: http://localhost:8000/django-admin/

---

## 📋 Core Workflows

### 1. Prescription Order Flow

```mermaid
graph LR
    A[Customer Uploads Rx] --> B[Order Created - PENDING_RX]
    B --> C[Pharmacist Reviews in Admin]
    C --> D[Approve Prescription]
    D --> E[Order Released for Payment]
    E --> F[Razorpay Opens Automatically]
    F --> G[Payment Complete]
    G --> H[Order Fulfilled]
```

### 2. Order Status Progression

**Placed** → **Processing** → **Shipped** → **Out for Delivery** → **Delivered**

Each status change triggers an email notification to the customer.

---

## 🛠 Technology Stack

### Backend
- **Django 5.1** - Web framework
- **Django REST Framework** - API
- **PostgreSQL/SQLite** - Database
- **Razorpay** - Payment gateway
- **Brevo** - Email service
- **Tesseract** - OCR engine
- **OpenAI** - AI features
- **scikit-learn** - Drug interactions

### Frontend
- **React 18** - UI framework
- **Vite** - Build tool
- **React Router** - Navigation
- **Axios** - HTTP client
- **Lucide React** - Icons

---

## 📁 Project Structure

```
final_project1/
├── backend/              # Django REST API
│   ├── core/            # Main app (models, views, serializers)
│   ├── hane_pharmacy/   # Django settings
│   ├── manage.py
│   └── requirements.txt
├── frontend/            # React SPA
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   └── services/
│   ├── package.json
│   └── vite.config.js
├── .github/
│   └── workflows/       # GitHub Actions (cron jobs)
└── README.md
```

---

## 🔧 Environment Configuration

### Backend `.env`

```env
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database (optional)
# DATABASE_URL=postgresql://user:password@localhost/hane_pharmacy

# Razorpay
RAZORPAY_KEY_ID=rzp_test_XXXXXX
RAZORPAY_KEY_SECRET=XXXXXX
RAZORPAY_TEST_MODE=True

# Brevo Email
BREVO_API_KEY=xkeysib-XXXXXX
BREVO_SENDER_EMAIL=noreply@yourdomain.com

# OpenAI (optional)
OPENAI_API_KEY=sk-XXXXXX
```

---

## 🧪 Testing

### Run Backend Tests
```bash
cd backend
python manage.py test core
```

### Test Email Configuration
```bash
python manage.py test_brevo_email your-email@example.com
```

### Debug Prescription Orders
```bash
python manage.py debug_rx_orders
```

---

## 📚 API Documentation

### Authentication
- `POST /api/auth/login/` - Login with email/password
- `POST /api/auth/send-register-otp/` - Send registration OTP
- `POST /api/auth/verify-register-otp/` - Verify OTP and register

### Products
- `GET /api/products/` - List products (with filters)
- `GET /api/products/{slug}/` - Product details
- `GET /api/products/{slug}/substitutes/` - Product substitutes

### Cart
- `GET /api/cart/` - Get cart
- `POST /api/cart/` - Add item
- `PATCH /api/cart/items/{id}/` - Update quantity
- `GET /api/cart/safety/` - Check drug interactions

### Orders
- `POST /api/orders/` - Create order (checkout)
- `GET /api/orders/` - List orders
- `GET /api/orders/{id}/` - Order details

### Prescriptions
- `POST /api/prescriptions/` - Upload prescription
- `GET /api/prescriptions/` - List prescriptions
- `GET /api/prescriptions/{id}/image/` - View prescription image

### Payments
- `POST /api/payments/create-order/` - Create Razorpay order
- `POST /api/payments/verify/` - Verify payment

For complete API documentation, see the full documentation file.

---

## 🚀 Deployment

### Production Checklist

1. Set `DEBUG=False`
2. Change `SECRET_KEY` to a strong random value
3. Configure production database
4. Set up static file serving (WhiteNoise/CDN)
5. Configure HTTPS
6. Use Razorpay live keys
7. Run security check: `python manage.py check --deploy`

### Platforms

- **Render** - Recommended for full-stack deployment
- **Railway** - Alternative with built-in cron jobs
- **Vercel** - Frontend static hosting
- **Heroku** - Traditional PaaS

---

## 🐛 Troubleshooting

### Can't login locally?
Use direct password authentication (not OTP) on the "Sign in" tab.

### Prescription approval doesn't trigger payment?
Run `python manage.py debug_rx_orders` to check prescription-order linkages.

### CORS errors?
Add frontend URL to `CORS_ALLOWED_ORIGINS` in backend `.env`.

### Razorpay not working?
Verify `RAZORPAY_KEY_ID` and `RAZORPAY_KEY_SECRET` in `.env`.

For more troubleshooting, see the complete documentation.

---

## 📝 Management Commands

```bash
# Seed demo data
python manage.py seed_data

# Seed real pharmaceutical products
python manage.py seed_pharmacy_products

# Send abandoned cart reminders (cron job)
python manage.py send_abandoned_carts

# Test email configuration
python manage.py test_brevo_email your-email@example.com

# Debug prescription-order linkages
python manage.py debug_rx_orders

# Generate product images (AI)
python manage.py generate_product_images
```

---

## 🤝 Contributing

1. Fork the repository
2. Create feature branch: `git checkout -b feature/my-feature`
3. Commit changes: `git commit -m "feat: add my feature"`
4. Push to branch: `git push origin feature/my-feature`
5. Submit pull request

---

## 📄 License

This project is for educational purposes. Update license before commercial use.

---

## 📞 Contact

**Email**: sharminelofar786@gmail.com  
**GitHub**: [Hane Pharmacy Repository](https://github.com/sharmi-python-fullstack/Hane_Pharmacy)

---

## 🙏 Acknowledgments

- Django and Django REST Framework teams
- React and Vite communities
- Razorpay for payment integration
- Brevo for email services
- Tesseract OCR team
- All open-source contributors

---

## 📚 Documentation

For detailed documentation including:
- Complete API reference
- Database schema
- Feature implementation details
- Deployment guides
- Advanced troubleshooting

See: **[Complete Project Documentation](./DOCUMENTATION.md)**

---

**Version**: 1.0.0  
**Last Updated**: December 2026

Made with ❤️ by the Hane Pharmacy Team
