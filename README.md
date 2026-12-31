# BhuviShop – Django E-Commerce Website

A full-stack e-commerce web application built using Python and Django. The platform provides a complete online shopping experience with product management, cart, checkout, order tracking, customer accounts, and a custom admin dashboard.

## Project Links

- **Live Demo:** https://django-based-e-commerce-website.vercel.app/
- **GitHub Repository:** https://github.com/bhuvi2189/Django-based-E-commerce-Website
- **Developer:** https://www.linkedin.com/in/thebhuvanesh

## Project Overview

BhuviShop is designed to simulate a real-world e-commerce platform. Customers can browse products, manage their shopping carts, place orders, track deliveries, and manage their accounts.

Administrators can manage products, categories, orders, customers, coupons, reviews, and return requests through a custom dashboard.

## Features

### Customer Features

- User registration and login
- Product browsing and category filtering
- Product search and price sorting
- Product detail pages
- Shopping cart management
- Wishlist functionality
- Checkout system
- Cash on Delivery (COD)
- Demo payment workflow
- Order history and order tracking
- Order cancellation
- Product return requests
- Product reviews
- Email order confirmations
- PDF invoice generation
- Saved checkout addresses

### Admin Dashboard

- Custom admin dashboard
- Product and category management
- Order management
- Customer overview
- Revenue analytics
- Pending COD collection
- Coupon management
- Review management
- Return request management
- Low-stock alerts
- Recent order monitoring

## Technology Stack

| Category | Technologies |
|---|---|
| Backend | Python, Django |
| Frontend | HTML, CSS, Bootstrap 5, JavaScript |
| Database | SQLite, PostgreSQL |
| Production Database | Neon PostgreSQL |
| Containerization | Docker, Docker Compose |
| Application Server | Gunicorn |
| Email | SMTP |
| PDF Generation | ReportLab |
| Deployment | Vercel |
| Version Control | Git, GitHub |

## Project Structure

```text
BhuviShop/
│
├── accounts/
│   ├── models.py
│   ├── views.py
│   └── urls.py
│
├── product/
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── templates/
│
├── shop/
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
│
├── media/
├── static/
├── templates/
│
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── requirements.txt
├── manage.py
└── README.md
```

## Run Locally

### Prerequisites

- Python 3.13
- Git
- Docker Desktop (for Docker setup)

### Installation

**1. Clone the repository**

```bash
git clone https://github.com/bhuvi2189/Django-based-E-commerce-Website.git
```

**2. Navigate to the project directory**

```bash
cd Django-based-E-commerce-Website
```

**3. Create a virtual environment**

```bash
python -m venv .venv
```

**4. Activate the virtual environment**

Windows PowerShell:

```powershell
.venv\Scripts\Activate.ps1
```

**5. Install dependencies**

```bash
pip install -r requirements.txt
```

**6. Apply database migrations**

```bash
python manage.py migrate
```

**7. Create a superuser**

```bash
python manage.py createsuperuser
```

**8. Start the development server**

```bash
python manage.py runserver
```

Open the application:

http://127.0.0.1:8000/

## Run with Docker

The project includes Docker Compose configuration to run Django and PostgreSQL in separate containers.

**1. Build and start containers**

```bash
docker compose up --build -d
```

**2. Check running containers**

```bash
docker compose ps
```

**3. View application logs**

```bash
docker compose logs web
```

**4. Access the application**

http://localhost:8000/

**5. Stop containers**

```bash
docker compose down
```

### Docker Components

- Django application container
- PostgreSQL 16 database container
- Gunicorn application server
- Persistent PostgreSQL volume
- Database health check
- Docker Compose service orchestration

Note: The included Docker Compose credentials are for local testing only. Use secure environment variables before production deployment. The Docker PostgreSQL database is separate from the live production database.

## Deployment

The application is currently deployed on Vercel.

- Application hosting: Vercel
- Production database: Neon PostgreSQL
- Source code management: GitHub

## DevOps Roadmap

Planned improvements and integrations:

- Jenkins for CI/CD automation
- AWS EC2 for cloud hosting
- AWS ECR for container image management
- Kubernetes for container orchestration
- Terraform for Infrastructure as Code
- Prometheus and Grafana for monitoring

These integrations are planned and are not currently part of the live production deployment.

## Validation

Run Django system checks:

```bash
python manage.py check
```

Run automated tests:

```bash
python manage.py test
```

## Author

**Bhuvanesh**

B.Tech – Computer Science and Engineering

- GitHub: https://github.com/bhuvi2189
- LinkedIn: https://www.linkedin.com/in/thebhuvanesh

---

**BhuviShop – Built with Python and Django.**