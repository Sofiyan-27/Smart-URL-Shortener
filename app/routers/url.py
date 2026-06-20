import os
from datetime import datetime
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, Query, Request
from sqlalchemy.orm import Session
from dotenv import load_dotenv

from app.database.connection import get_db
from app.auth.security import get_current_user
from app.models.user import User
from app.schemas.url import URLCreate, URLUpdate, URLResponse, URLListResponse
from app.services import url_service
from app.utils.rate_limiter import limiter

load_dotenv()

BASE_URL = os.getenv("BASE_URL", "http://localhost:8000")

router = APIRouter(prefix="/api/urls", tags=["URL Management"])

def format_url_response(db_url, base_url: str) -> URLResponse:
    # Use alias if present, otherwise fall back to short_code
    code_to_use = db_url.alias if db_url.alias else db_url.short_code
    response_url = URLResponse.from_orm(db_url)
    response_url.short_url = f"{base_url}/{code_to_use}"
    return response_url

@router.post("/", response_model=URLResponse, status_code=status.HTTP_201_CREATED)
@limiter.limit("20/minute")
def create_shortened_url(
    request: Request,
    url_data: URLCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    try:
        db_url = url_service.create_url(
            db=db,
            original_url=url_data.original_url,
            owner_id=current_user.id,
            alias=url_data.alias,
            expires_at=url_data.expires_at
        )
        return format_url_response(db_url, BASE_URL)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )

@router.get("/", response_model=URLListResponse)
@limiter.limit("60/minute")
def list_urls(
    request: Request,
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    search: Optional[str] = Query(None, description="Search by alias"),
    start_date: Optional[datetime] = Query(None, description="Filter by creation date (start)"),
    end_date: Optional[datetime] = Query(None, description="Filter by creation date (end)"),
    sort_by: str = Query("created_at", pattern="^(created_at|clicks)$", description="Sort field"),
    sort_order: str = Query("desc", pattern="^(asc|desc)$", description="Sort order"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_urls, total_count = url_service.get_user_urls(
        db=db,
        owner_id=current_user.id,
        page=page,
        page_size=page_size,
        search_alias=search,
        start_date=start_date,
        end_date=end_date,
        sort_by=sort_by,
        sort_order=sort_order
    )
    
    formatted_urls = [format_url_response(url, BASE_URL) for url in db_urls]
    
    import math
    pages = math.ceil(total_count / page_size) if total_count > 0 else 1
    
    return URLListResponse(
        urls=formatted_urls,
        total=total_count,
        page=page,
        pages=pages
    )

@router.get("/{short_code}/analytics", response_model=URLResponse)
@limiter.limit("60/minute")
def get_url_analytics(
    request: Request,
    short_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_url = url_service.get_url_by_code_or_alias(db, short_code)
    # Check existence and ownership
    if not db_url or db_url.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shortened URL not found"
        )
    return format_url_response(db_url, BASE_URL)

@router.put("/{short_code}", response_model=URLResponse)
@limiter.limit("20/minute")
def update_shortened_url(
    request: Request,
    short_code: str,
    url_data: URLUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_url = url_service.get_url_by_code_or_alias(db, short_code)
    # Check existence and ownership
    if not db_url or db_url.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shortened URL not found"
        )
    
    updated_db_url = url_service.update_url(
        db=db,
        db_url=db_url,
        original_url=url_data.original_url,
        expires_at=url_data.expires_at
    )
    return format_url_response(updated_db_url, BASE_URL)

@router.delete("/{short_code}", status_code=status.HTTP_204_NO_CONTENT)
@limiter.limit("30/minute")
def delete_shortened_url(
    request: Request,
    short_code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    db_url = url_service.get_url_by_code_or_alias(db, short_code)
    # Check existence and ownership
    if not db_url or db_url.owner_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Shortened URL not found"
        )
    
    url_service.delete_url(db, db_url)
    return None
