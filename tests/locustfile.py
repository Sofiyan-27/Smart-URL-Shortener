import random
import string
from locust import HttpUser, task, between

def random_string(length: int = 8) -> str:
    letters = string.ascii_lowercase
    return "".join(random.choice(letters) for _ in range(length))

class URLShortenerLoadUser(HttpUser):
    # Simulated think time between user tasks (1 to 3 seconds)
    wait_time = between(1, 3)
    
    # Store user state
    token = None
    email = None
    created_short_codes = []

    def on_start(self):
        """Executed when a simulated user starts. Registers and logs in."""
        self.email = f"load_{random_string(6)}@example.com"
        password = "loadpassword123"
        
        # 1. Register User
        with self.client.post(
            "/api/auth/register",
            json={"email": self.email, "password": password},
            catch_response=True
        ) as response:
            if response.status_code == 201:
                response.success()
            elif response.status_code == 400 and "Email already registered" in response.text:
                # Fallback / safe success if collision occurs
                response.success()
            else:
                response.failure(f"Registration failed: {response.status_code} - {response.text}")
                return

        # 2. Login User
        with self.client.post(
            "/api/auth/login",
            data={"username": self.email, "password": password},
            catch_response=True
        ) as response:
            if response.status_code == 200:
                self.token = response.json().get("access_token")
                response.success()
            else:
                response.failure(f"Login failed: {response.status_code} - {response.text}")
                
        # Prefill a few short URLs for analytics/redirection tasks
        if self.token:
            self.headers = {"Authorization": f"Bearer {self.token}"}
            for _ in range(2):
                self.create_initial_url()

    def create_initial_url(self):
        """Creates initial URLs during startup."""
        payload = {
            "original_url": f"https://example.com/start/{random_string(10)}",
            "alias": f"alias-{random_string(6)}"
        }
        response = self.client.post("/api/urls/", json=payload, headers=self.headers)
        if response.status_code == 201:
            data = response.json()
            # Store short code for later tasks (redirection or analytics)
            self.created_short_codes.append(data.get("short_code"))

    @task(3)
    def list_my_urls(self):
        """Simulate loading the dashboard with list filtering and sorting."""
        if not self.token:
            return
            
        sort_by = random.choice(["created_at", "clicks"])
        sort_order = random.choice(["asc", "desc"])
        self.client.get(
            f"/api/urls/?page=1&page_size=10&sort_by={sort_by}&sort_order={sort_order}",
            headers=self.headers,
            name="/api/urls/ (Dashboard List)"
        )

    @task(2)
    def shorten_new_url(self):
        """Simulate a user shortening a new link (some with custom aliases)."""
        if not self.token:
            return
            
        use_alias = random.choice([True, False])
        payload = {
            "original_url": f"https://example.com/docs/{random_string(15)}"
        }
        if use_alias:
            payload["alias"] = f"alias-{random_string(8)}"
            
        with self.client.post(
            "/api/urls/",
            json=payload,
            headers=self.headers,
            catch_response=True,
            name="/api/urls/ (Shorten Link)"
        ) as response:
            if response.status_code == 201:
                data = response.json()
                self.created_short_codes.append(data.get("short_code"))
                response.success()
            elif response.status_code == 400:
                # Custom alias might be taken, which is a validation error
                response.success()
            else:
                response.failure(f"Failed to shorten URL: {response.status_code}")

    @task(5)
    def hit_redirection(self):
        """Simulate hitting shortened URLs (redirects to long URL)."""
        # If the user has created URLs, hit them. Otherwise hit some seeded ones or random.
        if self.created_short_codes:
            code = random.choice(self.created_short_codes)
        else:
            # Seeded fallback
            code = random.choice(["fastapi-tutorial", "gemini-cookbook"])
            
        # We don't want to follow the redirect since we are load testing our server,
        # not the external target URLs (e.g. github.com, tiangolo.com).
        self.client.get(
            f"/{code}",
            allow_redirects=False,
            name="/{code} (Redirection Request)"
        )

    @task(1)
    def check_analytics(self):
        """Simulate a user opening the analytics details for a link."""
        if not self.token or not self.created_short_codes:
            return
            
        code = random.choice(self.created_short_codes)
        self.client.get(
            f"/api/urls/{code}/analytics",
            headers=self.headers,
            name="/api/urls/{short_code}/analytics (Get Stats)"
        )
