# PFPA-FIRMA

Versión: 0.2.0

## Propósito

PFPA-FIRMA es una aplicación web interna para proporcionar evidencia básica de validación de documentos institucionales.

Su objetivo inicial es sustituir procesos internos que actualmente requieren imprimir un documento, firmarlo manualmente, escanearlo y enviarlo por correo.

La aplicación no pretende constituir inicialmente una plataforma de firma electrónica avanzada.

## Flujo inicial

1. El usuario prepara el documento en Microsoft Word.
2. El usuario convierte el documento a PDF utilizando Microsoft 365.
3. El usuario accede a PFPA-FIRMA.
4. El usuario se autentica.
5. El usuario carga el PDF.
6. El sistema calcula el hash SHA-256 del documento recibido.
7. El sistema vincula el documento con la identidad autenticada, fecha, hora y folio.
8. El sistema genera un PDF validado con la información correspondiente.
9. El sistema conserva una copia del documento validado asociada al usuario.
10. El usuario descarga el PDF y lo envía al proceso institucional correspondiente.

## Alcance inicial

La primera versión estará orientada a documentos y solicitudes internas de bajo riesgo, por ejemplo solicitudes de acceso VPN y otros formatos administrativos de la DDT.

## Identidad

La solución deberá contemplar autenticación mediante la identidad institucional.

La opción objetivo será Microsoft Entra ID, considerando la infraestructura institucional existente.

## Integridad documental

El sistema utilizará SHA-256 como mecanismo de generación de una huella digital del documento.

El hash permitirá detectar modificaciones posteriores al documento original validado.

## Repositorio

El sistema deberá conservar una copia del documento validado.

Los documentos estarán asociados a la identidad del usuario que realizó la validación.

La identificación interna del usuario deberá evitar depender exclusivamente de su nombre o correo electrónico.

## Alcance excluido inicialmente

La versión inicial no contempla:

- Firma electrónica avanzada.
- Certificados digitales personales.
- Firma autógrafa digitalizada.
- Conversión automática de DOCX a PDF.
- Integración con GLPI.
- Flujos de aprobación complejos.
- Firma de múltiples participantes.
- Integración con proveedores externos de firma.
- Auditoría institucional avanzada.

## Principios de diseño

La aplicación deberá ser:

- Simple.
- Segura.
- Trazable.
- Modular.
- Versionable.
- Ampliable.

No se incorporarán funcionalidades que no sean necesarias para el objetivo del proyecto.

## Versionamiento

El proyecto utilizará versionamiento semántico.

Formato:

MAJOR.MINOR.PATCH

La versión se incrementará cuando exista un cambio que justifique un nuevo estado funcional o técnico del sistema.

## Desarrollo local

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env          # en desarrollo puede dejarse casi vacío
python app.py                 # http://127.0.0.1:5000
```

En desarrollo la identidad es simulada (`jperez` / `prueba`, `mgarcia` / `prueba`), la base es SQLite
y la llave de firma se genera sola en `instance/`. Nada de eso se permite con `PFPA_ENTORNO=produccion`.

Pruebas:

```bash
python -m unittest discover -s tests -t .
```

Verificar un PDF recibido (en el servidor):

```bash
python -m scripts.verificar documento.pdf
```

## Estructura del código

| Módulo | Responsabilidad |
|---|---|
| `pfpa_firma/identidad.py` | Abstracción de identidad; proveedores LDAPS (DA) y simulado |
| `pfpa_firma/documento.py` | Validación del PDF, cadena digital, hoja de SELLOS DIGITALES |
| `pfpa_firma/firma.py` | Firma Digital del servidor (RSA, SHA-256) |
| `pfpa_firma/folio.py` | Foliado transaccional `DDT-AAAA-NNNNNN` |
| `pfpa_firma/antimalware.py` | Análisis con clamd |
| `pfpa_firma/servicio.py` | Orquestación de la operación |
| `pfpa_firma/datos.py`, `esquema.sql` | Persistencia (SQLite o PostgreSQL) |
| `pfpa_firma/almacenamiento.py` | Documentos en disco, originales en solo lectura |
| `pfpa_firma/web.py` | Inicio de sesión, carga, descarga |

## Estado

Versión: 0.2.0

Estado: esqueleto funcional del MVP. Pendiente probar contra el Directorio Activo real, clamd y PostgreSQL.
