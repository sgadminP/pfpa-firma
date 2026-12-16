# PFPA-FIRMA — Arquitectura del Sistema

**Estado:** En revisión  
**Versión:** 1.0  
**Proyecto:** PFPA-FIRMA

---

# 1. Propósito

Este documento define la arquitectura lógica, funcional y técnica de PFPA-FIRMA para la Fase 1 — MVP, estableciendo las principales responsabilidades, componentes, flujos, relaciones y criterios de evolución del sistema.

La arquitectura deberá permitir implementar el MVP sin introducir dependencias o complejidades innecesarias y, al mismo tiempo, conservar puntos de extensión suficientes para soportar la Fase 2 — Piloto y la Fase 3 — Firma electrónica.

PFPA-FIRMA deberá concebirse como un sistema de procesamiento, generación de evidencia y trazabilidad documental.

El MVP no constituye un sistema de firma electrónica criptográfica PAdES.

---

# 2. Principios arquitectónicos

La arquitectura se fundamenta en los siguientes principios:

1. Separación de responsabilidades.
2. Mínimo privilegio.
3. Seguridad desde el diseño.
4. Integridad documental verificable.
5. Trazabilidad de las operaciones.
6. Conservación diferenciada del documento original y del documento procesado.
7. Separación entre identidad, evidencia y firma electrónica.
8. Desacoplamiento del proveedor de identidad.
9. Configuración externa de parámetros operativos.
10. Extensibilidad sin rediseño estructural.
11. Minimización de dependencias.
12. Reproducibilidad del despliegue.
13. Protección de la información en tránsito y en reposo.
14. Evolución incremental.

---

# 3. Alcance arquitectónico del MVP

La arquitectura del MVP contempla:

- autenticación mediante identidad institucional;
- carga de documentos PDF previamente generados por el usuario;
- validación técnica del archivo;
- análisis antimalware;
- extracción y conservación de metadatos;
- generación de folio;
- cálculo de SHA-256 del documento original;
- generación de evidencia documental;
- generación del documento procesado;
- cálculo de SHA-256 del documento procesado;
- conservación del documento original;
- conservación del documento procesado;
- entrega del documento procesado al usuario;
- conservación de una copia institucional;
- registro de trazabilidad;
- consulta de operaciones;
- reportería básica;
- respaldo y recuperación;
- almacenamiento preparado para evolución hacia archivo histórico.

El MVP no contempla:

- firma criptográfica PAdES;
- certificados digitales para firma;
- infraestructura de autoridad certificadora;
- QR de verificación como mecanismo de validación de firma;
- sello de tiempo;
- validación criptográfica de firmas PAdES;
- firma equivalente a la e.firma del SAT;
- desarrollo de un proveedor de identidad propio;
- modificación automática del contenido del PDF para reducir su tamaño.

---

# 4. Arquitectura lógica

La arquitectura lógica se organiza en las siguientes capas:

1. Capa de presentación.
2. Capa de autenticación y sesión.
3. Capa de aplicación.
4. Capa de procesamiento documental.
5. Capa de evidencia y trazabilidad.
6. Capa de persistencia.
7. Capa de almacenamiento documental.

La separación es lógica y no implica que cada capa deba ejecutarse inicialmente en un servidor independiente.

El MVP deberá mantener separadas las responsabilidades aunque inicialmente varios componentes residan en una misma máquina virtual.

## 4.1 Capa de presentación

Responsable de proporcionar la interfaz mediante la cual el usuario:

- se autentica;
- carga un documento;
- consulta el estado de una operación;
- obtiene el documento procesado;
- consulta sus operaciones autorizadas.

La interfaz no deberá acceder directamente a la base de datos ni al almacenamiento documental.

## 4.2 Capa de autenticación y sesión

Responsable de establecer y mantener la identidad autenticada del usuario.

El MVP utilizará la identidad institucional disponible mediante Directorio Activo (DA).

La aplicación deberá recibir una identidad autenticada y asociarla con la operación documental correspondiente.

La lógica documental no deberá depender directamente de la implementación específica del proveedor de identidad.

## 4.3 Capa de aplicación

Concentrará la lógica de negocio de PFPA-FIRMA.

Como mínimo deberá gestionar:

- operaciones;
- usuarios;
- folios;
- documentos;
- estados;
- permisos;
- consultas;
- reportería;
- coordinación del procesamiento.

## 4.4 Capa de procesamiento documental

Será responsable de trabajar sobre el PDF recibido después de que haya superado las validaciones de seguridad.

Deberá:

- identificar el documento;
- calcular su SHA-256;
- obtener los metadatos necesarios;
- generar el documento procesado;
- incorporar la evidencia visible definida para el MVP;
- calcular el SHA-256 del documento procesado.

El documento original nunca deberá ser sobrescrito.

## 4.5 Capa de evidencia y trazabilidad

Será responsable de generar y conservar la relación entre:

- usuario autenticado;
- operación;
- folio;
- documento original;
- hash del original;
- documento procesado;
- hash del procesado;
- fecha y hora;
- resultado de la operación.

La evidencia deberá poder reconstruirse a partir de la información registrada.

La generación de evidencia no constituye firma electrónica criptográfica.

## 4.6 Capa de persistencia

Será responsable de almacenar la información estructurada del sistema.

Comprenderá, como mínimo:

- usuarios;
- operaciones;
- folios;
- documentos;
- evidencias;
- eventos;
- referencias de almacenamiento;
- configuración necesaria para la operación.

La base de datos no deberá almacenar los PDF como sustituto del almacenamiento documental.

## 4.7 Capa de almacenamiento documental

Será responsable de conservar los archivos físicos.

Deberá distinguir lógicamente:

- documentos originales;
- documentos procesados;
- documentos históricos.

La ubicación física podrá cambiar conforme evolucione la infraestructura, siempre que la referencia almacenada en la base de datos permanezca válida.

La migración de un documento a almacenamiento histórico no deberá romper su relación con la operación, el folio, los hashes ni la evidencia.

# 5. Arquitectura de componentes

PFPA-FIRMA deberá separar lógicamente los componentes que participan en el procesamiento documental.

La separación deberá permitir sustituir o ampliar componentes sin modificar innecesariamente el núcleo de la aplicación.

## 5.1 Interfaz de usuario

Responsable de proporcionar las funciones disponibles para el usuario autenticado.

Como mínimo:

- autenticación;
- carga de documentos;
- consulta del estado de una operación;
- consulta de operaciones autorizadas;
- descarga del documento procesado.

La interfaz no deberá contener lógica crítica de integridad documental.

## 5.2 Servicio de identidad

Responsable de interactuar con el mecanismo institucional de autenticación.

En el MVP se utilizará el Directorio Activo institucional.

El servicio deberá proporcionar a la aplicación una identidad autenticada y los atributos necesarios para establecer la relación entre usuario y operación.

La aplicación deberá evitar almacenar contraseñas institucionales.

## 5.3 Servicio de recepción documental

Responsable de recibir los archivos enviados por el usuario.

Deberá:

- recibir el PDF;
- asignar una operación;
- registrar información inicial;
- colocar el archivo en una ubicación temporal o de cuarentena;
- impedir su procesamiento hasta completar las validaciones requeridas.

## 5.4 Servicio de validación y seguridad

Responsable de validar el archivo antes de su procesamiento.

Como mínimo deberá considerar:

- extensión;
- tipo MIME;
- estructura PDF;
- tamaño;
- número de páginas, cuando pueda determinarse;
- análisis antimalware.

Un archivo rechazado no deberá pasar al componente de procesamiento documental.

## 5.5 Servicio de procesamiento PDF

Responsable de procesar el documento validado.

Deberá:

- leer el PDF;
- obtener los metadatos necesarios;
- calcular el hash del original;
- generar el documento procesado;
- incorporar la huella visible;
- calcular el hash del procesado.

El procesamiento deberá ser determinista respecto de los datos de entrada y parámetros utilizados, en la medida técnicamente posible.

## 5.6 Servicio de evidencia

Responsable de generar y registrar la evidencia de la operación.

La evidencia deberá asociar:

- identidad;
- folio;
- documento original;
- hash original;
- documento procesado;
- hash procesado;
- fecha y hora;
- resultado.

## 5.7 Servicio de foliado

Responsable de generar folios únicos.

Para el MVP se utilizará el namespace:

DDT

y el formato:

DDT-AAAA-NNNNNN

El contador deberá reiniciarse al comenzar cada año.

El componente deberá diseñarse de manera que posteriormente pueda utilizar otros namespaces sin modificar la lógica fundamental de las operaciones documentales.

## 5.8 Servicio de persistencia

Responsable de interactuar con la base de datos.

Deberá mantener separada la información estructurada de los archivos documentales.

La aplicación no deberá construir consultas SQL directamente a partir de datos no confiables proporcionados por el usuario.

## 5.9 Servicio de almacenamiento documental

Responsable de conservar los archivos originales y procesados.

Deberá proporcionar mecanismos para:

- guardar;
- recuperar;
- identificar;
- verificar;
- trasladar;
- respaldar.

Los archivos deberán contar con referencias únicas dentro del sistema.

## 5.10 Servicio de reportería

Responsable de generar consultas e informes básicos.

La reportería deberá consultar principalmente información estructurada de la base de datos.

No deberá depender de recorrer o abrir masivamente los archivos PDF para obtener información que ya exista como metadato.

La reportería avanzada podrá evolucionar posteriormente.

## 5.11 Registro y observabilidad

Los componentes deberán generar eventos suficientes para reconstruir el flujo de una operación.

Los eventos deberán asociarse a un identificador de operación o correlación.

La información de diagnóstico no deberá sustituir los registros funcionales de evidencia.

---

# 6. Flujo de procesamiento documental

El flujo principal del MVP deberá seguir una secuencia controlada.

## 6.1 Inicio

El usuario se autentica mediante el mecanismo institucional.

El sistema establece la identidad de la sesión.

## 6.2 Recepción

El usuario selecciona un PDF previamente generado y requisitado.

El archivo se recibe en una ubicación temporal o de cuarentena.

En esta etapa todavía no se considera que el documento haya sido procesado.

## 6.3 Validación

El sistema verifica las características básicas del archivo.

Como mínimo:

- que corresponda a un PDF;
- que sea legible por el componente de procesamiento;
- que no exceda los límites configurados;
- que no presente una condición de seguridad que impida su procesamiento.

## 6.4 Análisis de seguridad

El archivo deberá someterse a análisis antimalware antes de ser procesado.

Si el análisis resulta negativo o no puede completarse de manera confiable, el documento no deberá continuar al procesamiento.

El evento deberá quedar registrado.

## 6.5 Identificación del documento

Una vez superadas las validaciones, el sistema calculará el SHA-256 del documento original.

El hash se asociará permanentemente con ese objeto documental.

## 6.6 Generación del folio

El sistema generará el folio correspondiente a la operación.

Para el MVP:

DDT-AAAA-NNNNNN

El folio deberá ser único dentro del namespace y año correspondiente.

## 6.7 Procesamiento

El sistema generará el documento procesado.

La huella visible deberá permitir relacionarlo con la operación y con la identidad autenticada.

El documento original permanecerá sin modificaciones.

## 6.8 Integridad del procesado

Una vez generado el documento procesado, se calculará su SHA-256.

El hash se almacenará independientemente del hash del documento original.

## 6.9 Conservación

El sistema conservará:

- documento original;
- documento procesado;
- metadatos;
- hashes;
- evidencia;
- eventos;
- referencias de almacenamiento.

## 6.10 Entrega

El usuario podrá obtener el documento procesado correspondiente a su operación.

La entrega no deberá modificar el objeto documental institucionalmente conservado.

## 6.11 Finalización

La operación se considerará completada únicamente cuando los elementos esenciales hayan sido registrados correctamente.

Una falla posterior a la generación del documento, pero anterior a la conservación completa de la evidencia, deberá producir un estado de error controlado y no una operación aparentemente exitosa.

# 7. Base de datos y persistencia

La base de datos almacenará información estructurada necesaria para operar PFPA-FIRMA y mantener la trazabilidad de las operaciones.

La base de datos no deberá utilizarse como repositorio principal de los archivos PDF.

## 7.1 Información mínima

La persistencia deberá contemplar, como mínimo:

- identidad del usuario;
- operación;
- folio;
- estado de la operación;
- documento original;
- hash SHA-256 del original;
- documento procesado;
- hash SHA-256 del procesado;
- metadatos;
- evidencia;
- eventos;
- referencias de almacenamiento;
- fechas y horas relevantes.

## 7.2 Identificación de documentos

Cada documento deberá contar con un identificador interno independiente del folio de la operación.

El identificador interno permitirá mantener la relación entre documentos y operaciones incluso cuando posteriormente se modifique la estrategia de foliado.

## 7.3 Separación entre metadatos y archivos

La base de datos conservará metadatos y referencias.

Los archivos PDF se conservarán en el almacenamiento documental definido para el sistema.

Esta separación permitirá trasladar documentos históricos a otro medio de almacenamiento sin modificar innecesariamente la estructura de la base de datos.

## 7.4 Integridad de los registros

Las relaciones entre operación, documento, hash y evidencia deberán conservarse mediante identificadores y restricciones de integridad de la base de datos.

Las operaciones incompletas deberán poder identificarse y no deberán presentarse como operaciones concluidas.

## 7.5 Cifrado de la base de datos

El MVP deberá proteger la información de la base de datos mediante controles de seguridad apropiados para el entorno de despliegue.

No se establece como requisito obligatorio que toda la base de datos utilice cifrado a nivel de motor.

Cuando la infraestructura permita cifrado de almacenamiento, deberá priorizarse esta medida.

Las credenciales de acceso a la base de datos deberán mantenerse fuera del código fuente y fuera del repositorio Git.

# 8. Almacenamiento documental

El almacenamiento documental deberá mantener una separación lógica entre los diferentes tipos de objetos.

## 8.1 Documento original

El archivo recibido del usuario deberá conservarse sin modificaciones.

El sistema deberá asociar al original:

- identificador documental;
- operación;
- folio;
- hash SHA-256;
- fecha y hora de recepción;
- referencia de almacenamiento.

## 8.2 Documento procesado

El documento generado por PFPA-FIRMA deberá conservarse como objeto independiente.

Deberá contar con:

- identificador documental;
- operación;
- folio;
- hash SHA-256;
- fecha y hora de generación;
- referencia de almacenamiento.

## 8.3 Almacenamiento histórico

La arquitectura deberá permitir trasladar documentos antiguos a un almacenamiento histórico sin perder su relación con:

- operación;
- folio;
- usuario;
- hashes;
- evidencia;
- metadatos.

La transferencia a almacenamiento histórico deberá registrarse.

## 8.4 Base de datos de gran tamaño

El crecimiento de la base de datos no deberá utilizarse como argumento para eliminar prematuramente información de trazabilidad.

La estrategia deberá priorizar:

- índices adecuados;
- consultas optimizadas;
- paginación;
- separación de cargas de reportería;
- mantenimiento periódico;
- archivado de información cuando sea necesario.

La antigüedad de los documentos no deberá implicar automáticamente la eliminación de sus registros de trazabilidad.

# 9. Infraestructura de despliegue

El MVP deberá diseñarse para ejecutarse inicialmente sobre una infraestructura sencilla y controlable.

No se establece como requisito que cada componente de PFPA-FIRMA se ejecute en un servidor físico independiente.

## 9.1 Máquina virtual

Una máquina virtual podrá alojar inicialmente los componentes de aplicación necesarios para el MVP, siempre que exista una separación lógica adecuada entre aplicación, base de datos y almacenamiento documental.

La arquitectura deberá permitir posteriormente separar componentes sin modificar el modelo funcional.

## 9.2 Contenedores

El uso de contenedores podrá adoptarse para facilitar:

- reproducibilidad;
- aislamiento lógico;
- despliegue;
- actualización;
- recuperación.

No deberá introducirse contenedorización únicamente por tendencia tecnológica.

La decisión deberá considerar la capacidad operativa disponible para administrar y respaldar el entorno.

## 9.3 Aislamiento de la base de datos

La base de datos deberá mantenerse fuera de la exposición directa de los usuarios.

Cuando la infraestructura disponible lo permita, deberá ubicarse en una red o segmento lógico separado del componente de presentación.

No se requiere para el MVP una infraestructura distribuida de alta complejidad.

## 9.4 Almacenamiento

El almacenamiento documental deberá disponer de capacidad suficiente para conservar originales y procesados.

Deberá contemplarse crecimiento progresivo.

La arquitectura deberá permitir incorporar posteriormente almacenamiento secundario o histórico.

# 10. Seguridad de infraestructura

La infraestructura deberá aplicar controles de seguridad proporcionales al riesgo del sistema.

Como mínimo:

- comunicaciones cifradas;
- control de acceso;
- mínimo privilegio;
- protección de credenciales;
- actualización del sistema operativo;
- actualización de dependencias;
- protección antimalware cuando corresponda;
- registros de eventos;
- respaldo;
- control de acceso al almacenamiento.

La administración del sistema deberá realizarse mediante mecanismos seguros y con cuentas individualizadas cuando la infraestructura institucional lo permita.

# 11. Seguridad del documento recibido

Los documentos proporcionados por los usuarios deberán considerarse contenido no confiable hasta completar las validaciones correspondientes.

El sistema deberá evitar que un PDF recibido pueda ejecutar contenido activo o comprometer directamente los componentes de procesamiento.

El procesamiento deberá realizarse mediante bibliotecas y herramientas de análisis PDF mantenidas y soportadas.

Los archivos deberán permanecer aislados de la infraestructura administrativa mientras se realiza la validación.

Los documentos rechazados deberán conservar únicamente la información necesaria para registrar el resultado de la operación y atender las necesidades de auditoría y seguridad.

# 12. Manejo de documentos de gran tamaño

El sistema deberá establecer límites configurables para el tamaño de los archivos recibidos.

Un archivo que exceda el límite deberá rechazarse de manera controlada.

El MVP no deberá modificar automáticamente el contenido, resolución o estructura de un documento para reducir su tamaño.

La reducción automática podría alterar el contenido documental, afectar su legibilidad o modificar características relevantes del documento original.

Si posteriormente se requiere una función de optimización o compresión, deberá implementarse como una capacidad explícita y separada del procesamiento documental.

En ningún caso la optimización deberá sobrescribir el documento original.

# 13. Reportería

El MVP deberá proporcionar capacidades básicas de consulta y generación de informes.

Como mínimo podrá contemplar:

- operaciones por periodo;
- operaciones por usuario;
- operaciones por estado;
- folios generados;
- documentos procesados;
- operaciones rechazadas;
- errores de procesamiento;
- resultados del análisis de seguridad.

La reportería avanzada podrá incorporarse en una fase posterior.

Los informes deberán utilizar principalmente datos estructurados de la base de datos.

No deberá ser necesario abrir todos los PDF almacenados para generar informes operativos básicos.

# 14. Evolución del proveedor de identidad

El MVP utilizará el Directorio Activo institucional como mecanismo de identidad.

La arquitectura deberá evitar que la lógica de negocio dependa directamente de características particulares de DA.

La autenticación deberá exponerse internamente mediante una abstracción de identidad.

Esto permitirá que, en una evolución futura, el sistema pueda integrarse con otro proveedor de identidad sin modificar sustancialmente la lógica documental.

El desarrollo de un servicio de autenticación propio no forma parte del MVP ni constituye un objetivo inmediato de la Fase 3.

Una eventual sustitución de DA deberá evaluarse posteriormente con criterios institucionales de seguridad, interoperabilidad, operación y gobernanza.

# 15. Preparación para PAdES y verificación

La arquitectura deberá permitir incorporar posteriormente capacidades de firma electrónica criptográfica sobre PDF sin convertir el MVP en un sistema de firma electrónica.

La evolución prevista deberá permitir agregar, en una fase posterior:

- firma PAdES;
- certificados;
- gestión de confianza;
- sello de tiempo cuando corresponda;
- validación criptográfica;
- mecanismo de verificación;
- QR asociado al mecanismo de verificación.

El QR no constituye una firma electrónica.

La huella SHA-256 generada durante el MVP tampoco constituye una firma electrónica.

La Fase 3 no pretende reproducir ni sustituir el modelo de firma electrónica del SAT.

Su objetivo será evolucionar PFPA-FIRMA hacia firma criptográfica PAdES y verificación documental, manteniendo la trazabilidad y evidencia desarrolladas durante las fases anteriores.

# 16. Estados y consistencia de las operaciones

Cada operación deberá mantener un estado que permita determinar inequívocamente si fue recibida, validada, procesada, conservada o rechazada.

Como mínimo deberán contemplarse estados equivalentes a:

- RECIBIDA.
- EN_VALIDACION.
- RECHAZADA.
- VALIDADA.
- EN_PROCESAMIENTO.
- PROCESADA.
- CONSERVADA.
- COMPLETADA.
- ERROR.

La nomenclatura definitiva podrá ajustarse durante el diseño funcional y del modelo de datos.

Una operación no deberá marcarse como COMPLETADA mientras no se hayan conservado correctamente los elementos documentales y de evidencia requeridos.

## 16.1 Fallos durante el procesamiento

Si ocurre un error durante el procesamiento, el sistema deberá conservar la información necesaria para identificar:

- operación;
- usuario;
- folio, si ya fue generado;
- etapa en la que ocurrió el error;
- fecha y hora;
- resultado;
- información técnica necesaria para diagnóstico.

Un error no deberá provocar que el sistema presente al usuario una operación como exitosa cuando la conservación de la evidencia haya fallado.

## 16.2 Reintentos

Los componentes que puedan fallar temporalmente deberán permitir reintentos controlados cuando técnicamente corresponda.

Un reintento no deberá generar accidentalmente múltiples operaciones documentales para una misma solicitud.

La generación del folio deberá estar protegida contra duplicidades.

# 17. Concurrencia y unicidad

PFPA-FIRMA deberá soportar múltiples usuarios realizando operaciones simultáneamente.

La concurrencia deberá controlarse especialmente en:

- generación de folios;
- creación de operaciones;
- conservación de documentos;
- actualización de estados.

## 17.1 Folios

La generación del folio deberá ser transaccional.

No deberán generarse dos operaciones con el mismo folio dentro del mismo namespace y año.

El mecanismo de generación deberá permanecer correcto incluso cuando dos o más usuarios soliciten un folio simultáneamente.

## 17.2 Idempotencia

Las operaciones críticas deberán diseñarse para evitar duplicación accidental cuando una solicitud sea repetida como consecuencia de un error de comunicación o reintento.

La estrategia concreta de idempotencia se definirá durante el diseño de la aplicación y del modelo de datos.

# 18. Respaldo y recuperación

PFPA-FIRMA deberá contar con mecanismos de respaldo que permitan recuperar tanto la información estructurada como los documentos conservados.

El respaldo deberá considerar como mínimo:

- base de datos;
- documentos originales;
- documentos procesados;
- configuraciones necesarias;
- información requerida para reconstruir las relaciones documentales.

## 18.1 Consistencia

Los respaldos deberán permitir reconstruir una relación coherente entre:

- operación;
- folio;
- usuario;
- documento original;
- hash original;
- documento procesado;
- hash procesado;
- evidencia;
- referencias de almacenamiento.

No será suficiente respaldar únicamente la base de datos si los documentos permanecen fuera de ella.

## 18.2 Recuperación

La estrategia deberá contemplar procedimientos para restaurar PFPA-FIRMA después de una pérdida o corrupción de infraestructura.

Los procedimientos de recuperación deberán probarse periódicamente en función de la criticidad y del entorno institucional.

# 19. Auditoría técnica

PFPA-FIRMA deberá registrar eventos técnicos relevantes para permitir investigar incidentes, errores y operaciones.

Los registros deberán permitir, cuando corresponda, determinar:

- quién realizó la operación;
- qué operación fue ejecutada;
- qué documento estuvo involucrado;
- cuándo ocurrió;
- qué componente participó;
- cuál fue el resultado.

Los registros técnicos no deberán contener contraseñas ni secretos.

# 20. Administración

Las funciones administrativas deberán estar separadas de las funciones ordinarias del usuario.

El sistema deberá aplicar controles de acceso de acuerdo con las responsabilidades asignadas.

Las operaciones administrativas relevantes deberán quedar registradas.

La administración no deberá permitir modificar silenciosamente los elementos fundamentales de una evidencia documental.

Cuando una corrección administrativa sea necesaria, deberá conservarse el registro correspondiente.

# 21. Configuración

Los parámetros operativos deberán mantenerse fuera del código fuente cuando su modificación no requiera recompilar la aplicación.

Como mínimo deberán poder configurarse de forma controlada:

- tamaño máximo de archivo;
- límites operativos;
- rutas o referencias de almacenamiento;
- parámetros de conexión;
- configuración del análisis antimalware;
- parámetros de reportería;
- configuración del foliado.

Los secretos deberán mantenerse mediante mecanismos específicos de gestión de secretos o variables protegidas del entorno.

# 22. Evolución del almacenamiento

La arquitectura deberá permitir incrementar la capacidad de almacenamiento sin modificar el modelo funcional del sistema.

El crecimiento deberá poder gestionarse mediante:

- ampliación del almacenamiento;
- incorporación de almacenamiento secundario;
- almacenamiento histórico;
- políticas de ciclo de vida;
- migración controlada.

La eliminación física de documentos no deberá utilizarse como mecanismo ordinario para resolver problemas de capacidad.

Cualquier política de depuración deberá estar respaldada por criterios institucionales de conservación, retención y trazabilidad.

# 23. Principios de evolución

La arquitectura del MVP deberá evitar decisiones que bloqueen las fases posteriores.

La evolución deberá realizarse preferentemente mediante incorporación de componentes o servicios, evitando modificaciones destructivas del modelo existente.

Como mínimo deberán conservarse puntos de extensión para:

- nuevos tipos de documentos;
- nuevos namespaces de foliado;
- nuevos procesos institucionales;
- nuevos sistemas consumidores;
- nuevos proveedores de identidad;
- firma PAdES;
- mecanismos de verificación;
- almacenamiento histórico;
- reportería avanzada.

La incorporación de estas capacidades no forma parte del MVP.

# 24. Límites de complejidad del MVP

El MVP deberá priorizar simplicidad operativa y trazabilidad sobre distribución innecesaria de componentes.

No deberá adoptarse, sin una justificación documentada:

- arquitectura de microservicios;
- múltiples bases de datos;
- infraestructura distribuida;
- alta disponibilidad compleja;
- orquestadores de contenedores;
- colas de mensajería;
- almacenamiento distribuido;
- servicios externos especializados.

Estas tecnologías podrán incorporarse posteriormente cuando exista una necesidad técnica, operativa o de escala que justifique su utilización.

La arquitectura deberá permitir evolucionar hacia ellas sin convertirlas en requisitos obligatorios desde la primera versión.

# 25. Criterio arquitectónico rector

PFPA-FIRMA deberá conservar una relación equilibrada entre seguridad, integridad, trazabilidad, simplicidad operativa y capacidad de evolución.

El MVP deberá resolver correctamente el problema documental para el que fue concebido antes de incorporar capacidades propias de etapas posteriores.

La arquitectura deberá permitir demostrar de manera verificable:

1. quién procesó el documento;
2. qué documento recibió el sistema;
3. cuál era su huella SHA-256;
4. qué operación se ejecutó;
5. qué folio fue asignado;
6. qué documento procesado fue generado;
7. cuál es la huella SHA-256 del procesado;
8. qué evidencia quedó registrada;
9. dónde se conservan los objetos documentales;
10. cuándo ocurrió cada evento relevante.

La capacidad de responder estas preguntas constituye el criterio fundamental de trazabilidad del MVP.
