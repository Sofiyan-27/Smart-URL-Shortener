# Smart URL Shortener

A beautiful, high-performance, and secure full-stack URL shortening application built using Python, FastAPI, PostgreSQL, and Docker. This project is structured with clean, modular architecture and includes JWT authentication, custom slug aliases, link expiration limits, rate limiting, and Locust load testing scenarios.

---

## Features

- **🔐 JWT Authentication & Security**: Complete secure user signup, login, and token-based route authorization. Users can only manage and track analytics for their own links.
- **🔗 Custom URL Shortening**: Automatic 6-character short code generation. Support for custom, unique alias slugs (e.g. `/fastapi-docs`).
- **⏳ Link Expiration Support**: Users can optionally set expiration dates. Expired links show a premium "Link Expired" warning page and block redirects.
- **📊 Real-time Dashboard Analytics**: Displays total links shortened, total clicks across all links, and usage velocity calculations (average clicks/day).
- **🔍 Advanced Search & Filtering**: Paginated table rendering with live search by alias, filter by creation date range, and sortable columns (by creation date or click counts).
- **🛡️ Rate Limiting Protection**: Basic IP rate limits implemented via `slowapi` to prevent brute force register/login attempts and endpoint denial-of-service.
- **🐳 Containerized Dev Environment**: Fast, multi-service setup inside Docker Compose with isolated PostgreSQL database persistence and health-check dependencies.
- **📈 Load Testing**: Locust test script representing simulated concurrent user behavior.

---

## Tech Stack

- **Backend Framework**: [FastAPI](https://fastapi.tiangolo.com/) (Python 3.10)
- **Database ORM**: [SQLAlchemy](https://www.sqlalchemy.org/) (2.0)
- **Database**: [PostgreSQL](https://www.postgresql.org/)
- **Rate Limiter**: [SlowAPI](https://github.com/laurentS/slowapi)
- **UI Frontend**: Responsive Glassmorphism Single-Page Application (HTML5, CSS3, Vanilla JS) served natively by FastAPI static files.
- **Testing**: [Locust](https://locust.io/)

---

## Project Structure

```
Smart URL Shortner/
├── app/
│   ├── auth/              # JWT verification & password hashing utilities
│   │   └── security.py
│   ├── database/          # SQLAlchemy engine and connection manager
│   │   └── connection.py
│   ├── models/            # SQLAlchemy declarative models (User, URL)
│   │   ├── user.py
│   │   └── url.py
│   ├── routers/           # FastAPI API endpoints and web routes
│   │   ├── auth.py
│   │   ├── url.py
│   │   └── web.py
│   ├── schemas/           # Pydantic schemas (User, URL validations)
│   │   ├── user.py
│   │   └── url.py
│   ├── services/          # Core database transactions & business logic
│   │   └── url_service.py
│   ├── static/            # Static SPA frontend assets (HTML, CSS, JS)
│   │   ├── css/
│   │   │   └── styles.css
│   │   ├── js/
│   │   │   └── app.js
│   │   └── index.html
│   ├── utils/             # Helper components (rate limiters)
│   │   └── rate_limiter.py
│   └── main.py            # FastAPI main application instance
├── tests/
│   └── locustfile.py      # Locust load testing script
├── .env.example           # Reference environment variables
├── .env                   # Local active environment variables
├── Dockerfile             # FastAPI backend container configuration
├── docker-compose.yml     # Multi-container network setup
├── requirements.txt       # Python package dependencies
├── seed.py                # Database seeding script (test users & links)
└── README.md              # Project documentation
```

---

## Getting Started (Docker Compose Setup)

The fastest way to spin up the application along with PostgreSQL is using Docker Compose.

### 1. Prerequisites
Ensure you have **Docker** and **Docker Compose** installed on your machine.

### 2. Prepare Environment variables
Create a `.env` file based on the example template:
```bash
cp .env.example .env
```
*(By default, the `.env` settings are already set up to connect to the PostgreSQL service container `db`.)*

### 3. Build & Run Containers
Run the build and start command:
```bash
docker-compose up --build
```
This starts two services:
1. `url_shortener_db`: PostgreSQL 16 on port `5432`
2. `url_shortener_web`: FastAPI backend serving the web page and APIs on port `8000`

Once healthy, open your browser and navigate to:
👉 **[http://localhost:8000](http://localhost:8000)** to view the dashboard interface.

---

## Database Seeding

You can populate the database with dummy users and several pre-configured URLs (including click statistics and custom aliases) using the seeding script.

### Seeding via Docker container (Recommended)
Open a new terminal window and execute the seed script inside the running web container:
```bash
docker-compose exec web python seed.py
```

### Seeding from Local Host
If you are running the database locally outside Docker, make sure your `.env` connects to `localhost:5432`, activate your virtual environment, and run:
```bash
pip install -r requirements.txt
python seed.py
```

**Seeded Account Credentials:**
- **Email**: `student@example.com`
- **Password**: `password123`

---

## API Documentation

FastAPI automatically generates interactive documentation for all routes.

- **Swagger UI (Interactive API Explorer)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc (Detailed Spec view)**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

You can log in directly inside Swagger UI using the standard **Authorize** button by inputting the seed user credentials.

---

## Local Run (Without Docker)

If you prefer to run the application directly on your host machine:

1. **Install PostgreSQL** on your system and create a database named `url_shortener`.
2. **Update your `.env`** file:
   ```env
   DATABASE_URL=postgresql://<username>:<password>@localhost:5432/url_shortener
   ```
3. **Create a virtual environment** and install dependencies:
   ```bash
   python -m venv venv
   # On Windows:
   venv\Scripts\activate
   # On Linux/macOS:
   source venv/bin/activate
   
   pip install -r requirements.txt
   ```
4. **Seed the database**:
   ```bash
   python seed.py
   ```
5. **Run the development server**:
   ```bash
   uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
   ```

---

## Load Testing with Locust

Locust is used to simulate user load on the shortening endpoints, redirects, and analytics query paths.

1. **Install Locust**:
   Make sure locust is installed (included in `requirements.txt`).
   ```bash
   pip install locust
   ```
2. **Run Locust Test**:
   Execute from the root directory:
   ```bash
   locust -f tests/locustfile.py
   ```
3. **Open Locust UI**:
   Open **[http://localhost:8089](http://localhost:8089)** in your browser.
   - Enter **Host**: `http://localhost:8000`
   - Set **Number of users** (e.g., `100`) and **Spawn rate** (e.g., `10`).
   - Click **Start swarming** to monitor real-time request rates, failures, response times, and failure reports.
