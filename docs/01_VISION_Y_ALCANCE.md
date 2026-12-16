# PFPA-FIRMA — Visión y Alcance

**Estado:** En revisión  
**Versión:** 0.1  
**Proyecto:** PFPA-FIRMA

## 1. Propósito

PFPA-FIRMA es una solución institucional orientada a la gestión, trazabilidad, generación de evidencia digital y evolución progresiva hacia la firma electrónica de documentos.

El proyecto se desarrolla mediante una estrategia incremental de tres fases, iniciando con un caso de uso controlado de la Dirección de Desarrollo Tecnológico (DDT) y evolucionando posteriormente hacia documentos institucionales y mecanismos de firma electrónica sobre documentos PDF.

El diseño deberá permitir que las capacidades incorporadas en una fase puedan reutilizarse en las siguientes, evitando reconstrucciones innecesarias de la solución.

## 2. Objetivo general

Construir una plataforma capaz de gestionar documentos institucionales y generar evidencia verificable de las operaciones realizadas sobre ellos, con una evolución controlada hacia la firma electrónica criptográfica de documentos PDF y mecanismos de verificación documental.

El proyecto deberá priorizar:

- trazabilidad;
- integridad documental;
- identificación de los actores;
- seguridad;
- auditabilidad;
- reproducibilidad;
- evolución incremental;
- separación clara entre conceptos técnicos y jurídicos.

## 3. Problema que busca resolver

Los procesos documentales institucionales pueden depender de mecanismos dispersos para identificar al usuario, controlar documentos, demostrar cuándo ocurrió una operación y conservar evidencia de las acciones realizadas.

PFPA-FIRMA busca establecer una base tecnológica que permita controlar estos elementos de manera estructurada y trazable, comenzando con un caso de uso limitado y evolucionando gradualmente hacia mecanismos de firma electrónica.

El proyecto no pretende resolver desde su primera fase todo el universo de gestión documental o firma electrónica institucional.

## 4. Alcance general

El proyecto contempla tres fases de evolución:

1. Fase 1 — MVP.
2. Fase 2 — Piloto.
3. Fase 3 — Firma electrónica.

Cada fase tiene un objetivo, alcance documental y nivel de madurez diferente.

Una capacidad que no haya sido definida para una fase no deberá incorporarse automáticamente por anticipación. Las ampliaciones deberán evaluarse respecto del alcance, arquitectura, seguridad, operación y riesgos del proyecto.

---

# 5. Fase 1 — MVP

## 5.1 Caso de uso

El MVP se enfocará inicialmente en el siguiente caso de uso:

**Solicitudes de Servicios TICS de la Dirección de Desarrollo Tecnológico (DDT).**

El objetivo es utilizar un conjunto documental controlado para validar el funcionamiento de la plataforma y del modelo de evidencia digital.

La Fase 1 utilizará el formato institucional de Solicitud de Servicios TICS definido para el MVP.

El sistema deberá reconocer el formato mediante la estructura estable del encabezado institucional. El reconocimiento permitirá determinar si el documento recibido corresponde al formato admitido para procesamiento.

El reconocimiento del formato no constituye una validación de autenticidad, validez administrativa o contenido del documento.

El documento recibido conservará íntegramente sus páginas físicas. PFPA-FIRMA generará una única hoja adicional al final del documento procesado, destinada exclusivamente a los **SELLOS DIGITALES** correspondientes a la operación.

El número de hojas del documento procesado será igual al número de hojas físicas del documento recibido más una. Durante el MVP, el formato de Solicitud de Servicios TICS tendrá como máximo dos hojas físicas.

La presentación de la hoja de SELLOS DIGITALES será predefinida y no configurable por el usuario.

La Fase 1 no contempla una funcionalidad de administración, alta, baja, modificación o versionado de formatos por parte de los usuarios.

## 5.2 Objetivo de la Fase 1

Demostrar que PFPA-FIRMA puede gestionar una operación documental y generar evidencia suficiente para identificar:

- quién realizó la operación;
- qué operación se realizó;
- qué documento fue procesado;
- cuándo ocurrió la operación;
- cuál era la huella de integridad del documento;
- cuál fue el resultado de la operación.

La integridad documental inicial se apoyará en una huella criptográfica SHA-256.

## 5.3 Capacidades previstas

La Fase 1 deberá establecer las bases para:

- autenticación del usuario;
- identificación del usuario dentro de la operación;
- recepción y procesamiento controlado de documentos;
- identificación única de la operación;
- generación de huella SHA-256;
- registro de evidencia;
- trazabilidad de las operaciones;
- almacenamiento controlado de la información necesaria;
- consulta de la evidencia;
- pruebas de integridad;
- auditoría básica de las operaciones.

## 5.4 Límites de la Fase 1

El MVP no constituye por sí mismo un sistema de firma electrónica criptográfica PAdES.

No forma parte del alcance inicial de la Fase 1:

- firma criptográfica PAdES;
- infraestructura de certificados para firma;
- custodia de claves privadas de firma;
- sello de tiempo como servicio especializado;
- mecanismo de verificación mediante QR;
- validación criptográfica externa de una firma PAdES;
- implementación generalizada para todos los documentos institucionales; la Fase 1 se limita a la única plantilla definida para las Solicitudes de Servicios TICS del piloto;
- sustitución integral de los sistemas institucionales de gestión documental.

Estas capacidades serán evaluadas o implementadas en fases posteriores conforme al roadmap.

---

# 6. Fase 2 — Piloto

## 6.1 Caso de uso

La Fase 2 estará orientada principalmente al procesamiento de **Oficios institucionales de la DDT**.

Durante esta fase podrán incorporarse otros tipos documentales que sean seleccionados formalmente para el piloto y cuya incorporación aporte valor operativo, tales como credenciales, constancias, diplomas u otros documentos institucionales.

La incorporación de cada tipo documental deberá realizarse de manera controlada y podrá requerir una plantilla específica de procesamiento.

## 6.2 Objetivo

Validar el modelo desarrollado en el MVP sobre documentos institucionales reales y dentro de un ámbito operativo controlado.

La finalidad de esta fase no será únicamente comprobar que el software funciona, sino comprobar que el modelo puede integrarse de manera consistente en diferentes casos documentales institucionales.

La Fase 2 deberá permitir evolucionar desde la plantilla única utilizada en el MVP hacia un esquema controlado de plantillas documentales, sin convertir el sistema en un editor documental genérico.

## 6.3 Capacidades a validar

La Fase 2 deberá permitir evaluar, entre otros aspectos:

- operación con diferentes tipos de documentos institucionales seleccionados para el piloto;
- selección de la plantilla correspondiente al tipo documental;
- aplicación de reglas predefinidas de composición y presentación;
- definición controlada de la posición y dimensiones de la representación visible de la evidencia;
- aplicación de una escala o composición visual controlada cuando las características físicas del documento lo requieran, sin implicar compresión o reducción del tamaño físico del archivo PDF;
- generación de documentos procesados adecuados para su uso o impresión;
- trazabilidad de operaciones;
- identificación de responsables;
- control documental;
- conservación y recuperación de evidencia;
- auditoría;
- manejo de errores;
- controles de seguridad;
- operación administrativa;
- respaldo y recuperación;
- continuidad;
- criterios de aceptación institucional.

## 6.4 Evolución respecto del MVP

La Fase 2 reutilizará las capacidades técnicas desarrolladas en la Fase 1 y podrá ampliarlas cuando sea necesario para soportar el contexto institucional del piloto.

Las ampliaciones deberán documentarse y versionarse.

La Fase 2 no implica automáticamente la incorporación de firma electrónica PAdES. La necesidad y alcance de dicha capacidad pertenecen a la Fase 3.

---

# 7. Fase 3 — Firma electrónica

## 7.1 Objetivo

La Fase 3 incorporará capacidades de firma electrónica criptográfica sobre documentos PDF y mecanismos de verificación documental.

El objetivo técnico principal será evolucionar desde un modelo basado en evidencia de actuaciones hacia un modelo en el que el documento pueda contener una firma electrónica criptográfica verificable.

PFPA-FIRMA deberá quedar preparada para utilizar mecanismos institucionales de firma electrónica sin quedar acoplada a un proveedor, autoridad certificadora o mecanismo específico.

La Fase 3 podrá utilizar inicialmente el mecanismo institucional de firma que sea definido para el proyecto. Como evolución posterior, PFPA-FIRMA podrá consumir un servicio institucional de firma electrónica mediante interfaces de integración, cuando dicho servicio se encuentre disponible.

## 7.2 Componentes principales previstos

La Fase 3 contempla, como mínimo conceptual:

- firma electrónica mediante PAdES;
- integración con mecanismos de certificados y confianza;
- validación criptográfica de la firma;
- preservación de la integridad del documento;
- evidencia asociada a la operación de firma;
- mecanismo de verificación documental;
- QR asociado al mecanismo de verificación;
- capacidad de integración con servicios institucionales de firma electrónica.

La administración, custodia y utilización de claves privadas deberán resolverse mediante el mecanismo de firma que sea adoptado institucionalmente. PFPA-FIRMA no deberá asumir por defecto la custodia permanente de claves privadas de los usuarios.

Los mecanismos concretos, proveedores, perfiles de PAdES, infraestructura de certificados, integración con servicios institucionales de firma, mecanismos de sellado de tiempo y validación a largo plazo deberán definirse mediante los documentos técnicos y decisiones arquitectónicas correspondientes.

## 7.3 QR de verificación

El QR pertenece a la **Fase 3**.

El QR no constituye por sí mismo una firma electrónica ni sustituye la firma criptográfica.

Su función prevista será proporcionar un mecanismo práctico para acceder al servicio o mecanismo de verificación asociado al documento.

Conceptualmente:

    Documento firmado
           |
           +---- Firma PAdES
           |
           +---- Evidencia asociada
           |
           +---- QR
                    |
                    v
             Servicio de verificación
                    |
                    +---- Identificación del documento
                    +---- Integridad
                    +---- Estado de la firma
                    +---- Información de validación
                    +---- Evidencia asociada

El contenido exacto del QR y el mecanismo de verificación deberán definirse posteriormente.

## 7.4 Consideraciones de sello de tiempo

El sello de tiempo se considera una capacidad técnica diferenciada de la firma electrónica.

La necesidad, modalidad, proveedor, alcance y requisitos de validación a largo plazo deberán determinarse durante el diseño de la Fase 3.

Su inclusión no se considera una decisión técnica consolidada únicamente por estar contemplada en el roadmap.

---

# 8. Separación conceptual

PFPA-FIRMA deberá mantener separadas las siguientes capacidades:

**Autenticación**

Permite identificar y autenticar al usuario que interactúa con el sistema.

**Evidencia digital**

Permite conservar información que demuestra las características de una operación realizada sobre un documento o dentro del sistema.

**Firma electrónica**

Implica mecanismos específicos para vincular criptográficamente una firma con un documento y un firmante, conforme al modelo técnico y jurídico aplicable.

**Sello de tiempo**

Constituye un mecanismo diferenciado destinado a proporcionar evidencia temporal bajo las condiciones y garantías correspondientes.

**Verificación**

Permite comprobar posteriormente la integridad, autenticidad o estado de un documento o firma conforme a los mecanismos implementados.

Por tanto:

**Autenticación ≠ Evidencia ≠ Firma electrónica ≠ Sello de tiempo ≠ Verificación**

Esta separación constituye un principio de diseño del proyecto.

---

# 9. Evolución prevista

La evolución funcional se representa de la siguiente manera:

    FASE 1 — MVP
    Solicitudes de Servicios TICS DDT
            |
            | validación del modelo
            v
    FASE 2 — PILOTO
    Oficios institucionales DDT
            |
            | madurez operativa y técnica
            v
    FASE 3 — FIRMA ELECTRÓNICA
    PAdES + QR + Verificación

La transición entre fases estará condicionada por los resultados de las pruebas, los criterios de aceptación y las decisiones técnicas, operativas y jurídicas correspondientes.

---

# 10. Exclusiones generales

PFPA-FIRMA no se considera inicialmente:

- un gestor documental institucional completo;
- un sistema integral de control de gestión;
- una plataforma para todos los procesos administrativos de PROFEPA;
- un proveedor de identidad institucional;
- una autoridad certificadora;
- un servicio de certificación;
- un sustituto automático de los sistemas institucionales existentes;
- una solución de firma electrónica avanzada únicamente por generar evidencia, hash o códigos QR.

Cualquier ampliación significativa del alcance deberá documentarse y evaluarse antes de incorporarse al proyecto.

---

# 11. Principios de evolución

El proyecto deberá observar los siguientes principios:

1. Desarrollo incremental.
2. Seguridad desde el diseño.
3. Trazabilidad de las operaciones.
4. Integridad documental.
5. Separación entre autenticación, evidencia, firma, sello de tiempo y verificación.
6. Documentación de las decisiones relevantes.
7. Versionamiento mediante Git.
8. Reproducibilidad técnica.
9. No incorporación anticipada de capacidades fuera del alcance de la fase.
10. Conservación del historial de decisiones.
11. Evaluación técnica, operativa y jurídica de las capacidades que correspondan.
12. Reutilización controlada de componentes entre fases.

---

# 12. Criterio de control del alcance

Una funcionalidad no deberá considerarse parte de una fase únicamente porque resulte técnicamente posible implementarla.

Para incorporarla deberá existir:

- necesidad funcional;
- justificación;
- análisis de impacto;
- definición de requisitos;
- evaluación de seguridad;
- evaluación de arquitectura;
- y, cuando corresponda, evaluación jurídica y operativa.

Las modificaciones relevantes del alcance deberán quedar documentadas y registradas en Git.

---

# 13. Estado del documento

Este documento constituye la definición inicial de visión y alcance del proyecto.

Su contenido deberá revisarse antes de declararse aprobado.

Las modificaciones posteriores deberán conservarse mediante el historial de versiones de Git.
