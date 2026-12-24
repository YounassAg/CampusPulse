import logging

from flask import Blueprint
from sqlalchemy import text

from ..extensions import db
from ..utils.responses import failure, success

bp = Blueprint("health", __name__)
logger = logging.getLogger(__name__)


@bp.get("/health")
def health():
    try:
        db.session.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Health check failed")
        return failure("Database unavailable", 503)
    return success({"status": "healthy", "database": "up"}, "CampusPulse is running")
