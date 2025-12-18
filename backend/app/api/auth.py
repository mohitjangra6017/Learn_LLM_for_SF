from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import RedirectResponse
import requests
from urllib.parse import urlencode
from app.core.config import settings

router = APIRouter()

@router.get("/login")
def login_via_salesforce():
    """
    Redirects the user to the Salesforce Login page.
    """
    params = {
        "response_type": "code",
        "client_id": settings.SF_CLIENT_ID,
        "redirect_uri": settings.SF_REDIRECT_URI,
        "prompt": "login consent", # Force login to ensure we get a fresh session
    }
    url = f"{settings.SF_LOGIN_URL}/services/oauth2/authorize?{urlencode(params)}"
    return {"url": url}

@router.post("/jwt-login")
def login_via_jwt():
    """
    Performs server-side login using the configured Private Key (JWT Bearer Flow).
    Returns the access token and instance URL to the frontend.
    """
    try:
        from app.services.salesforce_service import SalesforceService
        # This will auto-login using settings.SF_PRIVATE_KEY_PATH
        service = SalesforceService()
        
        if not service.sf:
             raise HTTPException(status_code=500, detail="JWT Login failed to initialize client")

        return {
            "access_token": service.sf.session_id,
            "instance_url": service.sf.sf_instance,
            "message": "Successfully connected via JWT"
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"JWT Connection Failed: {str(e)}")

@router.get("/callback")
def salesforce_callback(code: str):
    """
    Exchanges the authorization code for an access token.
    """
    if not code:
        raise HTTPException(status_code=400, detail="Authorization code missing")

    token_url = f"{settings.SF_LOGIN_URL}/services/oauth2/token"
    payload = {
        "grant_type": "authorization_code",
        "client_id": settings.SF_CLIENT_ID,
        "client_secret": settings.SF_CLIENT_SECRET,
        "redirect_uri": settings.SF_REDIRECT_URI,
        "code": code,
    }

    try:
        response = requests.post(token_url, data=payload)
        response.raise_for_status()
        tokens = response.json()
        
        access_token = tokens.get("access_token")
        instance_url = tokens.get("instance_url")
        
        # Redirect to Frontend with tokens
        frontend_url = "http://localhost:5173" # Should be in settings
        redirect_url = f"{frontend_url}?access_token={access_token}&instance_url={instance_url}"
        
        return RedirectResponse(url=redirect_url)
        
    except requests.exceptions.RequestException as e:
        raise HTTPException(status_code=400, detail=f"Failed to exchange token: {str(e)}")
