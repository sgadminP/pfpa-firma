"""Verificación manual de un PDF sellado por PFPA-FIRMA.

Uso (en el servidor, con las mismas variables de entorno de la aplicación):

    python -m scripts.verificar ruta/al/documento.pdf

Comprueba:
1. Registro: la huella SHA-256 del archivo coincide con un documento conservado.
   Falla si el PDF se modificó o se volvió a guardar después de descargarlo.
2. Cada Sello Digital impreso: corresponde, con la llave del servidor, a la
   cadena registrada para su folio. Detecta hojas copiadas o editadas aunque el
   archivo se haya vuelto a guardar.
"""

import sys

from dotenv import load_dotenv

load_dotenv()

from pfpa_firma import datos, documento, firma  # noqa: E402
from pfpa_firma.config import Configuracion  # noqa: E402


def verificar(ruta, cfg=None, llave=None):
    cfg = cfg or Configuracion()
    llave = llave or firma.cargar(cfg)
    with open(ruta, "rb") as f:
        contenido = f.read()
    bd = datos.BaseDatos(cfg.BASE_DATOS_URL)
    huella = documento.sha256(contenido)
    registros = datos.buscar_por_hash(bd, huella)

    lineas = [f"Archivo: {ruta}", f"SHA-256: {huella}"]
    version = datos.buscar_version_solicitud(bd, huella)
    if registros:
        r = registros[0]
        lineas.append(f"REGISTRO: COINCIDE ({r['tipo']}) folio {r['folio']}, {r['evidencia_nombre']} "
                      f"({r['evidencia_usuario']}), {r['fecha_sello']}, estado {r['estado']}")
    elif version:
        registros = [version]
        lineas.append(f"REGISTRO: COINCIDE (solicitud {version['formato_codigo']}) folio {version['folio']}, "
                      f"versión con {version['version']} sello(s), estado {version['estado']}")
    else:
        lineas.append("REGISTRO: NO COINCIDE. El archivo no es idéntico a ningún documento conservado.")

    try:
        sellos = documento.leer_sellos(contenido, llave.largo_firma)
    except Exception:
        sellos = []
    if not sellos:
        lineas.append("SELLO: no se encontraron sellos digitales en el documento.")
        return bool(registros), False, "\n".join(lineas)

    todas_validas = True
    for i, (numero, firma_impresa) in enumerate(sellos, start=1):
        op = datos.buscar_por_folio(bd, numero)
        if not (op and op.get("firma_digital") == firma_impresa):
            op = datos.buscar_validacion_por_firma(bd, firma_impresa)  # solicitudes en línea
            if op and op["folio"] != numero:
                op = None
        valida = bool(op and op.get("cadena_digital") and firma_impresa == op["firma_digital"]
                      and llave.verificar(op["cadena_digital"], firma_impresa))
        todas_validas &= valida
        if valida:
            lineas.append(f"SELLO {i}: VÁLIDO · folio {numero}, firmante {op['evidencia_nombre']} "
                          f"({op['evidencia_usuario']}), {op['fecha_sello']}")
            if op.get("nota"):
                lineas.append(f"         Nota registrada (compárela con la impresa): {op['nota']}")
        else:
            lineas.append(f"SELLO {i}: INVÁLIDO. El Sello Digital impreso no corresponde al folio {numero}.")
    return bool(registros), todas_validas, "\n".join(lineas)


def main(argv):
    if len(argv) != 2:
        print(__doc__)
        return 2
    registro, firmas_ok, informe = verificar(argv[1])
    print(informe)
    return 0 if (registro and firmas_ok) else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
