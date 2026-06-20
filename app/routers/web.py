import os
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import FileResponse, RedirectResponse, HTMLResponse
from sqlalchemy.orm import Session

from app.database.connection import get_db
from app.services import url_service
from app.utils.rate_limiter import limiter

router = APIRouter(tags=["Web Routing"])

@router.get("/", response_class=FileResponse)
def read_root():
    # Return index.html from static directory
    static_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    file_path = os.path.join(static_dir, "static", "index.html")
    return file_path

@router.get("/{code}")
@limiter.limit("120/minute")
def redirect_to_url(request: Request, code: str, db: Session = Depends(get_db)):
    # Skip matching static assets or API requests
    if code in ["api", "static", "docs", "redoc", "openapi.json", "favicon.ico"]:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)
        
    db_url = url_service.get_url_by_code_or_alias(db, code)
    
    if not db_url:
        # Return a premium 404 HTML page
        return HTMLResponse(
            content=get_error_html("Link Not Found", "The shortened URL you are trying to access does not exist or has been deleted.", "404"),
            status_code=status.HTTP_404_NOT_FOUND
        )
        
    # Check if expired
    if db_url.expires_at and datetime.utcnow() > db_url.expires_at:
        return HTMLResponse(
            content=get_error_html("Link Expired", f"This shortened link expired on {db_url.expires_at.strftime('%Y-%m-%d %H:%M:%S')} (UTC).", "410"),
            status_code=status.HTTP_410_GONE
        )
        
    # Record analytics click
    url_service.record_click(db, db_url)
    
    # Redirect to the target destination
    return RedirectResponse(url=db_url.original_url, status_code=status.HTTP_307_TEMPORARY_REDIRECT)


def get_error_html(title: str, message: str, code: str) -> str:
    """Helper to return a beautifully designed glassmorphism error/expired page."""
    return f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <meta name="viewport" content="width=device-width, initial-scale=1.0">
        <title>{title} | Smart URL Shortener</title>
        <link href="https://fonts.googleapis.com/css2?family=Outfit:wght@300;400;600;800&display=swap" rel="stylesheet">
        <style>
            :root {{
                --bg-gradient: linear-gradient(135deg, #0f172a 0%, #1e1b4b 100%);
                --card-bg: rgba(30, 41, 59, 0.7);
                --text-main: #f8fafc;
                --text-muted: #94a3b8;
                --accent-red: #ef4444;
                --glass-border: rgba(255, 255, 255, 0.08);
                --shadow: 0 8px 32px 0 rgba(0, 0, 0, 0.37);
            }}
            * {{
                box-sizing: border-box;
                margin: 0;
                padding: 0;
            }}
            body {{
                font-family: 'Outfit', sans-serif;
                background: var(--bg-gradient);
                color: var(--text-main);
                min-height: 100vh;
                display: flex;
                align-items: center;
                justify-content: center;
                padding: 20px;
                overflow: hidden;
            }}
            .container {{
                background: var(--card-bg);
                backdrop-filter: blur(16px);
                -webkit-backdrop-filter: blur(16px);
                border: 1px solid var(--glass-border);
                border-radius: 24px;
                padding: 40px;
                max-width: 500px;
                width: 100%;
                text-align: center;
                box-shadow: var(--shadow);
                position: relative;
                animation: slideUp 0.6s cubic-bezier(0.16, 1, 0.3, 1);
            }}
            @keyframes slideUp {{
                from {{ transform: translateY(40px); opacity: 0; }}
                to {{ transform: translateY(0); opacity: 1; }}
            }}
            .error-code {{
                font-size: 80px;
                font-weight: 800;
                background: linear-gradient(to right, #f43f5e, #f43f5e);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
                margin-bottom: 10px;
                line-height: 1;
            }}
            h1 {{
                font-size: 28px;
                font-weight: 600;
                margin-bottom: 16px;
                background: linear-gradient(to right, #f8fafc, #cbd5e1);
                -webkit-background-clip: text;
                -webkit-text-fill-color: transparent;
            }}
            p {{
                font-size: 16px;
                color: var(--text-muted);
                line-height: 1.6;
                margin-bottom: 30px;
            }}
            .btn {{
                display: inline-block;
                background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
                color: white;
                text-decoration: none;
                padding: 12px 28px;
                border-radius: 12px;
                font-weight: 600;
                transition: all 0.3s ease;
                box-shadow: 0 4px 12px rgba(99, 102, 241, 0.3);
            }}
            .btn:hover {{
                transform: translateY(-2px);
                box-shadow: 0 6px 20px rgba(99, 102, 241, 0.4);
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <div class="error-code">{code}</div>
            <h1>{title}</h1>
            <p>{message}</p>
            <a href="/" class="btn">Back to Home</a>
        </div>
    </body>
    </html>
    """
