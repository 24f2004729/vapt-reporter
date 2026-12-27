# =============================================================================
#  vapt_reporter / backend / config.py
#  ---------------------------------------------------------------------------
#  Central configuration for the VAPT Report Generator Flask backend.
#  Stateless design — no database required.  All report data is passed
#  in the request body and processed in-memory per request.
# =============================================================================

import os
from datetime import timedelta


class Config:
    # -----------------------------------------------------------------------
    # Flask
    # -----------------------------------------------------------------------
    SECRET_KEY = os.environ.get("SECRET_KEY", "vapt-dev-secret-change-in-prod")
    DEBUG      = False
    TESTING    = False

    # -----------------------------------------------------------------------
    # File uploads (for Nmap/Nessus/Burp XML files)
    # -----------------------------------------------------------------------
    MAX_CONTENT_LENGTH = 50 * 1024 * 1024   # 50 MB max upload
    UPLOAD_EXTENSIONS  = {".xml", ".nessus"}

    # -----------------------------------------------------------------------
    # PDF generation
    # -----------------------------------------------------------------------
    PDF_OUTPUT_DIR = "/tmp/generated" if os.environ.get("VERCEL") else os.path.join(os.path.dirname(__file__), "generated")
    COMPANY_NAME   = os.environ.get("COMPANY_NAME", "CyberSec Consultants")

    # -----------------------------------------------------------------------
    # CORS
    # -----------------------------------------------------------------------
    CORS_ORIGINS = os.environ.get("CORS_ORIGINS", "http://localhost:3000").split(",")


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


config_map = {
    "development": DevelopmentConfig,
    "production":  ProductionConfig,
    "default":     DevelopmentConfig,
}
