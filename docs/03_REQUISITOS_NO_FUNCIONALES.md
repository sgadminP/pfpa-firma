# PFPA-FIRMA — Requisitos No Funcionales

**Estado:** En revisión  
**Versión:** 1.0  
**Proyecto:** PFPA-FIRMA

---

# 1. Propósito

Este documento define los requisitos no funcionales que deberán observarse durante el diseño, desarrollo, despliegue, operación y evolución de PFPA-FIRMA.

Los requisitos no funcionales establecen las condiciones de calidad, seguridad, integridad, rendimiento, disponibilidad, trazabilidad, mantenibilidad y operación que deberá cumplir el sistema.

Estos requisitos complementan los requisitos funcionales definidos en:

`02_REQUISITOS_FUNCIONALES.md`

Los valores cuantitativos que requieran medición, pruebas de carga, definición institucional o decisión de arquitectura deberán establecerse antes de declarar aprobado el requisito correspondiente.

---

# 2. Alcance

Los requisitos de este documento aplican inicialmente a la Fase 1 — MVP.

Su diseño deberá evitar dependencias innecesarias que impidan la evolución hacia:

- Fase 2 — Piloto.
- Fase 3 — Firma electrónica.
- futuros procesos, áreas, aplicaciones o sistemas que puedan utilizar los mecanismos de identificación, foliado, evidencia, integridad y trazabilidad desarrollados por PFPA-FIRMA.

La preparación para evolución futura no deberá implicar la implementación anticipada de funcionalidades fuera del alcance del MVP.

---

# 3. Seguridad

## RNF-001 — Principio de mínimo privilegio

PFPA-FIRMA deberá aplicar el principio de mínimo privilegio para usuarios, procesos, servicios, componentes de aplicación y mecanismos de almacenamiento.

Cada componente deberá disponer únicamente de los permisos necesarios para ejecutar sus funciones.

---

## RNF-002 — Separación de funciones

El sistema deberá permitir distinguir las funciones de:

- procesamiento documental;
- consulta;
- administración;
- operación técnica.

Los permisos específicos deberán definirse de acuerdo con el modelo de identidad y autorización.

---

## RNF-003 — Protección de credenciales

PFPA-FIRMA no deberá almacenar contraseñas institucionales del usuario cuando la autenticación se realice mediante la infraestructura institucional de identidad.

Las credenciales utilizadas para integración con servicios institucionales deberán gestionarse mediante mecanismos seguros y no deberán almacenarse directamente en el código fuente.

---

## RNF-004 — Protección de información sensible

El sistema deberá evitar la exposición innecesaria de información personal, documental o técnica en:

- mensajes de error;
- registros de aplicación;
- archivos temporales;
- interfaces;
- mecanismos de diagnóstico.

---

## RNF-005 — Seguridad de archivos recibidos

Los archivos PDF proporcionados por usuarios deberán tratarse como entradas no confiables.

El sistema deberá aplicar controles para evitar que un documento recibido comprometa:

- la aplicación;
- el sistema operativo;
- otros documentos;
- la base de datos;
- el almacenamiento;
- otros usuarios.

Los controles técnicos concretos deberán definirse en la arquitectura y documentación de seguridad.

---

# 4. Identidad y autenticación

## RNF-006 — Identidad institucional

La autenticación del MVP deberá utilizar la identidad institucional definida para el proyecto.

El mecanismo concreto de integración con Directorio Activo deberá documentarse antes del despliegue operativo.

---

## RNF-007 — Asociación inequívoca de identidad

La identidad utilizada para autenticación deberá poder asociarse de forma inequívoca con la operación documental realizada.

La identidad registrada deberá mantenerse vinculada con la evidencia correspondiente.

---

## RNF-008 — Sesión segura

Las sesiones autenticadas deberán protegerse contra acceso no autorizado.

Deberán establecerse controles para:

- expiración de sesión;
- cierre de sesión;
- protección contra reutilización indebida de sesiones;
- protección de identificadores de sesión;
- controles de acceso posteriores a la autenticación.

Los valores concretos deberán establecerse en el diseño de seguridad.

---

# 5. Integridad documental

## RNF-009 — Integridad del documento original

El PDF original recibido deberá conservarse sin modificaciones.

Una vez calculada su huella SHA-256, cualquier modificación posterior deberá poder detectarse mediante la comparación con la huella registrada.

---

## RNF-010 — Integridad del documento procesado

El PDF procesado deberá conservarse de manera que cualquier modificación posterior pueda detectarse mediante la huella SHA-256 registrada para dicho documento.

---

## RNF-011 — Separación de hashes

El sistema deberá conservar de forma diferenciada:

- `hash_original`;
- `hash_procesado`.

No deberán tratarse como equivalentes.

El hash del documento original deberá corresponder a los bytes del PDF recibido antes de incorporar la evidencia visible.

El hash del documento procesado deberá corresponder a los bytes del PDF resultante después de incorporar la evidencia visible.

---

## RNF-012 — Algoritmo de integridad

El algoritmo utilizado para las huellas de integridad del MVP será SHA-256.

La implementación deberá utilizar una biblioteca criptográfica confiable y evitar implementaciones criptográficas propias.

---

# 6. Conservación documental

## RNF-013 — Conservación de original y procesado

El sistema deberá conservar de forma independiente:

1. el PDF original;
2. el PDF procesado.

Ambos deberán permanecer relacionados con la misma operación y folio.

---

## RNF-014 — Inmutabilidad lógica

Una vez completado el procesamiento, el documento original y el documento procesado no deberán modificarse como parte de una operación ordinaria.

Las modificaciones administrativas excepcionales, si fueran necesarias, deberán estar restringidas, registradas y justificadas.

---

## RNF-015 — Identificación independiente de archivos

La ubicación física del archivo no deberá constituir el identificador principal del documento.

El sistema deberá mantener referencias lógicas que permitan localizar los documentos correspondientes a una operación.

---

## RNF-016 — Consistencia entre metadatos y archivos

La información registrada en la base de datos y los archivos documentales deberán conservar una relación consistente.

No deberá considerarse exitosa una operación si el sistema registra la operación como completada pero no puede garantizar la conservación del documento requerido.

---

# 7. Evidencia y trazabilidad

## RNF-017 — Trazabilidad de operación

Cada operación deberá poder reconstruirse a partir de la información registrada por el sistema.

Como mínimo deberá ser posible relacionar:

- usuario;
- operación;
- folio;
- documento original;
- hash original;
- documento procesado;
- hash procesado;
- fecha y hora;
- eventos;
- resultado.

---

## RNF-018 — Integridad de la evidencia

La evidencia registrada deberá estar protegida contra modificación no autorizada.

Los mecanismos concretos de protección deberán definirse durante el diseño de seguridad.

---

## RNF-019 — Registro cronológico

Los eventos relevantes deberán conservar información temporal suficiente para reconstruir el orden de las operaciones.

---

## RNF-020 — Identificación de eventos

Los registros deberán permitir distinguir, como mínimo, entre:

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

---

# 8. Rendimiento

## RNF-021 — Tiempo de procesamiento

El sistema deberá procesar los documentos dentro de tiempos compatibles con la operación prevista para el MVP.

El tiempo objetivo deberá determinarse mediante pruebas controladas considerando como mínimo:

- tamaño del PDF;
- número de páginas;
- complejidad del documento;
- capacidad de procesamiento;
- concurrencia.

El valor objetivo definitivo deberá establecerse después de las pruebas de rendimiento.

---

## RNF-022 — Capacidad de procesamiento concurrente

El sistema deberá soportar operaciones concurrentes sin:

- duplicar folios;
- perder documentos;
- asociar documentos con usuarios incorrectos;
- generar evidencia inconsistente;
- corromper registros;
- sobrescribir archivos de otra operación.

La capacidad objetivo de concurrencia deberá determinarse mediante pruebas de carga.

---

## RNF-023 — Generación transaccional del folio

La generación del folio deberá ser segura ante operaciones concurrentes.

El mecanismo utilizado deberá impedir la asignación del mismo folio a dos operaciones.

---

# 9. Capacidad y límites

## RNF-024 — Tamaño máximo de archivo

El sistema deberá establecer un tamaño máximo permitido para los PDF recibidos.

El valor deberá definirse antes de la liberación del MVP mediante análisis de:

- capacidad de infraestructura;
- almacenamiento;
- memoria;
- procesamiento;
- red;
- necesidades operativas.

El límite deberá ser configurable sin modificar el código principal de procesamiento.

---

## RNF-025 — Número de páginas

El sistema no deberá imponer un número fijo de páginas únicamente por conveniencia de interfaz.

La capacidad real deberá estar limitada por los recursos técnicos establecidos para el MVP.

Si se establece un límite operativo de páginas, deberá estar documentado y justificado técnicamente.

---

## RNF-026 — Capacidad de almacenamiento

La capacidad de almacenamiento deberá dimensionarse considerando que cada operación puede generar al menos:

- un PDF original;
- un PDF procesado;
- metadatos;
- evidencia;
- registros operativos.

El dimensionamiento deberá considerar crecimiento, respaldos y retención.

---

# 10. Almacenamiento

## RNF-027 — Separación lógica del almacenamiento

El almacenamiento documental deberá mantenerse conceptualmente separado de la información estructurada de la base de datos.

La implementación concreta podrá utilizar almacenamiento local, volumen dedicado, almacenamiento institucional u otra solución compatible con la arquitectura aprobada.

---

## RNF-028 — Referencia documental

La base de datos deberá conservar referencias controladas hacia los documentos almacenados.

La referencia deberá permitir distinguir como mínimo:

- documento original;
- documento procesado.

---

## RNF-029 — Ausencia de documentos huérfanos

El diseño deberá establecer mecanismos para detectar y gestionar situaciones en las que:

- exista un registro sin documento;
- exista un documento sin registro;
- exista un documento cuyo hash no corresponda al registrado.

---

# 11. Disponibilidad

## RNF-030 — Disponibilidad del MVP

La disponibilidad objetivo del MVP deberá establecerse de acuerdo con el ambiente de despliegue y la criticidad operativa definida.

No se establecerá inicialmente un porcentaje de disponibilidad arbitrario sin considerar:

- infraestructura;
- mantenimiento;
- respaldo;
- recuperación;
- dependencia de servicios institucionales.

El objetivo definitivo deberá documentarse antes de la puesta en operación institucional.

---

## RNF-031 — Degradación controlada

Cuando un servicio dependiente no esté disponible, el sistema deberá evitar generar operaciones aparentemente exitosas que carezcan de evidencia o documentos completos.

---

# 12. Continuidad y recuperación

## RNF-032 — Respaldo

Los elementos necesarios para reconstruir una operación deberán formar parte de una estrategia de respaldo.

Como mínimo deberán considerarse:

- base de datos;
- documentos originales;
- documentos procesados;
- evidencia;
- configuración necesaria para recuperación.

---

## RNF-033 — Restauración coherente

La restauración deberá permitir recuperar de manera coherente:

- registros;
- folios;
- documentos;
- hashes;
- evidencia.

No deberá considerarse suficiente restaurar solamente la base de datos si los documentos correspondientes no pueden recuperarse.

---

## RNF-034 — Prueba de recuperación

La estrategia de respaldo deberá someterse a pruebas de restauración antes de considerar el sistema preparado para operación institucional.

---

# 13. Registro y observabilidad

## RNF-035 — Registro de eventos técnicos

La aplicación deberá generar registros técnicos suficientes para diagnosticar errores y problemas operativos.

Los registros no deberán contener contraseñas, secretos, tokens ni información sensible innecesaria.

---

## RNF-036 — Correlación de eventos

Los eventos técnicos deberán poder relacionarse con una operación cuando exista un identificador disponible.

El folio y/o identificador interno de operación deberá utilizarse para facilitar la correlación.

---

## RNF-037 — Manejo de errores

Los errores deberán registrarse de manera que permitan determinar:

- operación afectada;
- componente involucrado;
- momento;
- tipo de error;
- resultado.

Los mensajes mostrados al usuario deberán evitar revelar información técnica innecesaria.

---

# 14. Mantenibilidad

## RNF-038 — Separación de responsabilidades

El código deberá mantener separación razonable entre:

- autenticación;
- lógica de negocio;
- procesamiento PDF;
- generación de evidencia;
- foliado;
- persistencia;
- almacenamiento;
- presentación.

La implementación concreta podrá evolucionar conforme madure la arquitectura.

---

## RNF-039 — Configuración externa

Los valores configurables deberán mantenerse fuera del código cuando corresponda.

Como mínimo deberán considerarse:

- configuración de entorno;
- ubicación de almacenamiento;
- límites de archivos;
- parámetros de conexión;
- configuración de servicios institucionales.

Las credenciales y secretos nunca deberán incorporarse al repositorio Git.

---

## RNF-040 — Dependencias controladas

Las dependencias externas utilizadas por PFPA-FIRMA deberán mantenerse identificadas y versionadas.

La evolución de dependencias deberá realizarse de manera controlada.

---

# 15. Compatibilidad

## RNF-041 — Compatibilidad con PDF

El sistema deberá procesar documentos PDF utilizando una biblioteca de procesamiento PDF mantenida y compatible con el entorno tecnológico aprobado.

El procesamiento no deberá depender de una implementación propietaria innecesaria.

---

## RNF-042 — Conservación del contenido documental

La generación del PDF procesado deberá procurar conservar:

- contenido;
- número de páginas;
- orientación;
- elementos gráficos;
- texto;
- estructura documental relevante.

Las limitaciones conocidas de la biblioteca de procesamiento utilizada deberán documentarse y probarse.

---

# 16. Privacidad y minimización

## RNF-043 — Minimización de datos

El sistema deberá conservar únicamente los datos personales y atributos de identidad necesarios para:

- autenticación;
- operación;
- evidencia;
- trazabilidad;
- administración.

---

## RNF-044 — Protección de documentos

El acceso a los documentos originales y procesados deberá estar sujeto a controles de autorización.

La existencia de un folio no deberá otorgar por sí misma acceso al documento.

---

## RNF-045 — Retención

La conservación de documentos originales, procesados, evidencia y registros deberá estar sujeta a reglas de retención definidas institucionalmente.

El MVP no deberá asumir conservación indefinida.

---

# 17. Escalabilidad y evolución

## RNF-046 — Evolución documental

El sistema deberá permitir que el mecanismo de procesamiento documental pueda utilizarse posteriormente con otros tipos de documentos sin modificar fundamentalmente el núcleo de:

- recepción;
- identificación;
- foliado;
- integridad;
- evidencia;
- trazabilidad;
- conservación.

---

## RNF-047 — Extensibilidad del foliado

El mecanismo de foliado deberá permitir futuros namespaces independientes por año sin requerir una implementación completamente nueva.

El MVP utilizará exclusivamente el namespace `DDT`.

---

## RNF-048 — Evolución hacia firma electrónica

La arquitectura deberá permitir incorporar posteriormente mecanismos de firma electrónica PAdES sin considerar la evidencia digital del MVP como sustituto de la firma criptográfica.

La incorporación de PAdES, certificados, custodia de claves, sello de tiempo, validación a largo plazo y mecanismos de confianza deberá realizarse mediante diseño específico de Fase 3.

---

## RNF-049 — Evolución hacia verificación

La arquitectura deberá permitir incorporar posteriormente mecanismos de verificación documental.

El QR será considerado un mecanismo de acceso a la verificación en Fase 3 y no deberá implementarse como parte del MVP.

---

# 18. Portabilidad y despliegue

## RNF-050 — Configuración por ambiente

La aplicación deberá permitir separar la configuración de:

- desarrollo;
- pruebas;
- producción.

Las configuraciones específicas de cada ambiente no deberán incorporarse directamente al código fuente.

---

## RNF-051 — Reproducibilidad del entorno

El proyecto deberá mantener identificadas las dependencias necesarias para reproducir el entorno de ejecución.

Las instrucciones de instalación y despliegue deberán documentarse en el repositorio.

---

# 19. Seguridad del repositorio

## RNF-052 — Protección del código fuente

El código fuente y documentación del proyecto deberán mantenerse bajo control de versiones.

Los cambios deberán registrarse mediante Git.

---

## RNF-053 — Exclusión de secretos

El repositorio no deberá contener:

- contraseñas;
- claves privadas;
- tokens;
- secretos de aplicaciones;
- archivos `.env` con información sensible;
- credenciales institucionales.

---

## RNF-054 — Trazabilidad de cambios

Los cambios relevantes de código, configuración y documentación deberán quedar registrados en el historial Git.

---

# 20. Criterios de aceptación no funcional

Los requisitos no funcionales deberán considerarse cumplidos únicamente cuando exista evidencia suficiente para demostrar su cumplimiento.

La evidencia podrá incluir:

- pruebas funcionales;
- pruebas de seguridad;
- pruebas de integridad;
- pruebas de concurrencia;
- pruebas de rendimiento;
- pruebas de recuperación;
- inspección de configuración;
- revisión de código;
- resultados de herramientas técnicas.

Los valores cuantitativos que actualmente se encuentren pendientes deberán definirse antes de declarar aprobado el MVP.

---

# 21. Requisitos cuantitativos pendientes de determinación

Antes de la liberación del MVP deberán establecerse y documentarse, como mínimo:

- tamaño máximo permitido de PDF;
- capacidad máxima de almacenamiento inicial;
- crecimiento esperado;
- concurrencia objetivo;
- tiempo objetivo de procesamiento;
- disponibilidad objetivo;
- RPO;
- RTO;
- frecuencia de respaldo;
- periodo de retención;
- capacidad de recuperación.

Los valores deberán estar sustentados mediante análisis técnico, pruebas o requerimientos institucionales.

---

# 22. Estado del documento

Este documento constituye la definición inicial de requisitos no funcionales del MVP.

Su contenido deberá revisarse antes de declararse aprobado.

Los requisitos cuantitativos pendientes deberán completarse antes de la puesta en operación institucional.

Las modificaciones posteriores deberán conservar la trazabilidad correspondiente mediante Git y, cuando proceda, mediante ADR.
