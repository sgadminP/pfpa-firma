"""Abstracción de identidad (ADR-004, docs/08).

La lógica documental solo conoce `IdentidadInstitucional`. El proveedor concreto
(Directorio Activo por LDAPS, o un simulador para desarrollo) se elige por
configuración y puede sustituirse sin tocar el resto del sistema.

PFPA-FIRMA nunca guarda contraseñas: se usan solo para el bind contra el DA.
"""

import uuid
from dataclasses import dataclass


@dataclass(frozen=True)
class IdentidadInstitucional:
    id_externo: str          # identificador estable (objectGUID)
    usuario: str             # sAMAccountName
    nombre: str
    correo: str = ""
    area: str = ""
    cargo: str = ""
    grupos: tuple = ()        # grupos funcionales del DA: ("DDT", "MESA", "DRMSG")

    @property
    def es_ddt(self):
        return "DDT" in self.grupos


class CredencialesInvalidas(Exception):
    """Usuario o contraseña incorrectos, cuenta deshabilitada o sin permiso. Mensaje genérico al usuario."""


class ProveedorNoDisponible(Exception):
    """No fue posible contactar al proveedor de identidad."""


class ProveedorIdentidad:
    def autenticar(self, usuario, contrasena):
        raise NotImplementedError


def normalizar_usuario(usuario):
    """Acepta 'usuario', 'DOMINIO\\usuario' o 'usuario@dominio'; devuelve 'usuario'."""
    usuario = (usuario or "").strip()
    if "\\" in usuario:
        usuario = usuario.split("\\", 1)[1]
    if "@" in usuario:
        usuario = usuario.split("@", 1)[0]
    return usuario


# ------------------------------------------------------------------ simulado

class ProveedorSimulado(ProveedorIdentidad):
    """Solo para desarrollo y pruebas. Se niega a operar en producción (ver config)."""

    GRUPOS = {"soporte": ("MESA",), "aruiz": ("DDT",), "dmorales": ("DRMSG",)}
    USUARIOS = {
        "jperez": ("prueba", "Juan Pérez López", "Dirección de Desarrollo Tecnológico",
                   "Jefe de Departamento de Infraestructura"),
        "mgarcia": ("prueba", "María García Ruiz", "Subprocuraduría Jurídica", "Directora de Área"),
        "soporte": ("prueba", "Mesa de Servicio DDT", "Dirección de Desarrollo Tecnológico", ""),
        "lsoto": ("prueba", "Luis Soto Ramírez", "Subprocuraduría de Inspección Industrial", ""),
        "aruiz": ("prueba", "Ana Ruiz Hernández", "Dirección de Desarrollo Tecnológico", "Jefa de Departamento"),
        "dmorales": ("prueba", "Diana Morales Vega", "Dirección de Recursos Materiales y Servicios Generales", ""),
        "rcastro": ("prueba", "Raúl Castro Núñez", "Oficina de Representación en Veracruz", ""),
    }

    def autenticar(self, usuario, contrasena):
        usuario = normalizar_usuario(usuario).lower()
        registro = self.USUARIOS.get(usuario)
        if not registro or registro[0] != contrasena:
            raise CredencialesInvalidas()
        _, nombre, area, cargo = registro
        guid = str(uuid.uuid5(uuid.NAMESPACE_DNS, f"{usuario}.simulado.pfpa"))
        return IdentidadInstitucional(guid, usuario, nombre, f"{usuario}@simulado.local", area, cargo,
                                      grupos=self.GRUPOS.get(usuario, ()))


# --------------------------------------------------------------------- LDAPS

class ProveedorLDAP(ProveedorIdentidad):
    """Directorio Activo por LDAPS.

    1. Bind con la cuenta de servicio (solo lectura) y búsqueda del usuario.
    2. Bind con el DN del usuario y su contraseña (comprueba la credencial).
    3. Lectura de atributos con la cuenta de servicio.

    Requiere el paquete `ldap3`. Solo acepta ldaps:// (la contraseña nunca viaja en claro).
    """

    ATRIBUTOS = ["objectGUID", "sAMAccountName", "displayName", "mail", "department", "title", "userAccountControl"]
    CUENTA_DESHABILITADA = 0x2

    def __init__(self, cfg):
        if not cfg.LDAP_URL.lower().startswith("ldaps://"):
            raise ValueError("PFPA_LDAP_URL debe usar ldaps:// (puerto 636).")
        if not (cfg.LDAP_BASE_DN and cfg.LDAP_CUENTA_SERVICIO and cfg.LDAP_CONTRASENA_SERVICIO):
            raise ValueError("Faltan PFPA_LDAP_BASE_DN, PFPA_LDAP_CUENTA_SERVICIO o PFPA_LDAP_CONTRASENA_SERVICIO.")
        self.cfg = cfg

    def _servidor(self):
        import ssl
        from ldap3 import Server, Tls

        tls = Tls(validate=ssl.CERT_REQUIRED, ca_certs_file=self.cfg.LDAP_CA_CERT or None,
                  version=ssl.PROTOCOL_TLS_CLIENT)
        return Server(self.cfg.LDAP_URL, use_ssl=True, tls=tls, connect_timeout=5)

    def autenticar(self, usuario, contrasena):
        from ldap3 import Connection
        from ldap3.core.exceptions import LDAPBindError, LDAPException, LDAPSocketOpenError
        from ldap3.utils.conv import escape_filter_chars

        usuario = normalizar_usuario(usuario)
        if not usuario or not contrasena:
            raise CredencialesInvalidas()

        servidor = self._servidor()
        try:
            servicio = Connection(servidor, self.cfg.LDAP_CUENTA_SERVICIO, self.cfg.LDAP_CONTRASENA_SERVICIO,
                                  auto_bind=True, receive_timeout=10)
        except (LDAPSocketOpenError, LDAPBindError, LDAPException) as e:
            raise ProveedorNoDisponible(e.__class__.__name__) from e

        try:
            filtro = f"(&(objectCategory=person)(objectClass=user)(sAMAccountName={escape_filter_chars(usuario)}))"
            if self.cfg.LDAP_GRUPO_REQUERIDO:
                # 1.2.840.113556.1.4.1941 = pertenencia transitiva (grupos anidados)
                filtro = filtro[:-1] + f"(memberOf:1.2.840.113556.1.4.1941:={escape_filter_chars(self.cfg.LDAP_GRUPO_REQUERIDO)}))"
            servicio.search(self.cfg.LDAP_BASE_DN, filtro, attributes=self.ATRIBUTOS, size_limit=2)
            if len(servicio.entries) != 1:
                raise CredencialesInvalidas()
            entrada = servicio.entries[0]
            if int(entrada.userAccountControl.value or 0) & self.CUENTA_DESHABILITADA:
                raise CredencialesInvalidas()
            dn = entrada.entry_dn

            try:
                Connection(servidor, dn, contrasena, auto_bind=True, receive_timeout=10).unbind()
            except LDAPBindError as e:
                raise CredencialesInvalidas() from e

            grupos = []
            for nombre, dn_grupo in self.cfg.LDAP_GRUPOS_FUNCIONALES.items():
                if not dn_grupo:
                    continue
                filtro_g = (f"(&(objectClass=user)(sAMAccountName={escape_filter_chars(usuario)})"
                            f"(memberOf:1.2.840.113556.1.4.1941:={escape_filter_chars(dn_grupo)}))")
                servicio.search(self.cfg.LDAP_BASE_DN, filtro_g, attributes=["sAMAccountName"], size_limit=1)
                if len(servicio.entries) == 1:
                    grupos.append(nombre)

            guid = entrada.objectGUID.value
            guid = str(uuid.UUID(bytes_le=guid)) if isinstance(guid, (bytes, bytearray)) else str(guid).strip("{}")
            return IdentidadInstitucional(
                id_externo=guid.lower(),
                usuario=str(entrada.sAMAccountName.value),
                nombre=str(entrada.displayName.value or entrada.sAMAccountName.value),
                correo=str(entrada.mail.value or ""),
                area=str(entrada.department.value or ""),
                cargo=str(entrada.title.value or ""),
                grupos=tuple(grupos),
            )
        except LDAPException as e:
            raise ProveedorNoDisponible(e.__class__.__name__) from e
        finally:
            servicio.unbind()


def crear_proveedor(cfg):
    if cfg.IDENTIDAD_PROVEEDOR == "ldap":
        return ProveedorLDAP(cfg)
    if cfg.IDENTIDAD_PROVEEDOR == "simulado":
        if cfg.ENTORNO == "produccion":
            raise RuntimeError("El proveedor simulado no puede usarse en producción.")
        return ProveedorSimulado()
    raise ValueError(f"Proveedor de identidad desconocido: {cfg.IDENTIDAD_PROVEEDOR}")
