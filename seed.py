import os
from datetime import datetime, timedelta
from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

# Load environment variables
load_dotenv()

# We need to make sure models are registered in Base
from app.database.connection import Base
from app.models.user import User
from app.models.url import URL
from app.auth.security import get_password_hash

def get_db_url():
    url = os.getenv("DATABASE_URL")
    if not url:
        return "postgresql://postgres:postgres@localhost:5432/url_shortener"
    
    # If running outside Docker container and trying to connect to 'db' host, fallback to 'localhost'
    if "db:5432" in url:
        # Check if we are inside a docker container
        if not os.path.exists("/.dockerenv"):
            print("Detected run outside Docker container. Adjusting host 'db' to 'localhost'...")
            url = url.replace("db:5432", "localhost:5432")
    return url

def main():
    db_url = get_db_url()
    print(f"Connecting to database: {db_url}")
    
    engine = create_engine(db_url)
    
    # Make sure all tables are created
    Base.metadata.create_all(bind=engine)
    
    Session = sessionmaker(bind=engine)
    session = Session()
    
    try:
        # 1. Create a Seed User
        test_email = "student@example.com"
        existing_user = session.query(User).filter(User.email == test_email).first()
        
        if existing_user:
            print(f"User {test_email} already exists. Cleaning up existing URLs and recreting...")
            # Remove URLs to recreate fresh seed data
            session.query(URL).filter(URL.owner_id == existing_user.id).delete()
            user = existing_user
        else:
            print(f"Creating seed user: {test_email}")
            user = User(
                email=test_email,
                hashed_password=get_password_hash("password123")
            )
            session.add(user)
            session.commit()
            session.refresh(user)
            
        # 2. Add sample seed URLs
        print("Inserting seed URLs...")
        now = datetime.utcnow()
        
        urls_data = [
            {
                "original_url": "https://fastapi.tiangolo.com/tutorial/bigger-applications/",
                "short_code": "faB1g2",
                "alias": "fastapi-tutorial",
                "expires_at": now + timedelta(days=30), # Active
                "clicks": 45
            },
            {
                "original_url": "https://github.com/google/gemini-cookbook",
                "short_code": "gmC00k",
                "alias": "gemini-cookbook",
                "expires_at": None, # Never expires
                "clicks": 128
            },
            {
                "original_url": "https://www.postgresql.org/docs/current/index.html",
                "short_code": "pgD0cs",
                "alias": "postgres-docs",
                "expires_at": now - timedelta(days=2), # Already Expired URL
                "clicks": 14
            },
            {
                "original_url": "https://docs.docker.com/compose/compose-file/03-compose-file/",
                "short_code": "dkC0mp",
                "alias": "docker-compose-ref",
                "expires_at": now + timedelta(hours=12), # Expires soon
                "clicks": 32
            },
            {
                "original_url": "https://locust.io/",
                "short_code": "lcStio",
                "alias": None, # No custom alias
                "expires_at": now + timedelta(days=90),
                "clicks": 3
            },
            {
                "original_url": "https://pydantic-docs.helpmanual.io/",
                "short_code": "pyDant",
                "alias": "pydantic-guide",
                "expires_at": None,
                "clicks": 87
            },
            {
                "original_url": "https://sqlalchemy.org/",
                "short_code": "sqAlch",
                "alias": None,
                "expires_at": None,
                "clicks": 54
            }
        ]
        
        for data in urls_data:
            url_item = URL(
                original_url=data["original_url"],
                short_code=data["short_code"],
                alias=data["alias"],
                created_at=now - timedelta(days=random_offset_days()),
                expires_at=data["expires_at"],
                clicks=data["clicks"],
                owner_id=user.id
            )
            session.add(url_item)
            
        session.commit()
        print("Database seeded successfully!")
        print("\nSeed User Credentials:")
        print(f"  Email:    {test_email}")
        print("  Password: password123")
        
    except Exception as e:
        session.rollback()
        print(f"Error seeding database: {e}")
    finally:
        session.close()

def random_offset_days():
    # Simple logic to spread creation dates across the last week
    import random
    return random.randint(0, 7)

if __name__ == "__main__":
    main()
