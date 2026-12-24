import logging

from flask import jsonify
from marshmallow import ValidationError
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

from ..extensions import db

logger = logging.getLogger(__name__)


class ApiError(Exception):
    def __init__(self, message, status=400, errors=None):
        super().__init__(message)
        self.message, self.status, self.errors = message, status, errors


def success(data=None, message="OK", status=200):
    return jsonify(success=True, message=message, data=data), status


def failure(message, status, errors=None):
    return jsonify(success=False, message=message, errors=errors or {}), status


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def api_error(error):
        db.session.rollback()
        return failure(error.message, error.status, error.errors)

    @app.errorhandler(ValidationError)
    def validation_error(error):
        return failure("Invalid input", 400, error.messages)

    @app.errorhandler(IntegrityError)
    def integrity_error(error):
        db.session.rollback()
        logger.warning("Integrity error: %s", error.orig)
        return failure("Resource conflict", 409)

    @app.errorhandler(HTTPException)
    def http_error(error):
        return failure(error.description, error.code)

    @app.errorhandler(Exception)
    def unexpected_error(error):
        db.session.rollback()
        logger.exception("Unhandled error")
        return failure("Internal server error", 500)
