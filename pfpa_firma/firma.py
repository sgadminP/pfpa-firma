"""Firma digital del servidor (RSA 2048, PKCS#1 v1.5, SHA-256).

PFPA-FIRMA firma la cadena digital de cada operación con una llave privada que
solo existe en el servidor. El resultado, en Base64, es la "Firma Digital" que se
imprime en la hoja de SELLOS DIGITALES.

Es una firma del sistema que atestigua la autenticación del usuario; no es la
e.firma del usuario ni una firma electrónica avanzada. Cualquiera con la llave
pública puede verificarla sin acceder a la llave privada.
"""

import base64
import os
import stat

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import padding, rsa


class LlaveFirma:
    def __init__(self, privada, llave_id):
        self.privada = privada
        self.publica = privada.public_key()
        self.llave_id = llave_id

    def firmar(self, cadena):
        firma = self.privada.sign(cadena.encode("utf-8"), padding.PKCS1v15(), hashes.SHA256())
        return base64.b64encode(firma).decode("ascii")

    def verificar(self, cadena, firma_b64):
        return verificar(self.publica, cadena, firma_b64)

    @property
    def largo_firma(self):
        """Caracteres Base64 de una firma con esta llave."""
        n = (self.publica.key_size + 7) // 8
        return 4 * ((n + 2) // 3)

    def publica_pem(self):
        return self.publica.public_bytes(serialization.Encoding.PEM,
                                         serialization.PublicFormat.SubjectPublicKeyInfo).decode("ascii")


def verificar(publica, cadena, firma_b64):
    try:
        publica.verify(base64.b64decode(firma_b64, validate=True), cadena.encode("utf-8"),
                       padding.PKCS1v15(), hashes.SHA256())
        return True
    except (InvalidSignature, ValueError):
        return False


def cargar(cfg):
    """Carga la llave privada configurada. En desarrollo genera una si no existe."""
    ruta = cfg.FIRMA_LLAVE_PRIVADA
    contrasena = cfg.FIRMA_LLAVE_CONTRASENA.encode("utf-8") if cfg.FIRMA_LLAVE_CONTRASENA else None
    if not os.path.exists(ruta):
        if cfg.ENTORNO == "produccion":
            raise RuntimeError(f"No existe la llave de firma: {ruta}")
        _generar(ruta)
    with open(ruta, "rb") as f:
        privada = serialization.load_pem_private_key(f.read(), password=contrasena)
    if not isinstance(privada, rsa.RSAPrivateKey) or privada.key_size < 2048:
        raise RuntimeError("La llave de firma debe ser RSA de al menos 2048 bits.")
    return LlaveFirma(privada, cfg.FIRMA_LLAVE_ID)


def _generar(ruta):
    os.makedirs(os.path.dirname(os.path.abspath(ruta)), exist_ok=True)
    privada = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = privada.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8,
                                serialization.NoEncryption())
    with open(ruta, "wb") as f:
        f.write(pem)
    os.chmod(ruta, stat.S_IRUSR | stat.S_IWUSR)  # 0600
