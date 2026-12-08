from flask import Flask

from src.application.emision.specs import ESPECIFICACIONES
from src.infrastructure.http.request_logging import register_request_logging
from src.infrastructure.http.routes.catalogos_routes import catalogos_bp
from src.infrastructure.http.routes.emitidos_routes import build_documento_blueprint
from src.infrastructure.http.routes.empresas_routes import empresas_bp
from src.infrastructure.http.routes.establecimientos_routes import establecimientos_bp
from src.infrastructure.http.routes.logs_routes import logs_bp
from src.infrastructure.http.routes.puntos_emision_routes import puntos_emision_bp


def _default_container():
    from src.composition.container import container
    return container


def create_app(container_getter=None) -> Flask:
    """API de emision de comprobantes electronicos (SRI Ecuador) y su configuracion.

    No trae autenticacion: exponerla detras de un gateway/proxy que la agregue, o registrar un
    `before_request` propio antes de publicarla.
    """
    app = Flask(__name__)
    # Configuracion del emisor
    app.register_blueprint(empresas_bp, url_prefix="/api/empresas")
    app.register_blueprint(establecimientos_bp, url_prefix="/api/establecimientos")
    app.register_blueprint(puntos_emision_bp, url_prefix="/api/puntos-emision")
    app.register_blueprint(catalogos_bp, url_prefix="/api/catalogos")
    # Emision: un blueprint por tipo de comprobante
    for clave, spec in ESPECIFICACIONES.items():
        app.register_blueprint(build_documento_blueprint(clave), url_prefix=f"/api/emitidos/{spec.ruta_url}")
    # Trazabilidad
    app.register_blueprint(logs_bp, url_prefix="/api/logs")
    getter = container_getter or _default_container
    register_request_logging(app, lambda: getter().activity_logger)
    return app
