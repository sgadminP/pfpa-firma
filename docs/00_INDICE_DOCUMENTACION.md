# PFPA-FIRMA — Índice Maestro de Documentación

## 1. Propósito

Este directorio contiene la documentación técnica, funcional, de seguridad, operativa y de arquitectura del proyecto PFPA-FIRMA.

El repositorio Git constituye la fuente de verdad del proyecto. Las decisiones relevantes deberán quedar documentadas y registradas mediante commits antes de considerarse consolidadas.

La memoria del asistente y las conversaciones se consideran únicamente mecanismos auxiliares de continuidad y no sustituyen la documentación versionada.

## 2. Roadmap del proyecto

### Fase 1 — MVP

Caso de uso inicial:

Solicitudes de Servicios TICS de la Dirección de Desarrollo Tecnológico (DDT).

Objetivo:

Demostrar un mecanismo institucional de gestión documental y generación de evidencia digital que permita identificar al usuario, identificar la operación, identificar el documento procesado, verificar su integridad mediante SHA-256 y conservar la trazabilidad correspondiente.

La Fase 1 no constituye todavía la implementación de firma electrónica criptográfica PAdES.

### Fase 2 — Piloto

Caso de uso:

Oficios institucionales de la DDT.

Objetivo:

Validar el modelo funcional, técnico, operativo y de trazabilidad utilizando documentos institucionales reales dentro de un ámbito controlado.

La Fase 2 reutiliza y amplía los componentes desarrollados en el MVP.

### Fase 3 — Firma electrónica

Objetivo:

Incorporar firma electrónica criptográfica sobre documentos PDF mediante PAdES y establecer mecanismos de verificación documental.

Componentes principales:

- Firma PAdES.
- Certificados y mecanismos de confianza.
- QR de verificación.
- Servicio o mecanismo de verificación.
- Validación de integridad.
- Validación criptográfica de la firma.
- Evidencia asociada.
- Consideraciones de sello de tiempo y validación a largo plazo, cuya determinación deberá realizarse durante el diseño de la Fase 3.

## 3. Separación conceptual obligatoria

El proyecto distingue expresamente los siguientes conceptos:

- Autenticación.
- Evidencia digital.
- Firma electrónica.
- Sello de tiempo.
- Verificación.

Estos conceptos no deberán tratarse como equivalentes ni combinarse conceptualmente sin una justificación técnica y, cuando corresponda, jurídica.

En particular:

Autenticación ≠ Evidencia ≠ Firma electrónica ≠ Sello de tiempo ≠ Verificación.

## 4. Documentación del proyecto

| Documento | Descripción | Estado |
|---|---|---|
| 00_INDICE_DOCUMENTACION.md | Índice maestro | En revisión |
| 01_VISION_Y_ALCANCE.md | Visión, objetivos y límites | Pendiente |
| 02_REQUISITOS_FUNCIONALES.md | Requisitos funcionales | Pendiente |
| 03_REQUISITOS_NO_FUNCIONALES.md | Requisitos no funcionales | Pendiente |
| 04_ARQUITECTURA.md | Arquitectura del sistema | En revisión |
| 05_DECISIONES_ARQUITECTONICAS.md | Decisiones arquitectónicas y ADR | En revisión |
| 06_MODELO_DE_DATOS.md | Modelo de datos | En revisión |
| 07_SEGURIDAD.md | Seguridad | Pendiente |
| 08_IDENTIDAD_Y_AUTENTICACION.md | Identidad y autenticación | Pendiente |
| 09_MODELO_DE_EVIDENCIA.md | Modelo de evidencia | Pendiente |
| 10_FLUJOS_OPERATIVOS.md | Flujos operativos | Pendiente |
| 11_FORMATOS_MVP.md | Formatos incluidos en MVP | Pendiente |
| 12_OFICIOS_PILOTO.md | Alcance documental del piloto | Pendiente |
| 13_PADES_Y_FIRMA_ELECTRONICA.md | PAdES y firma electrónica | Pendiente |
| 14_VERIFICACION_QR.md | QR y verificación | Pendiente |
| 15_PRUEBAS.md | Estrategia y resultados de pruebas | Pendiente |
| 16_DESPLIEGUE.md | Despliegue | Pendiente |
| 17_OPERACION_Y_CONTINUIDAD.md | Operación y continuidad | Pendiente |
| 18_RIESGOS.md | Riesgos | Pendiente |
| 19_TRAZABILIDAD.md | Trazabilidad y auditoría | Pendiente |

## 5. Architecture Decision Records

Las decisiones arquitectónicas relevantes deberán registrarse mediante ADR.

Las decisiones actualmente documentadas se encuentran en `05_DECISIONES_ARQUITECTONICAS.md`:

- ADR-001 — Arquitectura incremental del proyecto.
- ADR-002 — Separación entre metadatos y almacenamiento documental.
- ADR-003 — Huella SHA-256 como mecanismo inicial de integridad.
- ADR-004 — Directorio Activo como proveedor inicial de identidad.
- ADR-005 — Separación de la base de datos respecto de la aplicación.
- ADR-006 — Documentos originales inmutables.
- ADR-007 — PAdES fuera del MVP.
- ADR-008 — QR como mecanismo posterior de verificación.
- ADR-009 — Reportería básica en el MVP.
- ADR-010 — Procesamiento de documentos grandes.
- ADR-011 — Evolución del almacenamiento histórico.
- ADR-012 — Validación de seguridad antes del procesamiento.
- ADR-013 — Foliado transaccional.
- ADR-014 — Idempotencia de operaciones críticas.
- ADR-015 — Respaldo conjunto de información estructurada y documentos.

Las decisiones futuras deberán documentarse mediante nuevos ADR cuando exista información suficiente para tomar una decisión formal.

## 6. Regla de consolidación

Una decisión importante discutida durante el desarrollo no se considera consolidada únicamente por haber sido mencionada en una conversación.

Para considerarse consolidada deberá:

1. Ser identificada como decisión.
2. Quedar documentada en el archivo correspondiente.
3. Ser revisada.
4. Registrarse mediante un commit Git.
5. Mantenerse en el historial del repositorio.

Las modificaciones posteriores deberán conservar la trazabilidad de la decisión anterior.

## 7. Fuente de verdad

La fuente de verdad de PFPA-FIRMA es el repositorio Git del proyecto.

El repositorio remoto constituye además una copia independiente del repositorio local y deberá mantenerse sincronizado conforme a la estrategia de control de versiones definida para el proyecto.

## 8. Estados de documentación

Los documentos podrán encontrarse, como mínimo, en los siguientes estados:

- Borrador.
- En revisión.
- Aprobado.
- Obsoleto.

Un documento obsoleto no deberá eliminarse cuando su contenido sea necesario para conservar la trazabilidad histórica de una decisión.

## 9. Control de cambios

Los cambios relevantes de alcance, arquitectura, seguridad, modelo de datos, flujos, requisitos o decisiones técnicas deberán quedar registrados en Git.

Los cambios funcionales relevantes también deberán reflejarse en `CHANGELOG.md`.

## 10. Principio rector

PFPA-FIRMA deberá poder reconstruirse técnicamente a partir del repositorio Git sin depender de la memoria del asistente ni del contenido histórico de las conversaciones.
