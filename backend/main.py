from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
import time
import hashlib
import json
from dotenv import load_dotenv
load_dotenv(override=True)
from app.api import auth, metadata, blueprint, execution, template, data, scenario, limits, cache, audit
from app.core.database import engine, Base
from app.models import sql

# Create Tables
Base.metadata.create_all(bind=engine)

# In-memory store for idempotency keys (in production, use Redis)
_idempotency_cache = {}
IDEMPOTENCY_TTL = 3600  # 1 hour TTL for idempotency keys

app = FastAPI(
    title="AI Data Builder for Salesforce", 
    version="1.0.0",
    description="AI-powered test data generation for Salesforce",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify the frontend URL
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def idempotency_middleware(request: Request, call_next):
    """
    Middleware to handle idempotent requests.
    If an Idempotency-Key header is provided, check if we've seen this request before.
    """
    idempotency_key = request.headers.get("Idempotency-Key") or request.headers.get("X-Idempotency-Key")
    
    if idempotency_key and request.method in ["POST", "PUT", "PATCH"]:
        # Check if we've seen this key before
        if idempotency_key in _idempotency_cache:
            cached = _idempotency_cache[idempotency_key]
            # Check if not expired
            if time.time() < cached.get('expires_at', 0):
                # Return cached response
                return Response(
                    content=cached['response_body'],
                    status_code=cached['status_code'],
                    media_type="application/json",
                    headers={"X-Idempotency-Status": "cached"}
                )
        
        # Process the request
        response = await call_next(request)
        
        # Cache the response
        if response.status_code < 500:  # Don't cache server errors
            body = b""
            async for chunk in response.body_iterator:
                body += chunk
            
            _idempotency_cache[idempotency_key] = {
                'response_body': body,
                'status_code': response.status_code,
                'expires_at': time.time() + IDEMPOTENCY_TTL
            }
            
            return Response(
                content=body,
                status_code=response.status_code,
                media_type="application/json",
                headers=dict(response.headers)
            )
        
        return response
    
    return await call_next(request)


# Register routers
# Legacy routes (for backward compatibility)
app.include_router(auth.router, prefix="/auth", tags=["Authentication"])
app.include_router(metadata.router, prefix="/metadata", tags=["Metadata"])
app.include_router(blueprint.router, prefix="/blueprint", tags=["AI Blueprint"])
app.include_router(execution.router, prefix="/execution", tags=["Execution Engine"])
app.include_router(template.router, prefix="/template", tags=["Data Templates"])

# V1 API Routes (Phase 4 API Contract)
app.include_router(data.router, prefix="/api/v1/data", tags=["Data API v1"])
app.include_router(scenario.router, prefix="/api/v1/scenarios", tags=["Scenarios API v1"])
app.include_router(limits.router, prefix="/api/v1/limits", tags=["Limits API v1"])
app.include_router(cache.router, prefix="/api/v1/cache", tags=["Cache API v1"])
app.include_router(audit.router, prefix="/api/v1/audit", tags=["Audit API v1"])


@app.get("/")
async def root():
    return {
        "message": "Welcome to AI Data Builder API",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/health"
    }


@app.get("/health")
async def health_check():
    return {
        "status": "ok",
        "version": "1.0.0",
        "timestamp": time.time()
    }


@app.get("/api/v1")
async def api_v1_root():
    """
    API v1 root endpoint with available endpoints.
    """
    return {
        "version": "1.0.0",
        "endpoints": {
            "data": "/api/v1/data - Data generation and execution",
            "scenarios": "/api/v1/scenarios - Predefined test scenarios",
            "limits": "/api/v1/limits - Governor limits monitoring",
            "cache": "/api/v1/cache - Cache management",
            "audit": "/api/v1/audit - Audit logging"
        }
    }
