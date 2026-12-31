# 🛒 BhuviShop – Django E-Commerce Platform

\<p align="center">   \<img src="assets/bhuvishop-workflow\.gif" alt="BhuviShop Development to Deployment Workflow" width="100%"> \</p>

\<p align="center">   A full-stack e-commerce application built with Python and Django. \</p>

\<p align="center">   \<a href="[https://django-based-e-commerce-website.vercel.app/](https://django-based-e-commerce-website.vercel.app/)">🌐 Live Demo\</a> •   \<a href="[https://github.com/bhuvi2189/Django-based-E-commerce-Website](https://github.com/bhuvi2189/Django-based-E-commerce-Website)">💻 GitHub Repository\</a> \</p>

---

## 📌 About The Project

BhuviShop is a Django-based e-commerce web application designed to provide a complete online shopping experience.

It includes customer authentication, product browsing, shopping cart, checkout, order management, email notifications, PDF invoices, and a custom admin dashboard.

The application was developed using Python and Django, version-controlled with Git and GitHub, and deployed on Vercel.

## 🚀 Live Application

**Live Website:** [https://django-based-e-commerce-website.vercel.app/](https://django-based-e-commerce-website.vercel.app/)

## ✨ Features

### Customer Features

- User registration and login.
- Product browsing and category filtering.
- Product search and sorting.
- Product detail pages.
- Shopping cart and quantity management.
- Wishlist functionality.
- Checkout and address management.
- Cash on Delivery (COD).
- Demo payment workflow.
- Order history and order tracking.
- Order cancellation.
- Product reviews.
- Return request functionality.
- Email order confirmations.
- PDF invoice generation.

### Admin Dashboard

- Custom admin dashboard.
- Product and category management.
- Order and customer overview.
- Revenue analytics.
- Pending COD collection.
- Coupon management.
- Review management.
- Return request management.
- Low-stock monitoring.
- Recent order overview.

## 🧰 Tech Stack

| Category        | Technology                                                 |
| --------------- | ---------------------------------------------------------- |
| Backend         | Python, Django                                             |
| Frontend        | HTML5, CSS3, Bootstrap 5, JavaScript                       |
| Database        | SQLite (local), Neon PostgreSQL (production configuration) |
| Authentication  | Django Authentication                                      |
| Email           | SMTP                                                       |
| PDF Generation  | ReportLab                                                  |
| Version Control | Git, GitHub                                                |
| Deployment      | Vercel                                                     |

## 🔄 Development Workflow

The following animation represents the implemented development and deployment process:



### Actual Deployment Pipeline

```mermaid
flowchart LR
    A["Local Development"] --> B["Git"]
    B --> C["GitHub Repository"]
    C --> D["Vercel Build & Deployment"]
    D --> E["Live BhuviShop Website"]

    style A fill:#1f6feb,color:#fff
    style B fill:#8957e5,color:#fff
    style C fill:#238636,color:#fff
    style D fill:#d29922,color:#fff
    style E fill:#238636,color:#fff
```

## 🏗️ Application Architecture

```mermaid
flowchart TD
    U["Customer / Admin"] --> F["Frontend - Bootstrap"]
    F --> D["Django Application"]

    D --> A["Accounts"]
    D --> P["Products & Categories"]
    D --> O["Orders & Checkout"]

    A --> DB[("Database")]
    P --> DB
    O --> DB

    D --> E["SMTP Email"]
    D --> PDF["PDF Invoice"]
    D --> AD["Admin Dashboard"]
```

## 🖥️ Local Development Setup

### 1. Clone Repository

```bash
git clone https://github.com/bhuvi2189/Django-based-E-commerce-Website.git
```

### 2. Navigate to Project

```bash
cd Django-based-E-commerce-Website
```

### 3. Create Virtual Environment

```bash
python -m venv .venv
```

Activate on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```bash
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Configure the required settings in your environment:

```env
SECRET_KEY=your-secret-key
DEBUG=True
DATABASE_URL=your-database-url

EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your-email
EMAIL_HOST_PASSWORD=your-app-password
```

Never upload actual passwords, secret keys, or database credentials to GitHub.

### 6. Apply Migrations

```bash
python manage.py migrate
```

### 7. Create Superuser

```bash
python manage.py createsuperuser
```

### 8. Run Development Server

```bash
python manage.py runserver
```

Open:

```text
http://127.0.0.1:8000/
```

Django Admin:

```text
http://127.0.0.1:8000/admin/
```

## ☁️ Deployment on Vercel

The project is connected to GitHub and deployed on Vercel.

Deployment workflow:

1. Develop and test the application locally.
2. Commit changes using Git.
3. Push changes to the GitHub main branch.
4. Vercel detects the connected repository.
5. Vercel builds and deploys the application.
6. Verify the live application.

**Production URL:** [https://django-based-e-commerce-website.vercel.app/](https://django-based-e-commerce-website.vercel.app/)

## 🔮 Future DevOps Integration

The following is a proposed extension of the current project, not a completed CI/CD implementation.

### Planned CI/CD Workflow

```mermaid
flowchart TD
    A["Developer"] --> B["GitHub"]
    B --> C["Jenkins CI/CD"]
    C --> D["Automated Tests"]
    D --> E["Docker Build"]
    E --> F["Docker Image Registry"]
    F --> G["Kubernetes Deployment"]
    G --> H["AWS Cloud Infrastructure"]
    H --> I["Monitoring"]

    style A fill:#1f6feb,color:#fff
    style B fill:#238636,color:#fff
    style C fill:#d29922,color:#fff
    style E fill:#2496ed,color:#fff
    style G fill:#326ce5,color:#fff
    style H fill:#d29922,color:#fff
```

### Planned Technologies

| Technology | Planned Purpose              |
| ---------- | ---------------------------- |
| Docker     | Application containerization |
| Jenkins    | CI/CD automation             |
| Kubernetes | Container orchestration      |
| AWS EC2    | Cloud computing              |
| AWS ECR    | Container image registry     |
| AWS EKS    | Managed Kubernetes           |
| Terraform  | Infrastructure as Code       |
| Prometheus | Monitoring                   |
| Grafana    | Visualization and dashboards |

## 🔐 Security Considerations

- Keep Django secret keys private.
- Use environment variables for sensitive configuration.
- Disable DEBUG in production.
- Configure allowed hosts and trusted origins.
- Protect customer and order information.
- Apply authentication to restricted views.
- Use HTTPS for production traffic.

## 🧪 Testing

Run Django system checks:

```bash
python manage.py check
```

Run the automated test suite:

```bash
python manage.py test
```

Important application workflows to validate:

- Registration and login.
- Product browsing and search.
- Cart and checkout.
- COD and demo payment.
- Order creation and tracking.
- Email notifications.
- Admin dashboard.
- Production deployment.

## 📚 Key Learnings

- Full-stack application development with Django.
- Database models and relationships.
- Authentication and authorization.
- E-commerce business workflows.
- SMTP email integration.
- PDF invoice generation.
- Git and GitHub version control.
- Environment configuration and deployment.
- Cloud deployment concepts.
- Docker, Jenkins, Kubernetes and AWS architecture.

## 👨‍💻 Author

**Bhuvanesh**

B.Tech – Computer Science and Engineering

- GitHub: [https://github.com/bhuvi2189](https://github.com/bhuvi2189)
- LinkedIn: [https://www.linkedin.com/in/thebhuvanesh](https://www.linkedin.com/in/thebhuvanesh)

---

\<p align="center">   ⭐ If you like this project, consider giving it a star! \</p>

\<p align="center">   Built with ❤️ using Python and Django. \</p>
