"""Configuración de PFPA-FIRMA.

Toda la configuración se toma de variables de entorno. Ningún secreto debe
quedar en el código ni en archivos versionados (ver docs/07_SEGURIDAD.md §18).
"""

import os
from datetime import timedelta


def _bool(nombre, defecto=False):
    valor = os.environ.get(nombre)
    if valor is None:
        return defecto
    return valor.strip().lower() in ("1", "true", "si", "sí", "yes")


def _int(nombre, defecto):
    valor = os.environ.get(nombre)
    return int(valor) if valor else defecto


class Configuracion:
    """Valores leídos del entorno al crear la aplicación."""

    def __init__(self, **sobrescribir):
        self.ENTORNO = os.environ.get("PFPA_ENTORNO", "desarrollo")

        # Secretos
        self.SECRET_KEY = os.environ.get("PFPA_SECRET_KEY", "")
        # Llave privada RSA (PEM) con la que el servidor firma la cadena digital.
        self.FIRMA_LLAVE_PRIVADA = os.environ.get("PFPA_FIRMA_LLAVE_PRIVADA", "instance/llave_firma_desarrollo.pem")
        self.FIRMA_LLAVE_CONTRASENA = os.environ.get("PFPA_FIRMA_LLAVE_CONTRASENA", "")
        # Identificador de la llave vigente; se registra con cada firma para permitir rotación.
        self.FIRMA_LLAVE_ID = os.environ.get("PFPA_FIRMA_LLAVE_ID", "K1")

        # Persistencia
        self.BASE_DATOS_URL = os.environ.get("PFPA_BASE_DATOS_URL", "sqlite:///instance/pfpa_firma.db")
        self.DIRECTORIO_DOCUMENTOS = os.environ.get("PFPA_DIRECTORIO_DOCUMENTOS", "instance/documentos")

        # Foliado
        self.FOLIO_NAMESPACE = os.environ.get("PFPA_FOLIO_NAMESPACE", "DDT")

        # Documento admitido
        self.TAMANO_MAXIMO_MB = _int("PFPA_TAMANO_MAXIMO_MB", 10)
        # Hojas máximas de un PDF para constancia de la DDT (sin contar hojas de sellos)
        self.PAGINAS_MAXIMAS = _int("PFPA_PAGINAS_MAXIMAS", 30)
        # Sellos que puede acumular un mismo documento (solicitante, jefe, autorizaciones...)
        self.SELLOS_MAXIMOS = _int("PFPA_SELLOS_MAXIMOS", 5)
        # Correo de la mesa de servicio, mostrado en las instrucciones
        self.CORREO_MESA = os.environ.get("PFPA_CORREO_MESA", "soporte.ti@profepa.gob.mx")
        # Texto que debe aparecer en la primera página (código del formato).
        # Vacío = no se verifica (solo para desarrollo).
        self.FORMATO_CODIGO = os.environ.get("PFPA_FORMATO_CODIGO", "")
        self.FORMATO_NOMBRE = os.environ.get("PFPA_FORMATO_NOMBRE", "Solicitud de Servicios Tecnológicos")

        # Antimalware (clamd por TCP)
        self.CLAMD_HOST = os.environ.get("PFPA_CLAMD_HOST", "")
        self.CLAMD_PUERTO = _int("PFPA_CLAMD_PUERTO", 3310)
        self.ANTIMALWARE_OBLIGATORIO = _bool("PFPA_ANTIMALWARE_OBLIGATORIO", self.ENTORNO == "produccion")

        # Identidad
        self.IDENTIDAD_PROVEEDOR = os.environ.get("PFPA_IDENTIDAD_PROVEEDOR", "simulado")
        self.LDAP_URL = os.environ.get("PFPA_LDAP_URL", "")            # ldaps://dc01.dominio.local:636
        self.LDAP_BASE_DN = os.environ.get("PFPA_LDAP_BASE_DN", "")    # DC=dominio,DC=local
        self.LDAP_CUENTA_SERVICIO = os.environ.get("PFPA_LDAP_CUENTA_SERVICIO", "")
        self.LDAP_CONTRASENA_SERVICIO = os.environ.get("PFPA_LDAP_CONTRASENA_SERVICIO", "")
        self.LDAP_CA_CERT = os.environ.get("PFPA_LDAP_CA_CERT", "")     # CA interna que firma el certificado del DC
        self.LDAP_GRUPO_REQUERIDO = os.environ.get("PFPA_LDAP_GRUPO_REQUERIDO", "")  # DN de grupo, opcional
        # Grupos funcionales del DA (DN del grupo). Son la única fuente de autorización por área:
        #   DDT    titular y jefes de departamento de la DDT (enterados, constancias, carga de PDF)
        #   MESA   personal de la mesa de servicio de la DDT (recepción y validación, acuses)
        #   DRMSG  Dirección de Recursos Materiales y Servicios Generales (enterados)
        self.LDAP_GRUPO_DDT = os.environ.get("PFPA_LDAP_GRUPO_DDT", "")
        self.LDAP_GRUPO_MESA = os.environ.get("PFPA_LDAP_GRUPO_MESA", "")
        self.LDAP_GRUPO_DRMSG = os.environ.get("PFPA_LDAP_GRUPO_DRMSG", "")
        self.LDAP_GRUPOS_FUNCIONALES = {"DDT": self.LDAP_GRUPO_DDT, "MESA": self.LDAP_GRUPO_MESA,
                                        "DRMSG": self.LDAP_GRUPO_DRMSG}
        self.LDAP_DOMINIO_NETBIOS = os.environ.get("PFPA_LDAP_DOMINIO_NETBIOS", "")

        # Despliegue detrás de Nginx (toma IP y esquema reales de X-Forwarded-*)
        self.DETRAS_DE_PROXY = _bool("PFPA_DETRAS_DE_PROXY", False)

        # Sesión
        self.SESION_MINUTOS_INACTIVIDAD = _int("PFPA_SESION_MINUTOS", 30)
        self.SESSION_COOKIE_SECURE = _bool("PFPA_COOKIE_SEGURA", self.ENTORNO == "produccion")

        for clave, valor in sobrescribir.items():
            setattr(self, clave, valor)

        self._validar()

    def _validar(self):
        if self.ENTORNO == "produccion":
            if len(self.SECRET_KEY) < 32:
                raise RuntimeError("En producción PFPA_SECRET_KEY debe tener al menos 32 caracteres.")
            if self.IDENTIDAD_PROVEEDOR != "ldap":
                raise RuntimeError("En producción la identidad debe ser 'ldap' (Directorio Activo).")
        else:
            # Valores de desarrollo explícitamente inseguros.
            self.SECRET_KEY = self.SECRET_KEY or "desarrollo-no-usar-en-produccion-0000000000"

    def como_flask(self):
        return {
            "SECRET_KEY": self.SECRET_KEY,
            "MAX_CONTENT_LENGTH": (self.TAMANO_MAXIMO_MB + 1) * 1024 * 1024,
            "SESSION_COOKIE_HTTPONLY": True,
            "SESSION_COOKIE_SAMESITE": "Lax",
            "SESSION_COOKIE_SECURE": self.SESSION_COOKIE_SECURE,
            "SESSION_COOKIE_NAME": "pfpa_sesion",
            "PERMANENT_SESSION_LIFETIME": timedelta(minutes=self.SESION_MINUTOS_INACTIVIDAD),
        }
