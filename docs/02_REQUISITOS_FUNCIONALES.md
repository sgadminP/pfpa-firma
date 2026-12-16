# PFPA-FIRMA — Requisitos Funcionales

**Estado:** En revisión  
**Versión:** 1.0  
**Proyecto:** PFPA-FIRMA

---

# 1. Propósito

Este documento define los requisitos funcionales de PFPA-FIRMA para su desarrollo incremental.

El alcance funcional se organiza de acuerdo con el roadmap establecido:

- Fase 1 — MVP.
- Fase 2 — Piloto.
- Fase 3 — Firma electrónica.

Los requisitos identificados como `RF-MVP` corresponden al alcance funcional inicial y deberán ser verificables mediante pruebas.

Los requisitos de fases posteriores se documentan como capacidades previstas y no forman parte de la implementación inicial del MVP.

---

# 2. Alcance funcional del MVP

El MVP estará orientado inicialmente al procesamiento de **Solicitudes de Servicios TICS de la Dirección de Desarrollo Tecnológico (DDT)** que ya hayan sido requisitadas por el usuario y estén disponibles en formato PDF.

El usuario será responsable de contar previamente con el documento PDF debidamente requisitado.

PFPA-FIRMA no generará ni editará el contenido funcional de la solicitud durante el MVP.

El sistema recibirá el documento PDF, lo identificará, validará, asociará a la identidad institucional del usuario autenticado, generará un folio, calculará la huella criptográfica SHA-256 del documento original, generará un documento procesado con evidencia digital visible, conservará tanto el documento original como el procesado y registrará la trazabilidad de la operación.

El diseño deberá permitir que el mecanismo documental pueda evolucionar posteriormente para procesar otros tipos de documentos, procesos, áreas o sistemas sin que el núcleo de foliado, evidencia y trazabilidad quede limitado exclusivamente al formato utilizado durante el MVP.

---

# 3. Actores

## 3.1 Usuario

Persona que se autentica mediante su identidad institucional y procesa un documento PDF mediante PFPA-FIRMA.

El usuario deberá quedar asociado a la operación documental realizada.

## 3.2 Responsable DDT

Usuario institucional autorizado para consultar o gestionar las operaciones y evidencias que correspondan a sus atribuciones.

Las funciones concretas del responsable DDT serán definidas en los requisitos y controles de acceso correspondientes.

## 3.3 Administrador

Usuario autorizado para realizar funciones administrativas y técnicas del sistema.

Las funciones administrativas específicas deberán definirse posteriormente en los documentos de seguridad, identidad y arquitectura.

## 3.4 Sistema PFPA-FIRMA

Componente responsable de ejecutar las reglas funcionales, generar identificadores, procesar documentos, calcular huellas, generar evidencia y registrar la trazabilidad correspondiente.

---

# 4. Convención de identificadores

Los requisitos funcionales del MVP utilizarán la siguiente nomenclatura:

`RF-MVP-NNN`

Los requisitos futuros utilizarán:

`RF-F2-NNN`

para Fase 2 y:

`RF-F3-NNN`

para Fase 3.

La numeración deberá mantenerse estable una vez que un requisito haya sido formalmente incorporado al repositorio.

Los cambios sustanciales de un requisito deberán conservar trazabilidad mediante Git y, cuando corresponda, mediante un registro de cambio o ADR.

---

# 5. Requisitos funcionales del MVP

## 5.1 Identidad y autenticación

### RF-MVP-001 — Autenticación institucional del usuario

**Prioridad:** Obligatorio

El sistema deberá requerir la autenticación del usuario antes de permitir el procesamiento de un documento.

La autenticación deberá realizarse mediante la identidad institucional de Directorio Activo (DA) definida para el proyecto.

El mecanismo técnico concreto de integración con la infraestructura institucional de identidad deberá definirse en la documentación de identidad, seguridad y arquitectura correspondiente.

**Criterio de aceptación:**

Un usuario no autenticado no podrá iniciar una operación de procesamiento documental.

---

### RF-MVP-002 — Identificación del usuario autenticado

**Prioridad:** Obligatorio

El sistema deberá identificar inequívocamente al usuario autenticado y asociar dicha identidad con la operación documental realizada.

Como mínimo deberá conservarse un identificador institucional estable del usuario.

La información adicional que deba conservarse, como nombre, correo institucional, cargo u otros atributos, deberá definirse en el modelo de identidad y evidencia.

**Criterio de aceptación:**

Una operación registrada deberá poder relacionarse inequívocamente con el usuario institucional que la realizó.

---

### RF-MVP-003 — Inicio de operación documental

**Prioridad:** Obligatorio

El sistema deberá generar una operación documental identificable cuando un usuario autenticado inicie el procesamiento de un documento.

La operación deberá constituir la unidad lógica que relacione:

- usuario;
- documento original;
- folio;
- evidencia;
- documento procesado;
- fecha y hora;
- resultado;
- eventos relevantes.

**Criterio de aceptación:**

Cada procesamiento deberá generar una operación identificable y trazable.

---

# 5.2 Recepción y validación del documento

### RF-MVP-004 — Recepción y reconocimiento del formato del documento

**Prioridad:** Obligatorio

El sistema deberá permitir que un usuario autenticado cargue un documento PDF previamente generado y requisitado.

Durante el MVP, el documento corresponderá a una Solicitud de Servicios TICS de la DDT.

El sistema deberá reconocer el formato mediante la estructura estable del encabezado institucional definido para el formato admitido.

El reconocimiento deberá considerar la estructura del encabezado y sus elementos identificadores, incluyendo el código del formato cuando corresponda. La versión indicada en el encabezado será independiente del identificador del formato y no deberá convertir por sí misma una versión en un formato diferente.

El reconocimiento del formato tendrá como finalidad determinar si el documento recibido es procesable por PFPA-FIRMA. No deberá considerarse como una validación de autenticidad, validez administrativa, contenido, datos, firmas, cargos o correspondencia entre las personas mencionadas en el documento y el usuario autenticado.

El sistema no deberá requerir que el contenido funcional de la solicitud sea capturado nuevamente dentro de PFPA-FIRMA.

Durante el MVP no existirá una funcionalidad de administración, alta, baja, modificación o versionado de formatos por parte de los usuarios.

El diseño deberá permitir que posteriormente puedan procesarse otros tipos de documentos sin modificar el principio fundamental de recepción y reconocimiento de un documento previamente generado.

**Criterio de aceptación:**

Un usuario autenticado podrá proporcionar un PDF previamente generado. Si el documento cumple la estructura de reconocimiento del formato admitido, podrá continuar al procesamiento; en caso contrario, la operación deberá rechazarse con un mensaje indicando que el formato no cumple con las especificaciones requeridas.

---

### RF-MVP-005 — Identificación de la operación mediante folio

**Prioridad:** Obligatorio

El sistema deberá generar un folio único para cada operación documental procesada.

El formato del folio durante el MVP será:

`DDT-AAAA-NNNNNN`

donde:

- `DDT` corresponde al namespace de foliado de la Dirección de Desarrollo Tecnológico.
- `AAAA` corresponde al año de asignación.
- `NNNNNN` corresponde a un consecutivo numérico de seis posiciones.

Ejemplos:

`DDT-2026-000001`

`DDT-2026-000002`

`DDT-2026-999999`

Al comenzar un nuevo año calendario, el consecutivo deberá iniciar nuevamente en `000001`.

Ejemplo:

`DDT-2027-000001`

El consecutivo deberá ser independiente para cada combinación de namespace y año.

La generación del consecutivo deberá garantizar la unicidad mediante un mecanismo transaccional.

El sistema no deberá reutilizar un folio previamente asignado, incluso cuando la operación asociada posteriormente resulte inválida, rechazada, cancelada o fallida.

El namespace no deberá quedar implementado como una constante rígida del código de la aplicación.

El MVP utilizará exclusivamente el namespace `DDT`, pero el modelo deberá permitir la incorporación futura de otros namespaces sin modificar fundamentalmente la lógica de generación de folios.

La administración y configuración de namespaces adicionales no forma parte del MVP.

**Criterio de aceptación:**

No deberán existir dos operaciones con el mismo folio y una operación fallida no deberá provocar la reutilización de un folio previamente asignado.

---

### RF-MVP-006 — Validación del archivo recibido

**Prioridad:** Obligatorio

El sistema deberá validar que el archivo recibido cumpla las condiciones técnicas mínimas establecidas para su procesamiento.

Como mínimo deberán considerarse:

- formato PDF;
- existencia del archivo;
- tamaño máximo permitido;
- integridad estructural básica del archivo;
- número de hojas físicas del documento recibido;
- condiciones de seguridad definidas para archivos recibidos.

El número de hojas del documento recibido corresponderá al número de páginas físicas contenidas en el PDF.

Durante el MVP, el formato de Solicitud de Servicios TICS tendrá como máximo dos hojas físicas. El sistema no deberá agregar hojas vacías ni reservar previamente páginas para los SELLOS DIGITALES.

Los límites concretos deberán establecerse en los requisitos no funcionales y de seguridad.

Cuando el archivo no cumpla las condiciones establecidas, el sistema deberá rechazar la operación y no deberá generar el documento procesado ni los SELLOS DIGITALES correspondientes.

**Criterio de aceptación:**

Un archivo que no cumpla las condiciones establecidas no deberá pasar al procesamiento documental.

---

### RF-MVP-007 — Preservación del documento original

**Prioridad:** Obligatorio

El sistema deberá conservar una copia del documento PDF original recibido antes de generar el documento procesado.

El documento original deberá conservarse sin alteraciones durante todo su ciclo de procesamiento y conservación.

El documento original y el documento procesado deberán constituir objetos documentales distintos y deberán quedar relacionados con la misma operación y folio.

**Criterio de aceptación:**

El sistema deberá poder recuperar posteriormente el mismo documento original que fue recibido durante la operación.

---

# 5.3 Integridad y evidencia

### RF-MVP-008 — Cálculo de huella SHA-256 del documento original

**Prioridad:** Obligatorio

El sistema deberá calcular una huella criptográfica SHA-256 sobre los bytes del archivo PDF original recibido.

La huella deberá calcularse antes de incorporar cualquier elemento adicional al documento.

La huella deberá asociarse de manera permanente con la operación y con el documento original.

La huella del documento original será la que se utilizará como referencia en la evidencia digital visible incorporada al documento procesado.

**Criterio de aceptación:**

Al volver a calcular SHA-256 sobre una copia idéntica del documento original, el resultado deberá coincidir con la huella registrada.

---

### RF-MVP-009 — Registro de evidencia digital

**Prioridad:** Obligatorio

El sistema deberá generar y conservar evidencia digital asociada a la operación documental.

Para efectos de presentación al usuario, la evidencia digital visible generada por el MVP se denominará **SELLOS DIGITALES**.

La evidencia deberá permitir relacionar, como mínimo:

- usuario autenticado;
- identificador institucional del usuario;
- operación;
- folio;
- documento original;
- huella SHA-256 del documento original;
- fecha y hora;
- resultado de la operación;
- documento procesado.

La evidencia deberá generarse a partir de la información registrada y asociada a la operación correspondiente.

Los elementos adicionales de evidencia serán definidos en el modelo de evidencia.

**Criterio de aceptación:**

Una operación deberá contar con un registro de evidencia que permita reconstruir sus elementos esenciales.

---

### RF-MVP-010 — Registro de fecha y hora

**Prioridad:** Obligatorio

El sistema deberá registrar la fecha y hora asociadas a los eventos relevantes de la operación.

La fuente temporal, zona horaria, precisión y controles correspondientes deberán definirse en los requisitos no funcionales y de arquitectura.

**Criterio de aceptación:**

La operación deberá conservar información temporal suficiente para establecer cuándo ocurrió cada evento relevante.

---

### RF-MVP-011 — Asociación entre usuario, operación y documentos

**Prioridad:** Obligatorio

El sistema deberá mantener una relación inequívoca entre:

- identidad del usuario;
- operación;
- folio;
- documento original;
- huella del documento original;
- documento procesado;
- huella del documento procesado.

**Criterio de aceptación:**

A partir del folio deberá poder determinarse la relación entre el usuario, el documento original y el documento procesado correspondientes.

---

# 5.4 Generación del documento procesado

### RF-MVP-012 — Generación del PDF procesado

**Prioridad:** Obligatorio

El sistema deberá generar un PDF procesado a partir del documento original recibido.

El PDF procesado deberá conservar íntegramente las hojas físicas del documento original y agregar una única hoja adicional al final, destinada exclusivamente a los **SELLOS DIGITALES** correspondientes a la operación.

La incorporación de la hoja de SELLOS DIGITALES no deberá modificar intencionalmente el contenido funcional del documento original.

El número de hojas del documento procesado deberá ser igual al número de hojas físicas del documento recibido más una.

Durante el MVP, la hoja de SELLOS DIGITALES tendrá una presentación predefinida y no configurable por el usuario.

El sistema no deberá generar hojas vacías adicionales ni reservar previamente páginas para los SELLOS DIGITALES.

**Criterio de aceptación:**

El sistema deberá generar un documento PDF procesado que conserve las páginas físicas originales, en el mismo orden, y contenga exactamente una hoja adicional de SELLOS DIGITALES al final.

---

### RF-MVP-013 — Generación de la hoja de SELLOS DIGITALES

**Prioridad:** Obligatorio

El PDF procesado deberá incorporar, como última hoja, una hoja adicional denominada **SELLOS DIGITALES**.

La hoja de SELLOS DIGITALES deberá contener como mínimo:

- folio;
- persona que realizó la operación;
- fecha y hora;
- huella SHA-256 del documento original.

La huella SHA-256 mostrada deberá corresponder exactamente a la huella registrada del documento PDF original recibido.

Los datos visibles deberán generarse a partir de la información registrada y asociada a la operación correspondiente.

La presentación gráfica de la hoja de SELLOS DIGITALES será predefinida y no configurable por el usuario durante el MVP.

La hoja de SELLOS DIGITALES no deberá denominarse ni presentarse como firma electrónica PAdES durante el MVP.

La leyenda institucional **“El presente formato solo es válido con los sellos digitales correspondientes.”** deberá formar parte de la presentación institucional definida para el formato y de la hoja de SELLOS DIGITALES.

La leyenda institucional tendrá carácter informativo y no deberá utilizarse como mecanismo para reconocer o validar el formato.

**Criterio de aceptación:**

El PDF procesado deberá conservar todas las hojas físicas del documento original y contener una única hoja adicional al final, identificada como SELLOS DIGITALES, cuyos datos permitan relacionarla inequívocamente con el registro de la operación.

---

### RF-MVP-014 — Cálculo de huella SHA-256 del documento procesado

**Prioridad:** Obligatorio

El sistema deberá calcular y conservar la huella criptográfica SHA-256 del PDF procesado.

La huella del documento procesado deberá calcularse sobre los bytes del archivo PDF resultante, una vez incorporada la evidencia digital visible.

La huella del documento procesado será independiente de la huella del documento original.

El sistema deberá distinguir expresamente entre:

- `hash_original`;
- `hash_procesado`.

**Criterio de aceptación:**

El sistema deberá conservar hashes independientes para el documento original y el documento procesado, y deberá poder verificar posteriormente la integridad del documento procesado mediante su hash registrado.

---

# 5.5 Conservación documental

### RF-MVP-015 — Conservación de documento original y procesado

**Prioridad:** Obligatorio

El sistema deberá conservar:

1. el PDF original recibido;
2. el PDF procesado generado por PFPA-FIRMA.

Ambos documentos deberán estar relacionados con la misma operación y folio.

La conservación institucional del documento procesado deberá ser independiente de la entrega de una copia al usuario.

El mecanismo físico de almacenamiento deberá definirse en la arquitectura del sistema.

**Criterio de aceptación:**

Una operación completada deberá permitir localizar tanto el documento original como el documento procesado correspondiente.

---

### RF-MVP-016 — Identificación de los documentos conservados

**Prioridad:** Obligatorio

El sistema deberá mantener referencias inequívocas hacia el documento original y el documento procesado asociados con cada operación.

La ubicación física de los archivos no deberá constituir por sí misma el mecanismo principal de identificación.

La relación deberá mantenerse mediante identificadores controlados por el sistema.

El cambio de ubicación física de un archivo no deberá romper la relación lógica entre el documento y la operación.

**Criterio de aceptación:**

El sistema deberá poder relacionar ambos documentos con su operación aun cuando posteriormente cambie la ubicación física del almacenamiento.

---

# 5.6 Entrega al usuario

### RF-MVP-017 — Entrega del documento procesado

**Prioridad:** Obligatorio

El sistema deberá permitir que el usuario que procesó el documento obtenga una copia del PDF procesado generado por PFPA-FIRMA.

El documento entregado deberá corresponder exactamente al documento procesado conservado institucionalmente.

**Criterio de aceptación:**

El usuario deberá poder obtener una copia del PDF procesado correspondiente a su operación.

---

### RF-MVP-018 — Conservación institucional independiente

**Prioridad:** Obligatorio

La entrega del documento procesado al usuario no deberá eliminar, sustituir ni modificar la copia institucional conservada por PFPA-FIRMA.

La copia institucional deberá mantenerse asociada a la operación y al folio.

**Criterio de aceptación:**

La descarga o entrega del documento al usuario no deberá afectar la conservación institucional del documento procesado.

---

# 5.7 Consulta y trazabilidad

### RF-MVP-019 — Consulta de operación

**Prioridad:** Obligatorio

Los usuarios autorizados deberán poder consultar la información correspondiente a una operación conforme a sus permisos.

La consulta deberá permitir identificar, como mínimo:

- folio;
- estado;
- usuario;
- fecha y hora;
- documento original;
- documento procesado;
- huella del documento original;
- huella del documento procesado.

**Criterio de aceptación:**

Un usuario autorizado deberá poder consultar la información de una operación sin modificarla.

---

### RF-MVP-020 — Consulta de evidencia

**Prioridad:** Obligatorio

El sistema deberá permitir consultar la evidencia asociada a una operación.

La consulta deberá distinguir entre los datos correspondientes al documento original y los correspondientes al documento procesado.

**Criterio de aceptación:**

La evidencia registrada deberá poder consultarse sin modificar los datos de la operación ni los documentos conservados.

---

### RF-MVP-021 — Trazabilidad de eventos

**Prioridad:** Obligatorio

El sistema deberá registrar los eventos relevantes relacionados con el ciclo de vida de una operación.

Como mínimo deberán considerarse:

- autenticación asociada;
- inicio de operación;
- recepción del documento;
- validación;
- asignación de folio;
- cálculo de huella del documento original;
- generación del documento procesado;
- cálculo de huella del documento procesado;
- almacenamiento;
- entrega al usuario;
- errores relevantes;
- cambios de estado.

**Criterio de aceptación:**

Una operación deberá contar con información suficiente para reconstruir cronológicamente sus eventos relevantes.

---

# 5.8 Control de acceso y protección

### RF-MVP-022 — Control de acceso por función

**Prioridad:** Obligatorio

El sistema deberá restringir las funciones disponibles de acuerdo con el rol o autorización del usuario.

Como mínimo deberá distinguirse entre las funciones correspondientes al usuario que procesa documentos, las funciones de consulta autorizada y las funciones administrativas.

Los permisos concretos deberán definirse en la documentación de seguridad e identidad.

**Criterio de aceptación:**

Un usuario no autorizado no deberá poder acceder a funciones o información restringidas.

---

### RF-MVP-023 — Protección de evidencia y documentos conservados

**Prioridad:** Obligatorio

El sistema deberá impedir que usuarios no autorizados modifiquen o eliminen la evidencia, el documento original o el documento procesado asociados a operaciones procesadas.

Las reglas de conservación, modificación administrativa, eliminación lógica y retención deberán definirse posteriormente.

**Criterio de aceptación:**

Un usuario sin autorización no deberá poder modificar ni eliminar la evidencia ni los documentos conservados de una operación.

---

# 5.9 Errores y estados

### RF-MVP-024 — Registro de errores relevantes

**Prioridad:** Obligatorio

El sistema deberá registrar los errores relevantes que afecten el procesamiento de una operación.

Los errores deberán poder relacionarse con la operación cuando esta ya cuente con un identificador.

**Criterio de aceptación:**

Los errores relevantes deberán quedar registrados sin exponer información sensible innecesaria al usuario.

---

### RF-MVP-025 — Estados de la operación

**Prioridad:** Obligatorio

El sistema deberá mantener un estado controlado para cada operación.

Como mínimo deberán contemplarse estados equivalentes a:

- iniciada;
- recibida;
- validada;
- procesada;
- entregada;
- rechazada;
- fallida.

La nomenclatura definitiva y las transiciones permitidas deberán establecerse en el diseño de flujos operativos.

**Criterio de aceptación:**

Una operación no deberá poder realizar transiciones de estado que no estén permitidas por las reglas del sistema.

---

# 6. Reglas funcionales del foliado

## 6.1 Namespace inicial

El namespace utilizado por el MVP será:

`DDT`

## 6.2 Formato

El formato será:

`DDT-AAAA-NNNNNN`

## 6.3 Reinicio anual

El consecutivo se reiniciará en `000001` al inicio de cada año calendario.

## 6.4 Independencia por namespace y año

El contador será independiente para cada combinación de namespace y año.

## 6.5 Unicidad

El sistema deberá garantizar que un mismo folio no pueda asignarse a dos operaciones.

## 6.6 No reutilización

Un folio asignado no deberá reutilizarse aunque la operación posteriormente sea cancelada, rechazada o resulte fallida.

## 6.7 Extensibilidad

El mecanismo deberá permitir la incorporación futura de namespaces adicionales sin modificar fundamentalmente la lógica de generación.

La administración de namespaces adicionales no forma parte del MVP.

---

# 7. Funcionalidades expresamente fuera del MVP

Las siguientes capacidades no forman parte de la implementación funcional inicial:

- firma criptográfica PAdES;
- certificados de firma;
- custodia de claves privadas de firma;
- validación criptográfica PAdES;
- QR de verificación;
- servicio de verificación pública;
- sello de tiempo especializado;
- validación a largo plazo de firmas;
- administración generalizada de múltiples namespaces;
- procesamiento generalizado de todos los documentos institucionales;
- generación o edición del contenido funcional de las Solicitudes de Servicios TICS;
- sustitución de sistemas institucionales existentes;
- gestión documental institucional integral.

La inclusión futura de estas capacidades deberá realizarse mediante requisitos específicos y documentación versionada.

---

# 8. Capacidades previstas para Fase 2

La Fase 2 utilizará como caso de uso los oficios institucionales de la DDT.

Las capacidades deberán contemplar, según los resultados del MVP:

- procesamiento de documentos institucionales;
- ampliación de flujos;
- operación con usuarios y responsables institucionales;
- controles de trazabilidad ampliados;
- auditoría;
- conservación y recuperación;
- continuidad operativa;
- controles administrativos;
- evaluación del modelo en operación real.

Los requisitos específicos de la Fase 2 deberán definirse antes de su implementación.

---

# 9. Capacidades previstas para Fase 3

La Fase 3 incorporará capacidades de firma electrónica criptográfica y verificación.

Como mínimo conceptual:

- firma PAdES;
- certificados y mecanismos de confianza;
- administración y protección de claves asociadas a la firma;
- validación criptográfica;
- QR de verificación;
- mecanismo de verificación documental;
- relación entre documento, firma y evidencia;
- evaluación de mecanismos de sello de tiempo;
- evaluación de validación a largo plazo.

Los requisitos específicos deberán definirse en documentos propios antes de su implementación.

---

# 10. Matriz inicial de trazabilidad

| Requisito | Documento de diseño | Prueba |
|---|---|---|
| RF-MVP-001 | 08_IDENTIDAD_Y_AUTENTICACION.md | 15_PRUEBAS.md |
| RF-MVP-004 | 10_FLUJOS_OPERATIVOS.md | 15_PRUEBAS.md |
| RF-MVP-005 | 06_MODELO_DE_DATOS.md | 15_PRUEBAS.md |
| RF-MVP-007 | 09_MODELO_DE_EVIDENCIA.md | 15_PRUEBAS.md |
| RF-MVP-008 | 09_MODELO_DE_EVIDENCIA.md | 15_PRUEBAS.md |
| RF-MVP-012 | 10_FLUJOS_OPERATIVOS.md | 15_PRUEBAS.md |
| RF-MVP-013 | 09_MODELO_DE_EVIDENCIA.md | 15_PRUEBAS.md |
| RF-MVP-015 | 04_ARQUITECTURA.md | 15_PRUEBAS.md |
| RF-MVP-019 | 19_TRAZABILIDAD.md | 15_PRUEBAS.md |
| RF-MVP-022 | 07_SEGURIDAD.md | 15_PRUEBAS.md |
| RF-MVP-023 | 07_SEGURIDAD.md | 15_PRUEBAS.md |

Esta matriz deberá ampliarse conforme se desarrollen los documentos de diseño y las pruebas.

---

# 11. Criterio de control de requisitos

Un requisito no deberá considerarse implementado únicamente porque exista código relacionado con él.

Para considerar un requisito implementado deberá existir:

1. definición documentada;
2. diseño correspondiente;
3. implementación;
4. prueba;
5. resultado de prueba;
6. trazabilidad mediante Git.

Los cambios relevantes en los requisitos deberán conservarse mediante el historial del repositorio.

---

# 12. Estado del documento

Este documento constituye la definición inicial de requisitos funcionales del MVP.

Su contenido deberá revisarse antes de declararse aprobado.

Una vez aprobado, cualquier modificación sustancial deberá conservar la trazabilidad correspondiente mediante Git y, cuando proceda, mediante ADR.
