"""Prueba de autenticación contra el Directorio Activo por LDAPS.

Usa la misma configuración (.env) y el mismo código que la aplicación.
Ejecutar en el servidor donde vivirá PFPA-FIRMA:

    python -m scripts.probar_ldap

Pide un usuario y su contraseña (no se muestran ni se guardan) e imprime los
atributos que se usarían en la hoja de SELLOS DIGITALES.
"""

import getpass
import sys

from dotenv import load_dotenv

load_dotenv()

from pfpa_firma.config import Configuracion  # noqa: E402
from pfpa_firma.identidad import CredencialesInvalidas, ProveedorLDAP, ProveedorNoDisponible  # noqa: E402


def main():
    cfg = Configuracion()
    print(f"Servidor: {cfg.LDAP_URL}")
    print(f"Base DN:  {cfg.LDAP_BASE_DN}")
    print(f"Grupo requerido: {cfg.LDAP_GRUPO_REQUERIDO or '(ninguno)'}\n")
    try:
        proveedor = ProveedorLDAP(cfg)
    except ValueError as e:
        print(f"Configuración incompleta: {e}")
        return 2

    usuario = input("Usuario: ")
    contrasena = getpass.getpass("Contraseña: ")
    try:
        identidad = proveedor.autenticar(usuario, contrasena)
    except CredencialesInvalidas:
        print("\nRESULTADO: credenciales inválidas, cuenta deshabilitada o usuario fuera del grupo requerido.")
        return 1
    except ProveedorNoDisponible as e:
        print(f"\nRESULTADO: no fue posible conectar o consultar el DA ({e}).")
        print("Revise: LDAPS habilitado en el DC, puerto 636 abierto, certificado de la CA (PFPA_LDAP_CA_CERT)"
              " y datos de la cuenta de servicio.")
        return 1

    print("\nRESULTADO: autenticación correcta")
    print(f"  objectGUID: {identidad.id_externo}")
    print(f"  Usuario:    {identidad.usuario}")
    print(f"  Firmante:   {identidad.nombre}")
    print(f"  Cargo:      {identidad.cargo or '(vacío: llenar atributo title)'}")
    print(f"  Área:       {identidad.area or '(vacío: llenar atributo department)'}")
    print(f"  Correo:     {identidad.correo or '(vacío)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
