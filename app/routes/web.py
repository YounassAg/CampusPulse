from flask import Blueprint, current_app

bp = Blueprint("web", __name__)


@bp.get("/")
def index():
    return current_app.send_static_file("index.html")
