# PFPA-FIRMA — Decisiones Arquitectónicas

**Estado:** En revisión  
**Versión:** 0.1  
**Proyecto:** PFPA-FIRMA

---

# 1. Propósito

Este documento registra las decisiones arquitectónicas relevantes de PFPA-FIRMA que afectan la estructura, seguridad, operación, evolución o complejidad de la solución.

Las decisiones aquí registradas deberán permitir conocer no solamente qué decisión fue adoptada, sino también el problema que motivó dicha decisión y las alternativas consideradas.

---

# 2. Criterios de decisión

Las decisiones arquitectónicas deberán considerar, como mínimo:

- alcance de la fase correspondiente;
- seguridad;
- integridad documental;
- trazabilidad;
- simplicidad operativa;
- mantenibilidad;
- capacidad de evolución;
- costo y complejidad;
- dependencia tecnológica;
- impacto sobre fases posteriores.

---

# 3. Registro de decisiones

Las decisiones arquitectónicas se identificarán mediante la nomenclatura:

`ADR-NNN`

Cada decisión deberá contener como mínimo:

- identificador;
- título;
- estado;
- contexto;
- decisión;
- justificación;
- consecuencias.

---

# 4. Estado de las decisiones

Las decisiones podrán encontrarse en los siguientes estados:

- Propuesta.
- Aprobada.
- Rechazada.
- Sustituida.
- Obsoleta.

Una decisión sustituida deberá conservarse para mantener la trazabilidad histórica del proyecto.

---

# 5. ADR-001 — Arquitectura incremental del proyecto

**Estado:** Aprobada

## Contexto

PFPA-FIRMA se desarrollará mediante tres fases:

1. Fase 1 — MVP.
2. Fase 2 — Piloto.
3. Fase 3 — Firma electrónica.

El proyecto requiere evitar que capacidades correspondientes a fases posteriores introduzcan complejidad innecesaria en el MVP.

## Decisión

La arquitectura se desarrollará de manera incremental, incorporando únicamente las capacidades necesarias para la fase correspondiente y conservando puntos de extensión para la evolución posterior.

## Justificación

La separación por fases permite validar primero el modelo documental y de evidencia antes de incorporar mecanismos criptográficos de firma electrónica.

## Consecuencias

El MVP deberá mantenerse deliberadamente limitado.

Las capacidades de firma PAdES, certificados, custodia de claves, sello de tiempo especializado y verificación criptográfica permanecerán fuera del MVP.

---

# 6. ADR-002 — Separación entre metadatos y almacenamiento documental

**Estado:** Aprobada

## Contexto

PFPA-FIRMA deberá conservar documentos originales y procesados, así como información estructurada de las operaciones.

## Decisión

La información estructurada de las operaciones se conservará en la base de datos, mientras que los archivos PDF se conservarán en un almacenamiento documental separado.

La base de datos mantendrá las referencias necesarias para relacionar cada objeto documental con su operación.

## Justificación

La separación evita utilizar la base de datos como repositorio principal de archivos binarios y permite evolucionar independientemente el almacenamiento documental y la información estructurada.

## Consecuencias

Será necesario mantener referencias consistentes entre la base de datos y el almacenamiento documental.

Los mecanismos de respaldo deberán considerar ambos componentes.

---

# 7. ADR-003 — Huella SHA-256 como mecanismo inicial de integridad

**Estado:** Aprobada

## Contexto

El MVP requiere demostrar que el documento recibido y el documento procesado pueden ser identificados mediante una representación criptográfica de su contenido.

## Decisión

El MVP utilizará SHA-256 para calcular y conservar la huella criptográfica del documento original y del documento procesado.

## Justificación

SHA-256 proporciona un mecanismo ampliamente utilizado para detectar modificaciones del contenido y permite establecer una referencia reproducible de integridad.

## Consecuencias

La huella deberá calcularse sobre el objeto documental definido por la arquitectura.

La huella no deberá confundirse con una firma electrónica.

---

# 8. ADR-004 — Directorio Activo como proveedor inicial de identidad

**Estado:** Aprobada

## Contexto

El MVP requiere identificar al usuario institucional que realiza una operación.

## Decisión

El MVP utilizará el Directorio Activo institucional como proveedor de identidad.

PFPA-FIRMA no implementará inicialmente un proveedor de identidad propio.

## Justificación

La reutilización de la identidad institucional evita duplicar cuentas, contraseñas y mecanismos de administración de identidad.

## Consecuencias

La arquitectura deberá mantener desacoplada la lógica de autenticación de la lógica funcional de PFPA-FIRMA.

La posibilidad de sustituir posteriormente el proveedor de identidad deberá conservarse mediante una interfaz o mecanismo equivalente de abstracción.

---

# 9. ADR-005 — Separación de la base de datos respecto de la aplicación

**Estado:** Aprobada

## Contexto

La base de datos contiene información estructurada, referencias documentales, eventos y evidencia de las operaciones.

## Decisión

La base de datos deberá ejecutarse como componente independiente de la aplicación, con separación lógica y controles de acceso propios.

La implementación podrá realizarse inicialmente mediante una máquina virtual y/o contenedores, conforme a las condiciones reales de infraestructura.

## Justificación

La separación facilita el control de acceso, respaldo, mantenimiento, recuperación y evolución de la base de datos.

## Consecuencias

La aplicación no deberá acceder directamente a los archivos internos de la base de datos ni utilizar las credenciales administrativas de la instancia para operaciones funcionales.

---

# 10. ADR-006 — Documentos originales inmutables

**Estado:** Aprobada

## Contexto

La trazabilidad del MVP depende de poder demostrar qué documento fue recibido originalmente.

## Decisión

El documento original recibido deberá conservarse sin modificaciones posteriores.

Cualquier transformación deberá generar un nuevo objeto documental.

## Justificación

Modificar el original destruiría la capacidad de demostrar cuál fue exactamente el objeto recibido por el sistema.

## Consecuencias

El documento procesado deberá conservarse como objeto independiente.

La relación entre original y procesado deberá quedar registrada mediante metadatos y evidencia.

---

# 11. ADR-007 — PAdES fuera del MVP

**Estado:** Aprobada

## Contexto

El proyecto contempla evolucionar hacia firma electrónica sobre PDF.

Sin embargo, el MVP tiene como objetivo validar el procesamiento documental, la evidencia y la trazabilidad.

## Decisión

La firma electrónica PAdES no formará parte del MVP.

La arquitectura deberá conservar puntos de extensión para incorporarla posteriormente.

## Justificación

Implementar firma criptográfica, infraestructura de certificados, custodia de claves y mecanismos de validación desde el MVP introduciría complejidad que no es necesaria para validar el modelo inicial.

## Consecuencias

El MVP podrá generar evidencia digital y documentos procesados, pero no deberá presentarse como una solución de firma electrónica PAdES.

---

# 12. ADR-008 — QR como mecanismo posterior de verificación

**Estado:** Aprobada

## Contexto

El proyecto contempla un mecanismo de verificación documental en la Fase 3.

## Decisión

El QR asociado a la verificación documental permanecerá fuera del MVP.

Su implementación se realizará como parte de la evolución hacia la Fase 3, junto con los mecanismos de verificación correspondientes.

## Justificación

Un QR por sí mismo no proporciona una firma electrónica ni garantiza la integridad del documento.

Su utilidad depende de la existencia de un mecanismo de verificación correctamente diseñado.

## Consecuencias

No se incorporará QR al MVP únicamente como elemento visual.

---

# 13. ADR-009 — Reportería básica en el MVP

**Estado:** Aprobada

## Contexto

El MVP requiere consultar operaciones y evidencia generada.

Una plataforma sin capacidad mínima de consulta obligaría a acceder directamente a la base de datos para conocer el estado de las operaciones.

## Decisión

El MVP incorporará reportería y consultas básicas orientadas a las operaciones documentales y su evidencia.

No se desarrollará inicialmente un motor avanzado de inteligencia de negocio ni un sistema general de analítica institucional.

## Justificación

La consulta básica es necesaria para operar, verificar y auditar el MVP, mientras que la reportería avanzada puede evolucionar posteriormente.

## Consecuencias

La arquitectura deberá permitir ampliar las capacidades de consulta sin modificar el modelo fundamental de evidencia y trazabilidad.

---

# 14. ADR-010 — Procesamiento de documentos grandes

**Estado:** Aprobada

## Contexto

Los documentos PDF pueden presentar tamaños elevados que dificulten su procesamiento o almacenamiento.

## Decisión

El sistema deberá validar el tamaño del documento recibido y aplicar límites operativos definidos para el MVP.

Cuando posteriormente se requiera optimización de documentos grandes, deberá generarse un documento procesado independiente del original.

El original deberá conservarse sin modificación.

## Justificación

La reducción o transformación del documento recibido no debe alterar el objeto documental utilizado como evidencia de recepción.

## Consecuencias

Cualquier optimización deberá ser trazable y deberá permitir identificar la relación entre el documento original y el documento procesado.

---

# 15. ADR-011 — Evolución del almacenamiento histórico

**Estado:** Aprobada

## Contexto

El volumen de documentos puede crecer con el tiempo.

Mantener todos los documentos activos en el mismo nivel de almacenamiento puede incrementar costos y complejidad operativa.

## Decisión

La arquitectura permitirá separar documentos activos de documentos históricos mediante políticas de almacenamiento y conservación.

La transferencia a almacenamiento histórico no deberá eliminar la referencia documental ni la evidencia de la operación.

## Justificación

La separación permite administrar grandes volúmenes documentales sin depender exclusivamente del almacenamiento primario.

## Consecuencias

Las políticas de conservación, respaldo y recuperación deberán considerar los distintos niveles de almacenamiento.

La eliminación definitiva de documentos deberá sujetarse a las políticas institucionales aplicables y no deberá implementarse únicamente como mecanismo de optimización técnica.

---

# 16. Decisiones futuras

Las siguientes materias podrán requerir decisiones arquitectónicas específicas durante la evolución del proyecto:

- mecanismo concreto de despliegue;
- tecnología definitiva de base de datos;
- mecanismo de análisis antivirus;
- procesamiento avanzado de PDF;
- políticas de respaldo;
- alta disponibilidad;
- integración con servicios institucionales;
- proveedor de identidad alternativo;
- firma PAdES;
- certificados;
- custodia de claves;
- sello de tiempo;
- servicio de verificación;
- QR de verificación;
- mecanismos de preservación a largo plazo.

Estas decisiones deberán documentarse mediante nuevos ADR cuando exista información suficiente para tomar una decisión formal.

---

# 17. Estado del documento

Este documento constituye el registro inicial de decisiones arquitectónicas de PFPA-FIRMA.

Las decisiones deberán actualizarse conforme avance el proyecto y deberán conservar su historial mediante Git.

Una decisión no deberá modificarse silenciosamente cuando su modificación tenga impacto sobre la arquitectura o el alcance. En esos casos deberá actualizarse el ADR correspondiente o generarse una nueva decisión que sustituya formalmente a la anterior.

---

# 18. ADR-012 — Validación de seguridad antes del procesamiento

**Estado:** Aprobada

## Contexto

Los documentos PDF recibidos por PFPA-FIRMA deben considerarse contenido no confiable hasta completar las validaciones correspondientes.

El procesamiento documental implica utilizar bibliotecas capaces de interpretar contenido PDF y, por tanto, debe evitarse procesar directamente un archivo que no haya superado los controles de seguridad establecidos.

## Decisión

Todo documento recibido deberá permanecer en una ubicación temporal o de cuarentena y deberá superar las validaciones técnicas y el análisis antimalware aplicables antes de ingresar al procesamiento documental.

Un archivo que no pueda validarse o analizarse de manera confiable no deberá procesarse.

## Justificación

Separar recepción, validación, análisis de seguridad y procesamiento reduce el riesgo de que contenido documental no confiable alcance los componentes encargados de interpretar y transformar los PDF.

## Consecuencias

El flujo del MVP deberá mantener una frontera clara entre recepción y procesamiento.

El resultado del análisis de seguridad deberá quedar registrado como parte de la trazabilidad de la operación.

---

# 19. ADR-013 — Foliado transaccional

**Estado:** Aprobada

## Contexto

PFPA-FIRMA requiere generar folios únicos bajo concurrencia y conservar los folios asignados incluso cuando una operación posteriormente falle.

## Decisión

La asignación de folios deberá realizarse mediante un mecanismo transaccional que garantice la unicidad dentro del namespace y año correspondientes.

Un folio una vez asignado no deberá reutilizarse.

## Justificación

La unicidad del folio constituye una condición fundamental de identificación institucional de la operación.

Un mecanismo no transaccional podría producir duplicidades bajo concurrencia o permitir la reutilización accidental de folios.

## Consecuencias

La implementación deberá definir posteriormente el mecanismo concreto de concurrencia y generación del consecutivo.

Una operación fallida deberá conservar el folio que le fue asignado.

---

# 20. ADR-014 — Idempotencia de operaciones críticas

**Estado:** Aprobada

## Contexto

Una solicitud puede ser repetida debido a errores de comunicación, reintentos del cliente o fallos durante el procesamiento.

La repetición accidental de una operación podría generar documentos, folios o registros duplicados.

## Decisión

Las operaciones críticas del MVP deberán diseñarse para soportar reintentos controlados sin generar duplicaciones accidentales.

La estrategia concreta de idempotencia deberá definirse durante el diseño de implementación.

## Justificación

La idempotencia reduce el riesgo de inconsistencias provocadas por reintentos y fallos parciales.

## Consecuencias

La implementación deberá identificar las operaciones que requieren protección específica contra duplicación.

La estrategia deberá ser consistente con el modelo de datos y con la generación transaccional de folios.

---

# 21. ADR-015 — Respaldo conjunto de información estructurada y documentos

**Estado:** Aprobada

## Contexto

PFPA-FIRMA mantiene la trazabilidad mediante una relación entre base de datos y objetos documentales almacenados fuera de ella.

Respaldar únicamente uno de estos componentes podría producir una recuperación inconsistente.

## Decisión

La estrategia de respaldo deberá considerar conjuntamente:

- base de datos;
- documentos originales;
- documentos procesados;
- configuraciones necesarias;
- referencias requeridas para reconstruir las relaciones documentales.

## Justificación

La recuperación de PFPA-FIRMA debe permitir reconstruir una operación completa y no únicamente recuperar registros aislados.

## Consecuencias

La estrategia concreta de respaldo y recuperación deberá definirse posteriormente considerando RPO, RTO, frecuencia, capacidad y procedimientos de restauración.

Los procedimientos de recuperación deberán someterse a pruebas.

---

# 22. ADR-016 — Firma Digital del sistema sobre la cadena de la operación

**Estado:** Aprobada

## Contexto

La hoja de SELLOS DIGITALES debe mostrar Firmante, Cargo y una Firma Digital, en el estilo de los documentos institucionales. Una hoja que solo contenga texto puede reproducirse en un procesador de textos.

## Decisión

PFPA-FIRMA firma, con una llave privada RSA del servidor (mínimo 2048 bits, PKCS#1 v1.5, SHA-256), la cadena digital de cada operación: versión, folio, objectGUID, usuario institucional, fecha UTC y huella SHA-256 del original. La firma en Base64 es la "Firma Digital" impresa. La cadena y la firma se conservan en la base de datos.

## Justificación

Sin la llave privada no es posible producir una Firma Digital válida para un folio. La verificación se hace con la llave pública y el registro del folio (`scripts/verificar.py`).

## Consecuencias

La llave privada es un activo crítico: debe respaldarse fuera del servidor, con permisos restringidos y fuera del repositorio. Su pérdida impide verificar firmas emitidas; su robo permite falsificarlas.

La Firma Digital es del sistema y atestigua la autenticación del usuario. No es la e.firma del usuario ni sustituye a la firma PAdES prevista para la Fase 3.

---

# 23. ADR-017 — Sellos acumulados (varios firmantes)

**Estado:** Aprobada

## Contexto

Algunos formatos requieren más de una firma (solicitante, jefe inmediato, autorización). Sin soporte explícito, un usuario podía anexar al formato una hoja de sellos hecha a mano y sellarla, de modo que el resultado aparentaba tener varios sellos válidos.

## Decisión

Un PDF ya sellado solo se acepta para un nuevo sello si su huella SHA-256 coincide exactamente con un documento PROCESADO registrado. Se conservan todas sus hojas y se agrega al final una hoja de SELLOS DIGITALES por firmante. La cadena del nuevo sello incluye la huella del PDF recibido, que ya contenía los sellos anteriores, y la operación registra la operación previa (`operacion_previa_id`), las hojas del formato (`paginas_base`) y el número de sello.

Reglas: un usuario no puede sellar dos veces el mismo documento; máximo `PFPA_SELLOS_MAXIMOS` sellos (5 por omisión); un PDF con aspecto de sellado cuya huella no está registrada se rechaza.

## Consecuencias

El firmante siguiente debe cargar el PDF exactamente como se descargó: abrirlo y volverlo a guardar, o imprimirlo a PDF, cambia la huella y provoca el rechazo. Así debe comunicarse a los usuarios.

---

# 24. ADR-018 — Solicitudes en línea con motor de formatos

**Estado:** Aprobada

## Contexto

Al subir PDF hechos en Word no se puede garantizar que el documento sea un formato de la DDT, y la validación por código del formato es frágil. Los formatos de la DDT (DDT-FO-xxx) tienen campos, opciones y secciones condicionales bien definidos.

## Decisión

Cada formato se describe en `pfpa_firma/formatos/<código>.json` (secciones, campos, opciones, condiciones `visible_si`, reglas y validaciones requeridas). De esa definición salen el formulario web, la validación y el PDF (mismo encabezado y estructura del formato oficial, no idéntico al Word). Primer formato: DDT-FO-004.

- El folio pertenece a la solicitud y se asigna al sellar. Todas sus validaciones comparten el folio.
- Validaciones del DDT-FO-004: solicitante (quien captura), designado de resguardo (solo si se captura; se identifica por su correo institucional) y DDT (grupo `PFPA_LDAP_GRUPO_DDT`). El orden entre pendientes no importa. El acuse de entrega físico se sustituye por la validación de la DDT.
- Las validaciones posteriores cargan el PDF recibido; solo se acepta si es idéntico a la versión más reciente registrada. Cada validación agrega una hoja de SELLOS DIGITALES.
- La cadena de cada sello (versión 2.0) incluye folio, rol, número de validación, identidad, fecha, huella del formato sin sellos y huella del PDF validado.
- La carga de PDF se conserva para los formatos aún no digitalizados.

## Consecuencias

La DDT conserva datos personales estructurados de terceros (número de empleado, correos, puestos). Queda pendiente definir el aviso de privacidad y el responsable del tratamiento.

### ADR-018, adición (v0.7.0): DDT-FO-003 y DDT-FO-010

- El motor admite tablas de renglones (`tabla`), condiciones alternativas (`$alguno`), las reglas `fecha_orden` y `distintos`, validaciones condicionales (`requerida_si`), bloques de texto (`textos`) y grupos funcionales del DA (`grupo`: DDT, DRMSG).
- DDT-FO-003: una sola validación (solicitante); la solicitud queda completa al sellar.
- DDT-FO-010: lo captura el usuario que retira los bienes. Validan el jefe inmediato (por su correo) y, en oficinas centrales, Recursos Materiales (grupo DRMSG) y la DDT; en oficinas regionales, el encargado de la oficina (por su correo).
- La versión en línea del DDT-FO-010 agrega "Tipo de oficina" y los datos del encargado regional, que el formato en Word no tiene y que son necesarios para saber qué sellos se requieren. Se recomienda incorporarlos al formato oficial en su siguiente versión.

### ADR-018, adición (v0.8.0): alineación con DDT-PR-003, DDT-PR-004 y DDT-PR-010

Se contrastó cada formato con su procedimiento (políticas, tabla de actividades y diagramas BPMN):

- DDT-FO-010 (PR-010, act. 1-7 y P6): requisita y autoriza el jefe (solicitante); después sella el usuario la responsiva (identificado por su correo); en oficinas centrales, Recursos Materiales y después la DDT; en regionales, el encargado. El orden es obligatorio (`despues_de`). Por la DDT sella un jefe de departamento o el titular (grupo DDT_MANDOS). El aviso no se envía a la mesa de ayuda.
- DDT-FO-004 (PR-004, P6 y P10): el acuse de la DDT solo se exige si se retiene equipo que está en la DDT, y va después del designado. Una retención por investigación o auditoría no admite Renovación.
- DDT-FO-003 (PR-003, P1 y Tabla 1): el solicitante no puede ser el usuario; la ubicación (oficinas centrales o unidad regional) se pide para cualquier origen.

## Adenda v0.9.0 — Grupos funcionales, sello de la mesa y constancia exclusiva de la DDT

- **Grupos del DA**: `DDT` (solo mandos: titular y jefes de departamento), `MESA` (mesa de servicio) y `DRMSG` (Recursos Materiales). Variables `PFPA_LDAP_GRUPO_DDT`, `PFPA_LDAP_GRUPO_MESA`, `PFPA_LDAP_GRUPO_DRMSG`. Cualquier integrante puede sellar por su grupo; un mismo usuario sella una sola vez cada solicitud (UNIQUE solicitud+usuario), lo que obliga a que recepción (MESA) y acuse de entrega los den personas distintas.
- **DDT-FO-004**: SOLICITANTE → DESIGNADO (si aplica) → MESA «Recibe y valida» → ACUSE (MESA o DDT, solo si el equipo queda en la DDT).
- **DDT-FO-003**: SOLICITANTE → MESA «Recibe y valida».
- **DDT-FO-010**: el enterado de la DDT lo da el grupo `DDT` (mandos), no la mesa.
- **Carga de PDF**: deja de ser el flujo general; queda como «Constancia de la DDT», exclusiva del grupo `DDT` (403 para los demás; `/` redirige a Formatos). Admite PDF de solicitudes en línea sin alterar su ruta de sellos.
- **Nota de la DDT**: se imprime en la hoja de sellos y su SHA-256 entra en la cadena (versión 1.1); se guarda en `operaciones.nota` y `scripts/verificar.py` la muestra para cotejo.
- Riesgo aceptado y abierto: la DDT administra los grupos del DA que autorizan a sellar (separación de funciones pendiente).
