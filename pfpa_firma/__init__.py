"""PFPA-FIRMA: sellado de documentos institucionales con identidad del Directorio Activo."""

import logging
import os

from flask import Flask

from .almacenamiento import Almacenamiento
from .config import Configuracion
from .datos import BaseDatos
from . import firma
from .identidad import crear_proveedor


def _leer_version():
    ruta = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "VERSION")
    try:
        with open(ruta, encoding="utf-8") as f:
            return f.read().strip()
    except OSError:
        return "desconocida"


__version__ = _leer_version()


def create_app(cfg=None, proveedor=None):
    cfg = cfg or Configuracion()
    app = Flask(__name__)
    app.config.update(cfg.como_flask())
    app.extensions["pfpa"] = {
        "cfg": cfg,
        "bd": BaseDatos(cfg.BASE_DATOS_URL),
        "almacen": Almacenamiento(cfg.DIRECTORIO_DOCUMENTOS),
        "identidad": proveedor or crear_proveedor(cfg),
        "llave": firma.cargar(cfg),
        "version": __version__,
    }
    app.extensions["pfpa"]["bd"].inicializar()

    if not app.logger.handlers:
        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

    if cfg.DETRAS_DE_PROXY:
        from werkzeug.middleware.proxy_fix import ProxyFix
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)

    from datetime import datetime
    from .documento import ZONA_MEXICO

    @app.template_filter("hora_local")
    def _hora_local(valor):
        for formato in ("%Y-%m-%dT%H:%M:%S.%fZ", "%Y-%m-%dT%H:%M:%SZ"):
            try:
                dt = datetime.strptime(valor, formato).replace(tzinfo=__import__("datetime").timezone.utc)
                break
            except (TypeError, ValueError):
                continue
        else:
            return valor
        return dt.astimezone(ZONA_MEXICO).strftime("%d/%m/%Y %H:%M")

    from .web import bp
    app.register_blueprint(bp)
    return app
