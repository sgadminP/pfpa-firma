# PFPA-FIRMA — Modelo de Datos

**Estado:** En revisión  
**Versión:** 1.0  
**Proyecto:** PFPA-FIRMA

---

# 1. Propósito

Este documento define el modelo lógico de datos de PFPA-FIRMA para la Fase 1 — MVP.

El modelo deberá permitir representar de manera consistente:

- usuarios institucionales;
- operaciones documentales;
- folios;
- documentos originales;
- documentos procesados;
- huellas de integridad;
- evidencia;
- eventos de trazabilidad;
- estados de las operaciones.

El modelo deberá preservar la separación conceptual entre la operación, los metadatos, los documentos y la evidencia generada.

La implementación física de la base de datos podrá definirse posteriormente, siempre que respete las relaciones y restricciones establecidas en este documento.

---

# 2. Principios del modelo

El modelo de datos deberá observar los siguientes principios:

1. Una operación documental constituye la unidad lógica de trazabilidad.
2. Un folio identifica una operación y no sustituye al identificador interno de la operación.
3. El documento original y el documento procesado son objetos documentales distintos.
4. La huella del documento original y la huella del documento procesado deberán conservarse de manera independiente.
5. Los archivos documentales no deberán utilizarse como sustituto de los metadatos estructurados.
6. Los eventos de trazabilidad deberán relacionarse con la operación correspondiente.
7. La eliminación o modificación de un documento no deberá realizarse mediante operaciones ordinarias que destruyan la trazabilidad.
8. El modelo deberá permitir evolución posterior hacia otros tipos documentales y namespaces.
9. Las relaciones entre registros y documentos deberán permitir detectar inconsistencias y documentos huérfanos.
10. El modelo deberá evitar almacenar información que no sea necesaria para la operación, evidencia o trazabilidad.

---

# 3. Entidades principales

El MVP contempla inicialmente las siguientes entidades lógicas:

| Entidad | Propósito |
|---|---|
| Usuario | Identidad institucional asociada a las operaciones |
| Operación | Unidad lógica del procesamiento documental |
| Folio | Identificador institucional visible de la operación |
| Documento | Representación lógica de un objeto documental |
| Evidencia | Información generada para demostrar las condiciones de procesamiento |
| Evento | Registro cronológico de actividades relevantes |
| Namespace | Espacio lógico utilizado para generación de folios |

Estas entidades podrán materializarse mediante tablas, vistas, objetos o mecanismos equivalentes dependiendo de la tecnología de base de datos aprobada.

---

# 4. Usuario

La entidad Usuario representa la identidad institucional utilizada para realizar una operación documental.

Como mínimo deberá permitir identificar de manera estable al usuario autenticado.

Atributos lógicos mínimos:

| Atributo | Descripción |
|---|---|
| `usuario_id` | Identificador interno del usuario |
| `identidad_institucional` | Identificador proveniente del sistema institucional de identidad |
| `nombre` | Nombre del usuario, cuando sea necesario |
| `correo` | Correo institucional, cuando sea necesario |
| `activo` | Indicador de vigencia de la identidad |
| `created_at` | Fecha y hora de alta del registro |
| `updated_at` | Fecha y hora de última actualización |

La identidad institucional deberá ser única dentro del sistema.

El modelo no deberá almacenar contraseñas institucionales cuando la autenticación sea realizada mediante Directorio Activo.

---

# 5. Operación

La entidad Operación representa una ejecución documental realizada por un usuario autenticado.

Constituye la unidad principal de relación entre identidad, folio, documentos, evidencia y eventos.

Atributos lógicos mínimos:

| Atributo | Descripción |
|---|---|
| `operacion_id` | Identificador interno único de la operación |
| `usuario_id` | Usuario que inició la operación |
| `folio_id` | Folio asociado a la operación |
| `estado` | Estado actual de la operación |
| `tipo_documento` | Tipo lógico del documento procesado |
| `created_at` | Fecha y hora de inicio |
| `completed_at` | Fecha y hora de finalización, cuando corresponda |
| `resultado` | Resultado de la operación |
| `error_code` | Código interno de error, cuando corresponda |

El `operacion_id` deberá ser independiente del folio.

Una operación deberá conservar su identidad aunque posteriormente resulte inválida, rechazada, cancelada o fallida.

---

# 6. Folio

La entidad Folio representa el identificador institucional visible asociado a una operación.

El formato del MVP será:

`DDT-AAAA-NNNNNN`

El modelo deberá permitir representar:

- namespace;
- año;
- consecutivo.

Atributos lógicos mínimos:

| Atributo | Descripción |
|---|---|
| `folio_id` | Identificador interno del folio |
| `namespace_id` | Namespace utilizado |
| `anio` | Año de asignación |
| `consecutivo` | Consecutivo numérico |
| `folio` | Representación textual completa |
| `created_at` | Fecha y hora de asignación |

Deberá existir una restricción de unicidad sobre la combinación:

`namespace_id + anio + consecutivo`

El folio textual completo también deberá ser único.

La asignación del folio deberá realizarse mediante un mecanismo transaccional que impida duplicidades.

Un folio asignado no deberá reutilizarse.

---

# 7. Namespace

La entidad Namespace representa el espacio lógico utilizado para generar folios.

El MVP utilizará:

`DDT`

El modelo deberá permitir incorporar posteriormente otros namespaces sin modificar fundamentalmente la estructura de foliado.

Atributos lógicos mínimos:

| Atributo | Descripción |
|---|---|
| `namespace_id` | Identificador interno |
| `codigo` | Código del namespace |
| `descripcion` | Descripción |
| `activo` | Indicador de vigencia |
| `created_at` | Fecha y hora de alta |

El código del namespace deberá ser único.

La administración de namespaces adicionales queda fuera del alcance del MVP.

---

# 8. Documento

La entidad Documento representa un objeto documental asociado a una operación.

El documento deberá distinguirse por su función dentro de la operación.

Como mínimo deberán existir los tipos:

- `ORIGINAL`
- `PROCESADO`

Atributos lógicos mínimos:

| Atributo | Descripción |
|---|---|
| `documento_id` | Identificador interno único |
| `operacion_id` | Operación a la que pertenece |
| `tipo` | ORIGINAL o PROCESADO |
| `nombre_original` | Nombre del archivo recibido o generado |
| `mime_type` | Tipo MIME |
| `extension` | Extensión del archivo |
| `tamano_bytes` | Tamaño del archivo |
| `hash_sha256` | Huella SHA-256 del objeto documental |
| `storage_reference` | Referencia al almacenamiento |
| `created_at` | Fecha y hora de incorporación |

El contenido binario del documento no deberá confundirse con sus metadatos.

La referencia de almacenamiento no deberá constituir el identificador lógico principal del documento.

---

# 9. Relación entre documentos

Una operación del MVP deberá poder relacionar como mínimo:

`Operación → Documento ORIGINAL`

y

`Operación → Documento PROCESADO`

El documento original y el documento procesado deberán tener identificadores independientes.

El modelo deberá permitir determinar inequívocamente qué documento procesado deriva de qué documento original.

La relación deberá conservarse aunque los documentos se encuentren posteriormente en diferentes niveles de almacenamiento.

---

# 10. Evidencia

La entidad Evidencia representa la información generada por PFPA-FIRMA para documentar las condiciones bajo las cuales se realizó una operación.

La evidencia deberá relacionarse directamente con la operación.

Atributos lógicos mínimos:

| Atributo | Descripción |
|---|---|
| `evidencia_id` | Identificador interno |
| `operacion_id` | Operación asociada |
| `folio` | Folio asociado |
| `documento_original_id` | Referencia al documento ORIGINAL que sustenta la evidencia |
| `documento_procesado_id` | Referencia al documento PROCESADO que sustenta la evidencia |
| `usuario_id` | Identidad asociada |
| `timestamp` | Fecha y hora de generación |
| `version` | Versión de la evidencia |
| `created_at` | Fecha y hora de registro |

La evidencia no deberá considerarse equivalente a una firma electrónica criptográfica.

Los hashes del documento original y del documento procesado deberán obtenerse de los respectivos registros de la entidad Documento mediante sus referencias documentales.

La entidad Evidencia no deberá mantener copias independientes de dichos hashes que puedan convertirse en una segunda fuente de verdad.

---

# 11. Evento

La entidad Evento representa una actividad relevante ocurrida durante el ciclo de vida de una operación.

Atributos lógicos mínimos:

| Atributo | Descripción |
|---|---|
| `evento_id` | Identificador interno |
| `operacion_id` | Operación asociada |
| `tipo_evento` | Tipo de evento |
| `timestamp` | Fecha y hora del evento |
| `usuario_id` | Usuario asociado, cuando corresponda |
| `resultado` | Resultado del evento |
| `detalle` | Información técnica u operativa necesaria |
| `correlation_id` | Identificador de correlación |

Como mínimo deberán poder representarse eventos correspondientes a:

- autenticación;
- recepción;
- validación;
- foliado;
- cálculo de hash;
- generación del procesado;
- almacenamiento;
- entrega;
- consulta;
- error;
- cambio de estado.

Los eventos deberán conservar información temporal suficiente para reconstruir la secuencia de una operación.

---

# 12. Relaciones principales

Las relaciones lógicas mínimas serán:

`Usuario 1:N Operación`

`Namespace 1:N Folio`

`Folio 1:1 Operación`

`Operación 1:N Documento`

`Operación 1:N Evento`

`Operación 1:N Evidencia`

Una operación podrá contar con múltiples versiones de evidencia. La combinación `operacion_id + version` deberá ser única.

La implementación deberá garantizar la integridad referencial correspondiente.

Una operación no deberá quedar asociada a un folio inexistente.

Un documento no deberá quedar asociado a una operación inexistente.

Un evento no deberá quedar asociado a una operación inexistente.

---

# 13. Estados de operación

El modelo deberá permitir representar al menos los siguientes estados lógicos:

- `INICIADA`
- `VALIDANDO`
- `PROCESANDO`
- `COMPLETADA`
- `RECHAZADA`
- `ERROR`
- `CANCELADA`

La transición entre estados deberá estar controlada por las reglas funcionales de la aplicación.

Una operación en estado `COMPLETADA` deberá contar con los documentos y evidencia requeridos por el MVP.

Una operación fallida no deberá provocar la reutilización del folio asignado.

---

# 14. Integridad y restricciones

Como mínimo deberán establecerse las siguientes restricciones:

1. `usuario_id` deberá identificar un usuario existente.
2. `operacion_id` deberá ser único.
3. `folio_id` deberá ser único.
4. El folio textual deberá ser único.
5. La combinación `namespace_id + anio + consecutivo` deberá ser única.
6. Una operación deberá tener como máximo un documento `ORIGINAL` correspondiente al procesamiento.
7. Una operación completada deberá tener un documento `PROCESADO`.
8. Los documentos deberán tener una huella SHA-256 registrada.
9. Los eventos deberán pertenecer a una operación existente.
10. Las evidencias deberán pertenecer a una operación existente.
11. Las referencias `documento_original_id` y `documento_procesado_id` de una evidencia deberán corresponder a documentos existentes y asociados a la misma operación.
12. Los documentos no deberán existir sin una operación asociada.
13. Los registros de operación no deberán apuntar a documentos inexistentes.
14. La combinación `operacion_id + version` deberá ser única dentro de Evidencia.

Las restricciones físicas definitivas deberán definirse durante el diseño de la base de datos.

---

# 15. Separación entre datos y almacenamiento documental

La base de datos deberá conservar metadatos y referencias controladas hacia los objetos documentales.

El almacenamiento de los archivos deberá permanecer conceptualmente separado de las entidades estructuradas.

La implementación podrá utilizar almacenamiento local, volumen dedicado, almacenamiento institucional u otra solución compatible con la arquitectura aprobada.

El cambio de ubicación física del documento no deberá requerir modificar su identidad lógica.

---

# 16. Evolución del modelo

El modelo deberá permitir incorporar posteriormente:

- nuevos tipos documentales;
- nuevos namespaces;
- nuevos tipos de evidencia;
- firma PAdES;
- certificados;
- sello de tiempo;
- verificación documental;
- QR;
- preservación a largo plazo;
- almacenamiento histórico.

Estas capacidades no forman parte del modelo funcional obligatorio del MVP cuando su implementación no haya sido definida.

La incorporación de nuevas capacidades deberá evitar alterar innecesariamente la trazabilidad de las operaciones existentes.

---

# 17. Decisiones pendientes

Antes de declarar aprobado este modelo deberán definirse, como mínimo:

- tecnología concreta de base de datos;
- estrategia de identificadores internos;
- tipos de datos;
- índices;
- estrategia de concurrencia para folios;
- estrategia de transacciones;
- política de eliminación lógica;
- estrategia de auditoría;
- estrategia de migraciones;
- estrategia de respaldo y recuperación.

Las decisiones arquitectónicas que afecten materialmente al modelo deberán documentarse mediante ADR.

---

# 18. Criterios de aceptación

El modelo se considerará técnicamente aceptable cuando permita:

1. identificar inequívocamente a un usuario;
2. crear una operación documental;
3. asignar un folio único;
4. relacionar el folio con la operación;
5. registrar el documento original;
6. registrar el documento procesado;
7. conservar hashes independientes;
8. registrar evidencia;
9. registrar eventos cronológicos;
10. reconstruir la trazabilidad de una operación;
11. detectar relaciones documentales inconsistentes;
12. evolucionar hacia las fases posteriores sin alterar el núcleo de trazabilidad.

---

# 19. Estado del documento

Este documento constituye la definición inicial del modelo lógico de datos de PFPA-FIRMA.

Permanece **En revisión** hasta que las decisiones pendientes sean resueltas y el modelo sea contrastado con la arquitectura, requisitos funcionales, requisitos no funcionales y decisiones arquitectónicas vigentes.

