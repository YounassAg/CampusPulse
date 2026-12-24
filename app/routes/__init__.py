from . import alerts, buildings, docs, health, occupancy, rooms, web


def register_blueprints(app):
    app.register_blueprint(health.bp)
    app.register_blueprint(docs.bp)
    app.register_blueprint(web.bp)
    for module in (buildings, rooms, occupancy, alerts):
        app.register_blueprint(module.bp, url_prefix=f"/api/v1/{module.bp.name}")
