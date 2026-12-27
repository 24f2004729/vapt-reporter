# =============================================================================
#  vapt_reporter / backend / app / __init__.py
#  ---------------------------------------------------------------------------
#  Flask Application Factory
#  ---------------------------------------------------------------------------
#  Stateless architecture — no ORM, no database.
#  All report data is received via JSON, processed, and returned as PDF bytes.
# =============================================================================

from flask      import Flask
from flask_cors import CORS


def create_app(config_name: str = "default") -> Flask:
    """
    Application factory.

    Parameters
    ----------
    config_name : 'development' | 'production' | 'default'
    """
    import os
    from config import config_map

    app = Flask(__name__)
    app.config.from_object(config_map[config_name])

    # CORS — allow React dev server
    CORS(app, origins=app.config["CORS_ORIGINS"], supports_credentials=True)

    # Ensure PDF output directory exists
    os.makedirs(app.config["PDF_OUTPUT_DIR"], exist_ok=True)

    # -----------------------------------------------------------------------
    # Register blueprints
    # -----------------------------------------------------------------------
    from app.routes.parser import parser_bp
    from app.routes.report import report_bp
    from app.routes.demo   import demo_bp

    app.register_blueprint(parser_bp, url_prefix="/api/parse")
    app.register_blueprint(report_bp, url_prefix="/api/report")
    app.register_blueprint(demo_bp,   url_prefix="/api/demo")

    return app
