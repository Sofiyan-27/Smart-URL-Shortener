import string
import random
from datetime import datetime
from typing import Optional, Tuple, List
from sqlalchemy.orm import Session
from sqlalchemy import or_, and_, desc, asc

from app.models.url import URL

def generate_random_code(length: int = 6) -> str:
    characters = string.ascii_letters + string.digits
    return "".join(random.choice(characters) for _ in range(length))

def get_unique_short_code(db: Session) -> str:
    while True:
        code = generate_random_code()
        # Check that the code is not used as a short code or an alias
        exists = db.query(URL).filter(or_(URL.short_code == code, URL.alias == code)).first()
        if not exists:
            return code

def create_url(db: Session, original_url: str, owner_id: int, alias: Optional[str] = None, expires_at: Optional[datetime] = None) -> URL:
    if alias:
        # Check if alias is already taken (either in alias or short_code column)
        alias_exists = db.query(URL).filter(or_(URL.alias == alias, URL.short_code == alias)).first()
        if alias_exists:
            raise ValueError(f"Alias or short code '{alias}' is already in use.")
    
    short_code = get_unique_short_code(db)
    
    db_url = URL(
        original_url=original_url,
        short_code=short_code,
        alias=alias if alias else None,
        expires_at=expires_at,
        owner_id=owner_id,
        clicks=0
    )
    db.add(db_url)
    db.commit()
    db.refresh(db_url)
    return db_url

def get_url_by_code_or_alias(db: Session, code: str) -> Optional[URL]:
    # Look up by either short_code or alias
    return db.query(URL).filter(or_(URL.short_code == code, URL.alias == code)).first()

def record_click(db: Session, db_url: URL) -> URL:
    db_url.clicks += 1
    db.commit()
    db.refresh(db_url)
    return db_url

def get_user_urls(
    db: Session,
    owner_id: int,
    page: int = 1,
    page_size: int = 10,
    search_alias: Optional[str] = None,
    start_date: Optional[datetime] = None,
    end_date: Optional[datetime] = None,
    sort_by: str = "created_at",
    sort_order: str = "desc"
) -> Tuple[List[URL], int]:
    query = db.query(URL).filter(URL.owner_id == owner_id)
    
    # Filter by alias (case-insensitive partial match)
    if search_alias:
        query = query.filter(URL.alias.ilike(f"%{search_alias}%"))
        
    # Filter by creation date range
    if start_date:
        query = query.filter(URL.created_at >= start_date)
    if end_date:
        query = query.filter(URL.created_at <= end_date)
        
    # Sort
    sort_field = URL.created_at
    if sort_by == "clicks":
        sort_field = URL.clicks
    
    if sort_order == "asc":
        query = query.order_by(asc(sort_field))
    else:
        query = query.order_by(desc(sort_field))
        
    # Count total items before pagination
    total_count = query.count()
    
    # Paginate
    offset = (page - 1) * page_size
    urls = query.offset(offset).limit(page_size).all()
    
    return urls, total_count

def update_url(db: Session, db_url: URL, original_url: Optional[str] = None, expires_at: Optional[datetime] = None) -> URL:
    if original_url:
        db_url.original_url = original_url
    
    # We update expires_at. Note that setting it to None removes expiration.
    db_url.expires_at = expires_at
    
    db.commit()
    db.refresh(db_url)
    return db_url

def delete_url(db: Session, db_url: URL) -> bool:
    db.delete(db_url)
    db.commit()
    return True
