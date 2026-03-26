from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from pathlib import Path
import logging

from app.core.config import settings
from app.core.database import engine, Base

# =====================================================
# REGISTER MODELS
# =====================================================

import app.models  # ensures all models are loaded


# =====================================================
# LOGGING
# =====================================================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

logger = logging.getLogger(__name__)


# =====================================================
# FASTAPI APP
# =====================================================

app = FastAPI(
    title="Verififed Real Estate & Platform Intelligence",
    version=settings.APP_VERSION,
    description="Authentication + Property Management + Verification + Transaction Management",
    debug=settings.DEBUG,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
)


# =====================================================
# CORS
# =====================================================

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# =====================================================
# TRUSTED HOST
# =====================================================

app.add_middleware(
    TrustedHostMiddleware,
    allowed_hosts=["*"] if settings.DEBUG else [
        "realestate.com",
        "api.realestate.com",
        "localhost",
        "127.0.0.1"
    ]
)


# =====================================================
# UPLOAD DIRECTORIES
# =====================================================

UPLOAD_BASE = Path("uploads")

UPLOAD_DIRS = [
    UPLOAD_BASE / "listings",
    UPLOAD_BASE / "kyc_documents",
    UPLOAD_BASE / "profile_photos"
]

for dir_path in UPLOAD_DIRS:
    dir_path.mkdir(parents=True, exist_ok=True)
    logger.info(f"Upload directory ready: {dir_path}")


# =====================================================
# ROUTERS IMPORT
# =====================================================

# Auth + KYC + Property
from app.api.v1.routers import auth, kyc, kyc_admin, property
from app.api.v1.routers import seller_listing, buyer_property, buyer_search, admin_property

# Leads / Marketplace
from app.api.v1.routers import leads
from app.api.v1.routers.lead_bids import router as lead_bids_router
from app.api.v1.routers.commissions import router as commissions_router

# Transaction / Escrow
from app.api.v1.routers import escrow_routes, payment_routes, dispute_routes, admin_routes

# Agreement Engine
from app.api.v1.routers.template import router as template_router
from app.api.v1.routers.clauses import router as clause_router
from app.api.v1.routers.agreement import router as agreement_router
from app.api.v1.routers.signature import router as signature_router
from app.api.v1.routers.versioning import router as versioning_router
from app.api.v1.routers.version_history import router as version_history_router
from app.api.v1.routers.audit import router as audit_router

# Agent APIs
from app.api.v1.routers.performance import router as performance_router
from app.api.v1.routers.agent_reviews import router as agent_reviews_router
from app.api.v1.routers.dashboard import router as dashboard_router

# Builder APIs
from app.api.v1.routers.builder_projects import router as builder_projects_router
from app.api.v1.routers.builder_rera import router as builder_rera_router
from app.api.v1.routers.builder_leads import router as builder_leads_router
from app.api.v1.routers.builder_performance import router as builder_performance_router
from app.api.v1.routers.builder_marketing import router as builder_marketing_router
from app.api.v1.routers.builder_reviews import router as builder_reviews_router

# Verification Engine
from app.api.v1.routers.verification_requests import router as verification_requests_router
from app.api.v1.routers.verification_orchestrator import router as verification_orchestrator_router
from app.api.v1.routers.document_upload import router as document_upload_router
from app.api.v1.routers.report_generator import router as report_generator_router


# =====================================================
# ROUTER REGISTRATION
# =====================================================

API_PREFIX = settings.API_V1_PREFIX

# Auth / KYC
app.include_router(auth.router, prefix=API_PREFIX, tags=["Authentication"])
app.include_router(kyc.router, prefix=API_PREFIX, tags=["KYC"])
app.include_router(kyc_admin.router, prefix=API_PREFIX, tags=["KYC Admin"])

# Property
app.include_router(property.router, prefix=API_PREFIX, tags=["Property"])
app.include_router(seller_listing.router, prefix=API_PREFIX, tags=["Seller Listing"])
app.include_router(admin_property.router, prefix=API_PREFIX, tags=["Admin Property"])
app.include_router(buyer_property.router, prefix=API_PREFIX, tags=["Buyer Property"])
app.include_router(buyer_search.router, prefix=API_PREFIX, tags=["Buyer Search"])



# Agent
app.include_router(performance_router, prefix=API_PREFIX)
app.include_router(agent_reviews_router, prefix=API_PREFIX)
app.include_router(dashboard_router, prefix=API_PREFIX)

# Builder
app.include_router(builder_reviews_router, prefix=API_PREFIX)
app.include_router(builder_projects_router, prefix=API_PREFIX)
app.include_router(builder_rera_router, prefix=API_PREFIX)
app.include_router(builder_leads_router, prefix=API_PREFIX)
app.include_router(builder_performance_router, prefix=API_PREFIX)
app.include_router(builder_marketing_router, prefix=API_PREFIX)

# Verification
app.include_router(verification_requests_router, prefix=API_PREFIX)
app.include_router(document_upload_router, prefix=API_PREFIX)
app.include_router(verification_orchestrator_router, prefix=API_PREFIX)
app.include_router(report_generator_router, prefix=API_PREFIX)




# Leads
app.include_router(leads.router, prefix=API_PREFIX, tags=["Leads"])
app.include_router(lead_bids_router, prefix=API_PREFIX)
app.include_router(commissions_router, prefix=API_PREFIX)

# Escrow / Transactions
app.include_router(escrow_routes.router, prefix=API_PREFIX, tags=["Escrow"])
app.include_router(payment_routes.router, prefix=API_PREFIX, tags=["Payments"])
app.include_router(dispute_routes.router, prefix=API_PREFIX, tags=["Disputes"])
app.include_router(admin_routes.router, prefix=API_PREFIX, tags=["Admin"])

# Agreement Engine
# Agreement Engine (Legal Document Generation)
app.include_router(template_router, prefix=API_PREFIX, tags=["Legal Document Generation"])
app.include_router(clause_router, prefix=API_PREFIX, tags=["Legal Document Generation"])
app.include_router(agreement_router, prefix=API_PREFIX, tags=["Legal Document Generation"])
app.include_router(signature_router, prefix=API_PREFIX, tags=["Legal Document Generation"])
app.include_router(versioning_router, prefix=API_PREFIX, tags=["Legal Document Generation"])
app.include_router(version_history_router, prefix=API_PREFIX, tags=["Legal Document Generation"])
app.include_router(audit_router, prefix=API_PREFIX, tags=["Legal Document Generation"])
# =====================================================
# STARTUP (ASYNC DB)
# =====================================================

@app.on_event("startup")
async def startup():
    logger.info("Starting Real Estate Platform")

    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

        logger.info("Database tables created")

    except Exception as e:
        logger.error(f"Startup DB error: {e}")


# =====================================================
# ROOT
# =====================================================

@app.get("/")
def root():
    return {"message": "Real Estate Platform Running"}


# =====================================================
# RUN
# =====================================================

if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG
    )