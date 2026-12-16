"""Interfaz web: inicio de sesión, carga del PDF, vista previa, descarga y lista propia paginada."""

import hmac
import io
import json
import secrets
import time
from functools import wraps

from flask import (Blueprint, abort, current_app, flash, g, redirect, render_template, request, send_file,
                   session, url_for)

from . import datos, formulario_pdf, servicio
from . import motor_formatos as mf
from . import solicitudes as sol
from .datos import registrar_evento
from .identidad import CredencialesInvalidas, ProveedorNoDisponible

bp = Blueprint("web", __name__)

POR_PAGINA = 20


def _ctx():
    return current_app.extensions["pfpa"]


def _ip():
    return request.remote_addr


# ------------------------------------------------------------- sesión y CSRF

@bp.before_app_request
def _cargar_sesion():
    g.usuario = None
    usuario_id = session.get("usuario_id")
    if not usuario_id:
        return
    limite = _ctx()["cfg"].SESION_MINUTOS_INACTIVIDAD * 60
    if time.time() - session.get("ultimo", 0) > limite:
        session.clear()
        flash("La sesión expiró por inactividad.", "aviso")
        return
    session["ultimo"] = int(time.time())
    g.usuario = datos.obtener_usuario(_ctx()["bd"], usuario_id)
    if g.usuario is None:
        session.clear()


@bp.before_app_request
def _verificar_csrf():
    if request.method == "POST":
        esperado = session.get("csrf")
        recibido = request.form.get("csrf", "")
        if not esperado or not hmac.compare_digest(esperado, recibido):
            abort(400)


@bp.app_context_processor
def _plantillas():
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(32)
    usuario = g.get("usuario")
    return {"csrf": session["csrf"], "usuario": usuario, "version": _ctx()["version"],
            "cfg": _ctx()["cfg"], "mis_grupos": sol.grupos_de(usuario) if usuario else set()}


@bp.after_app_request
def _encabezados(respuesta):
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    # SAMEORIGIN: la vista previa muestra el PDF en un marco de la propia aplicación.
    respuesta.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
    respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
    respuesta.headers.setdefault(
        "Content-Security-Policy",
        "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
        "frame-src 'self' blob:; object-src 'none'; base-uri 'none'; form-action 'self'; "
        "frame-ancestors 'self'")
    respuesta.headers.setdefault("Cache-Control", "no-store")
    return respuesta


def requiere_grupo(grupo):
    def decorador(vista):
        @wraps(vista)
        def envoltura(*a, **k):
            if g.usuario is None:
                return redirect(url_for("web.entrar"))
            if grupo not in sol.grupos_de(g.usuario):
                if request.method == "GET" and vista.__name__ == "inicio":
                    return redirect(url_for("web.formatos"))
                abort(403)
            return vista(*a, **k)
        return envoltura
    return decorador


def requiere_sesion(vista):
    @wraps(vista)
    def envoltura(*a, **k):
        if g.usuario is None:
            return redirect(url_for("web.entrar"))
        return vista(*a, **k)
    return envoltura


# -------------------------------------------------------------------- vistas

@bp.route("/entrar", methods=["GET", "POST"])
def entrar():
    if g.usuario:
        return redirect(url_for("web.inicio"))
    if request.method == "POST":
        usuario = request.form.get("usuario", "")[:128]
        contrasena = request.form.get("contrasena", "")[:256]
        try:
            identidad = _ctx()["identidad"].autenticar(usuario, contrasena)
        except CredencialesInvalidas:
            _evento("ACCESO_FALLIDO", detalle=usuario[:64])
            flash("Usuario o contraseña incorrectos, o la cuenta no tiene acceso a PFPA-FIRMA.", "error")
            return render_template("entrar.html", usuario=usuario), 401
        except ProveedorNoDisponible:
            current_app.logger.exception("Directorio Activo no disponible")
            flash("No fue posible contactar al Directorio Activo. Intente más tarde.", "error")
            return render_template("entrar.html", usuario=usuario), 503
        usuario_id = datos.sincronizar_usuario(_ctx()["bd"], identidad)
        session.clear()  # evita fijación de sesión
        session.permanent = True
        session["usuario_id"] = usuario_id
        session["ultimo"] = int(time.time())
        session["csrf"] = secrets.token_urlsafe(32)
        _evento("ACCESO", usuario_id=usuario_id)
        return redirect(url_for("web.inicio"))
    return render_template("entrar.html", usuario="")


@bp.route("/salir", methods=["POST"])
def salir():
    if g.usuario:
        _evento("SALIDA", usuario_id=g.usuario["id"])
    session.clear()
    return redirect(url_for("web.entrar"))


@bp.route("/")
@requiere_grupo("DDT")
def inicio():
    """Constancias de la DDT sobre PDF (solo titular y jefes de departamento)."""
    return render_template("inicio.html", ultima=session.pop("ultima_operacion", None))


@bp.route("/documentos")
@requiere_sesion
def documentos():
    bd = _ctx()["bd"]
    total = datos.contar_documentos_de_usuario(bd, g.usuario["id"])
    paginas = max(1, -(-total // POR_PAGINA))
    try:
        pagina = min(max(1, int(request.args.get("pagina", 1))), paginas)
    except ValueError:
        pagina = 1
    filas = datos.documentos_de_usuario(bd, g.usuario["id"], POR_PAGINA, (pagina - 1) * POR_PAGINA)
    for fila in filas:
        if fila["tipo"] == "SOLICITUD":
            s = sol.obtener(bd, fila["id"])
            defn = mf.cargar(s["formato_codigo"])
            fila["nombre"] = f"{defn['codigo']} · {defn['titulo']}"
            fila["requeridos"] = len(mf.validaciones_requeridas(defn, s["datos"]))
    return render_template(
        "documentos.html", operaciones=filas,
        pagina=pagina, paginas=paginas, total=total,
        desde=(pagina - 1) * POR_PAGINA + 1 if total else 0,
        hasta=min(pagina * POR_PAGINA, total),
        numeros=_numeros_pagina(pagina, paginas),
    )


@bp.route("/formatos")
@requiere_sesion
def formatos():
    return render_template("formatos.html", en_linea=mf.listar(), formatos=_cargar_formatos())


# ------------------------------------------------------ solicitudes en línea

def _formato_o_404(codigo):
    try:
        return mf.cargar(codigo)
    except mf.FormatoNoEncontrado:
        abort(404)


def _solicitud_propia_borrador(solicitud_id):
    s = sol.obtener(_ctx()["bd"], solicitud_id)
    if s is None or s["usuario_id"] != g.usuario["id"]:
        abort(404)
    return s


def _form(defn, datos, solicitud=None, errores=None, generales=None, observaciones=""):
    return render_template("formulario.html", defn=defn, datos=datos, solicitud=solicitud,
                           vals=mf.valores_formulario(defn, datos),
                           errores=errores or {}, generales=generales or [], observaciones=observaciones or "",
                           visible=mf.condicion_propia, seccion_visible=mf.seccion_visible,
                           quien=mf.quien_valida,
                           como_json=lambda x: json.dumps(x or {}, ensure_ascii=False))


@bp.route("/formatos/<codigo>/nuevo")
@requiere_sesion
def solicitud_nueva(codigo):
    defn = _formato_o_404(codigo)
    return _form(defn, mf.normalizar(defn, {}, g.usuario))


@bp.route("/solicitudes/<solicitud_id>/editar")
@requiere_sesion
def solicitud_editar(solicitud_id):
    s = _solicitud_propia_borrador(solicitud_id)
    if s["estado"] != sol.BORRADOR:
        return redirect(url_for("web.solicitud_detalle", solicitud_id=solicitud_id))
    defn = _formato_o_404(s["formato_codigo"])
    return _form(defn, s["datos"], s, observaciones=s["observaciones"])


@bp.route("/solicitudes/guardar", methods=["POST"])
@requiere_sesion
def solicitud_guardar():
    c = _ctx()
    defn = _formato_o_404(request.form.get("codigo", ""))
    solicitud_id = request.form.get("solicitud_id") or None
    try:
        r = sol.guardar_borrador(c["bd"], g.usuario, defn["codigo"], request.form,
                                 request.form.get("observaciones", ""), solicitud_id, _ip())
    except sol.SolicitudRechazada as e:
        flash(str(e), "error")
        return redirect(url_for("web.documentos"))
    if request.form.get("accion") != "sellar":
        flash("Borrador guardado. Puede continuar después desde Mis documentos sellados.", "exito")
        return redirect(url_for("web.solicitud_editar", solicitud_id=r.solicitud_id))
    if r.valido:
        try:
            r = sol.sellar(c["bd"], c["almacen"], c["cfg"], c["llave"], g.usuario, r.solicitud_id, _ip())
        except sol.SolicitudRechazada as e:
            flash(str(e), "error")
            return redirect(url_for("web.solicitud_editar", solicitud_id=r.solicitud_id))
    if not r.valido:
        s = sol.obtener(c["bd"], r.solicitud_id)
        return _form(defn, s["datos"], s, r.errores, r.generales, s["observaciones"]), 400
    s = sol.obtener(c["bd"], r.solicitud_id)
    session["solicitud_sellada"] = s["folio"]
    return redirect(url_for("web.solicitud_detalle", solicitud_id=r.solicitud_id))


@bp.route("/solicitudes/<solicitud_id>/previa")
@requiere_sesion
def solicitud_previa(solicitud_id):
    """Vista previa del formato de un borrador, sin folio ni sellos."""
    s = _solicitud_propia_borrador(solicitud_id)
    defn = _formato_o_404(s["formato_codigo"])
    datos_previa = dict(s["datos"])
    if mf.campo_fecha(defn):
        datos_previa[mf.campo_fecha(defn)["id"]] = ""
    pdf = formulario_pdf.generar(defn, datos_previa, "(se asigna al sellar)")
    respuesta = send_file(io.BytesIO(pdf), mimetype="application/pdf", download_name="vista-previa.pdf")
    respuesta.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
    return respuesta


@bp.route("/solicitudes/<solicitud_id>/eliminar", methods=["POST"])
@requiere_sesion
def solicitud_eliminar(solicitud_id):
    sol.eliminar_borrador(_ctx()["bd"], g.usuario, solicitud_id)
    flash("Borrador eliminado.", "aviso")
    return redirect(url_for("web.documentos"))


def _solicitud_consultable(solicitud_id):
    bd = _ctx()["bd"]
    s = sol.obtener(bd, solicitud_id)
    if s is None:
        abort(404)
    # Un validador puede ver la solicitud que acaba de cargar, aunque aún no la haya validado.
    en_revision = session.get("validando", {}).get("solicitud_id") == solicitud_id
    if not (en_revision or sol.puede_consultar(bd, s, g.usuario)):
        abort(404)
    return s


@bp.route("/solicitudes/<solicitud_id>")
@requiere_sesion
def solicitud_detalle(solicitud_id):
    s = _solicitud_consultable(solicitud_id)
    if s["estado"] == sol.BORRADOR:
        return redirect(url_for("web.solicitud_editar", solicitud_id=solicitud_id))
    bd = _ctx()["bd"]
    defn = mf.cargar(s["formato_codigo"])
    hechas = sol.validaciones_de(bd, solicitud_id)
    requeridas = mf.validaciones_requeridas(defn, s["datos"])
    hechas_por_rol = {v["rol"]: v for v in hechas}
    ruta = [{"v": v, "hecha": hechas_por_rol.get(v["rol"]), "quien": mf.quien_valida(v, s["datos"]),
             "antes": [r["etiqueta"] for r in requeridas
                       if r["rol"] in v.get("despues_de", []) and r["rol"] not in hechas_por_rol]}
            for v in requeridas]
    return render_template("solicitud.html", s=s, defn=defn, hechas=hechas, ruta=ruta,
                           pendientes=sol.pendientes(defn, s, hechas),
                           recien_sellada=session.pop("solicitud_sellada", None))


def _pdf_solicitud(solicitud_id, adjunto):
    s = _solicitud_consultable(solicitud_id)
    v = sol.ultima_version(_ctx()["bd"], solicitud_id)
    if v is None or v["version"] == 0:
        abort(404)
    contenido = _ctx()["almacen"].leer(v["ruta"])
    if datos_hash(contenido) != v["sha256"]:
        current_app.logger.error("Integridad comprometida en la solicitud %s", solicitud_id)
        abort(500)
    respuesta = send_file(io.BytesIO(contenido), mimetype="application/pdf", as_attachment=adjunto,
                          download_name=f"{s['folio']}.pdf")
    if not adjunto:
        respuesta.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
    return respuesta


@bp.route("/solicitudes/<solicitud_id>/ver")
@requiere_sesion
def solicitud_ver(solicitud_id):
    return _pdf_solicitud(solicitud_id, adjunto=False)


@bp.route("/solicitudes/<solicitud_id>/descargar")
@requiere_sesion
def solicitud_descargar(solicitud_id):
    return _pdf_solicitud(solicitud_id, adjunto=True)


@bp.route("/validar", methods=["GET", "POST"])
@requiere_sesion
def validar():
    c = _ctx()
    if request.method == "GET":
        session.pop("validando", None)
        return render_template("validar.html")
    archivo = request.files.get("documento")
    if archivo is None or not archivo.filename:
        flash("Seleccione el PDF que recibió.", "error")
        return redirect(url_for("web.validar"))
    try:
        s, version, rol = sol.identificar(c["bd"], g.usuario, archivo.read())
    except sol.SolicitudRechazada as e:
        flash(str(e), "error")
        return redirect(url_for("web.validar"))
    session["validando"] = {"solicitud_id": s["id"], "version": version["version"]}
    defn = mf.cargar(s["formato_codigo"])
    return render_template("validar_confirmar.html", s=s, defn=defn, rol=rol,
                           hechas=sol.validaciones_de(c["bd"], s["id"]))


@bp.route("/validar/confirmar", methods=["POST"])
@requiere_sesion
def validar_confirmar():
    c = _ctx()
    pendiente = session.pop("validando", None)
    if not pendiente:
        flash("Cargue de nuevo el PDF a validar.", "error")
        return redirect(url_for("web.validar"))
    try:
        folio_sol, rol = sol.validar(c["bd"], c["almacen"], c["cfg"], c["llave"], g.usuario,
                                     pendiente["solicitud_id"], pendiente["version"], _ip())
    except sol.SolicitudRechazada as e:
        flash(str(e), "error")
        return redirect(url_for("web.validar"))
    flash(f"Validación registrada en la solicitud {folio_sol} como {rol['etiqueta']}. "
          "Descargue el PDF actualizado y envíelo a quien corresponda.", "exito")
    return redirect(url_for("web.solicitud_detalle", solicitud_id=pendiente["solicitud_id"]))


@bp.route("/ayuda")
@requiere_sesion
def ayuda():
    return render_template("ayuda.html")


def _cargar_formatos():
    import json
    from importlib import resources
    texto = resources.files("pfpa_firma").joinpath("contenido/formatos.json").read_text(encoding="utf-8")
    return json.loads(texto).get("formatos", [])


def _numeros_pagina(actual, total):
    """Números a mostrar en el paginador; None representa un salto (…)."""
    visibles = sorted({1, total, actual - 1, actual, actual + 1} & set(range(1, total + 1)))
    salida, anterior = [], 0
    for n in visibles:
        if n - anterior > 1:
            salida.append(None)
        salida.append(n)
        anterior = n
    return salida


@bp.route("/sellar", methods=["POST"])
@requiere_grupo("DDT")
def sellar():
    archivo = request.files.get("documento")
    if archivo is None or not archivo.filename:
        flash("Seleccione un archivo PDF.", "error")
        return redirect(url_for("web.inicio"))
    c = _ctx()
    resultado = servicio.procesar(c["bd"], c["almacen"], c["cfg"], c["llave"], g.usuario,
                                  archivo.filename, archivo.read(), _ip(),
                                  nota=request.form.get("nota", ""))
    if resultado.exitoso:
        session["ultima_operacion"] = {"id": resultado.operacion_id, "folio": resultado.folio}
    else:
        flash(resultado.motivo, "error")
    return redirect(url_for("web.inicio"))


def _procesado_propio(operacion_id):
    """PDF sellado de una operación del usuario en sesión, con su integridad comprobada."""
    c = _ctx()
    op = datos.operacion_con_procesado(c["bd"], operacion_id)
    # Solo el titular de la operación puede verla. Un 404 evita revelar si existe.
    if op is None or op["usuario_id"] != g.usuario["id"]:
        abort(404)
    contenido = c["almacen"].leer(op["ruta_procesado"])
    if datos_hash(contenido) != op["hash_procesado"]:
        current_app.logger.error("Integridad comprometida en la operación %s", operacion_id)
        abort(500)
    return op, contenido


@bp.route("/descargar/<operacion_id>")
@requiere_sesion
def descargar(operacion_id):
    op, contenido = _procesado_propio(operacion_id)
    servicio.marcar_entregada(_ctx()["bd"], operacion_id, g.usuario["id"], _ip())
    return send_file(io.BytesIO(contenido), mimetype="application/pdf", as_attachment=True,
                     download_name=f"{op['folio']}.pdf")


@bp.route("/ver/<operacion_id>")
@requiere_sesion
def ver(operacion_id):
    """Muestra el PDF sellado en el navegador. No cambia el estado de la operación."""
    op, contenido = _procesado_propio(operacion_id)
    respuesta = send_file(io.BytesIO(contenido), mimetype="application/pdf", as_attachment=False,
                          download_name=f"{op['folio']}.pdf")
    # El visor de PDF del navegador no debe quedar limitado por la política de la página.
    respuesta.headers["Content-Security-Policy"] = "frame-ancestors 'self'"
    return respuesta


@bp.app_errorhandler(413)
def _demasiado_grande(_e):
    flash(f"El archivo excede el tamaño máximo permitido ({_ctx()['cfg'].TAMANO_MAXIMO_MB} MB).", "error")
    return redirect(url_for("web.inicio"))


def datos_hash(contenido):
    from .documento import sha256
    return sha256(contenido)


def _evento(tipo, usuario_id=None, detalle=None):
    with _ctx()["bd"].transaccion() as c:
        registrar_evento(c, tipo, None, usuario_id, detalle, _ip())
