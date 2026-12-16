# PFPA-FIRMA — Seguridad

**Estado:** En revisión
**Versión:** 0.1
**Proyecto:** PFPA-FIRMA

---

# 1. Propósito

Este documento establece los principios, controles y requisitos de seguridad aplicables a PFPA-FIRMA durante la Fase 1 — MVP.

La seguridad deberá considerarse desde la recepción del documento hasta su conservación, consulta y eventual recuperación.

Los controles definidos en este documento deberán ser compatibles con la arquitectura, el modelo de datos, los flujos operativos y las decisiones arquitectónicas vigentes.

PFPA-FIRMA deberá considerar como no confiable cualquier documento proporcionado por un usuario hasta que haya superado las validaciones correspondientes.

---

# 2. Principios de seguridad

La seguridad del MVP se fundamentará en:

1. mínimo privilegio;
2. separación de responsabilidades;
3. defensa en profundidad;
4. seguridad desde el diseño;
5. autenticación institucional;
6. autorización explícita;
7. protección de credenciales y secretos;
8. separación entre contenido recibido y procesamiento;
9. integridad documental verificable;
10. trazabilidad;
11. protección de información en tránsito y en reposo;
12. actualización y mantenimiento de componentes;
13. registro de eventos relevantes;
14. recuperación ante fallos;
15. reducción de superficie de ataque.

La incorporación de controles deberá ser proporcional al riesgo y a la capacidad operativa real de la infraestructura.

---

# 3. Alcance de seguridad del MVP

Los controles de seguridad del MVP deberán cubrir como mínimo:

- autenticación;
- autorización;
- gestión de sesiones;
- recepción de archivos;
- validación documental;
- análisis antimalware;
- aislamiento del procesamiento;
- protección de la aplicación;
- protección de la base de datos;
- protección del almacenamiento documental;
- protección de secretos;
- comunicaciones cifradas;
- registro de eventos;
- auditoría técnica;
- respaldo;
- recuperación;
- control administrativo.

La firma electrónica criptográfica PAdES, la gestión de certificados, la custodia de claves y el sello de tiempo especializado quedan fuera del alcance de seguridad funcional del MVP y deberán definirse durante la Fase 3.

---

# 4. Modelo de amenazas

PFPA-FIRMA deberá considerar, como mínimo, las siguientes categorías de amenaza:

- acceso no autorizado;
- suplantación de identidad;
- abuso de privilegios;
- manipulación de documentos;
- carga de archivos maliciosos;
- explotación de vulnerabilidades de procesamiento PDF;
- inyección contra componentes de aplicación;
- acceso indebido a la base de datos;
- exposición de archivos documentales;
- pérdida o corrupción de información;
- eliminación accidental o maliciosa;
- modificación no autorizada de evidencia;
- repetición de solicitudes;
- generación de operaciones duplicadas;
- exposición de credenciales o secretos;
- compromiso de componentes de terceros.

El modelo de amenazas deberá evolucionar conforme se conozca la implementación definitiva.

---

# 5. Identidad

El MVP utilizará el mecanismo institucional de identidad definido para PFPA-FIRMA.

La arquitectura actual contempla el Directorio Activo institucional como proveedor inicial de identidad.

PFPA-FIRMA no deberá almacenar contraseñas institucionales.

La identidad autenticada deberá asociarse con la operación documental correspondiente.

La aplicación deberá evitar depender directamente de atributos específicos del proveedor de identidad cuando dichos atributos no sean necesarios para la operación.

---

# 6. Autenticación

La autenticación deberá realizarse mediante mecanismos institucionales autorizados.

El sistema deberá rechazar operaciones que no puedan asociarse con una identidad autenticada válida.

Las credenciales no deberán registrarse en:

- archivos de configuración versionados;
- código fuente;
- registros de aplicación;
- mensajes de error;
- bitácoras técnicas.

Cuando la infraestructura institucional disponga de mecanismos adicionales de autenticación para determinados perfiles o funciones críticas, deberán evaluarse conforme al riesgo.

La autenticación y la identificación del usuario no constituyen firma electrónica.

---

# 7. Autorización

La autenticación de un usuario no implica autorización para consultar o administrar cualquier operación.

PFPA-FIRMA deberá aplicar controles de autorización sobre:

- creación de operaciones;
- consulta de operaciones;
- descarga de documentos;
- acceso administrativo;
- consulta de reportería;
- administración de configuración;
- operaciones de recuperación cuando corresponda.

El acceso deberá concederse conforme a las responsabilidades asignadas.

Las verificaciones de autorización deberán realizarse del lado servidor.

La interfaz de usuario no deberá considerarse un mecanismo suficiente de control de acceso.

---

# 8. Gestión de sesiones

Las sesiones autenticadas deberán:

- utilizar comunicaciones cifradas;
- contar con mecanismos adecuados de expiración;
- evitar exposición innecesaria de identificadores;
- invalidarse cuando corresponda;
- impedir reutilización indebida de sesiones.

Los identificadores de sesión no deberán registrarse en texto completo en bitácoras cuando ello pueda permitir su reutilización.

La aplicación deberá establecer límites razonables para sesiones inactivas y sesiones prolongadas conforme a la política institucional aplicable.

---

# 9. Recepción de documentos

Todo archivo recibido deberá considerarse contenido no confiable.

El archivo deberá recibirse inicialmente en una ubicación temporal o de cuarentena.

Durante esta etapa no deberá ejecutarse procesamiento documental que interprete o transforme el contenido más allá de las validaciones estrictamente necesarias para determinar su seguridad y características básicas.

El sistema deberá aplicar límites configurables de:

- tamaño;
- tipo de archivo;
- cantidad de solicitudes;
- recursos utilizados durante la recepción, cuando técnicamente corresponda.

Los límites deberán configurarse fuera del código fuente cuando su modificación no requiera recompilar la aplicación.

---

# 10. Validación del archivo

Antes del procesamiento documental deberán verificarse, como mínimo:

- extensión declarada;
- tipo MIME;
- estructura del archivo;
- capacidad de lectura por las herramientas soportadas;
- tamaño;
- número de páginas cuando pueda determinarse;
- condiciones de seguridad detectables.

La extensión `.pdf` por sí sola no deberá considerarse evidencia suficiente de que el contenido corresponde a un PDF válido.

Un archivo que no supere las validaciones deberá ser rechazado de manera controlada.

El rechazo deberá quedar registrado.

---

# 11. Análisis antimalware

Todo documento que vaya a ser procesado deberá someterse al mecanismo antimalware definido para el entorno.

El documento no deberá ingresar al procesamiento mientras el análisis requerido no haya concluido satisfactoriamente.

Si el análisis no puede completarse de manera confiable, el documento deberá permanecer fuera del procesamiento.

El resultado deberá registrar, cuando esté disponible:

- operación;
- documento;
- fecha y hora;
- resultado;
- componente que realizó el análisis;
- información técnica necesaria para diagnóstico.

No deberán almacenarse en los registros secretos ni información sensible innecesaria.

---

# 12. Aislamiento del procesamiento

El componente encargado de interpretar y transformar PDF deberá operar con privilegios mínimos.

El procesamiento no deberá ejecutarse con una cuenta administrativa del sistema operativo.

El proceso deberá tener acceso únicamente a los recursos necesarios para realizar su función.

Cuando la infraestructura lo permita, deberá existir separación lógica entre:

- recepción;
- cuarentena;
- procesamiento;
- almacenamiento documental;
- base de datos;
- administración.

El procesamiento de un documento no deberá proporcionar acceso directo del archivo recibido a la infraestructura administrativa.

---

# 13. Seguridad de las bibliotecas PDF

Las bibliotecas utilizadas para interpretar o transformar PDF deberán mantenerse soportadas y actualizadas.

Las dependencias deberán identificarse y controlarse mediante la estrategia de gestión de dependencias del proyecto.

No deberán incorporarse bibliotecas abandonadas cuando exista una alternativa soportada técnicamente viable.

Las actualizaciones de componentes deberán evaluarse considerando compatibilidad, seguridad y posible impacto sobre la generación del documento procesado.

---

# 14. Protección contra inyección

La aplicación deberá validar y tratar como no confiables los datos proporcionados por el usuario.

No deberán construirse consultas SQL mediante concatenación directa de datos proporcionados por el usuario.

Las consultas a la base de datos deberán utilizar mecanismos parametrizados o equivalentes.

Los datos utilizados para rutas, nombres de archivo, identificadores, filtros y parámetros de consulta deberán validarse conforme a su contexto.

---

# 15. Protección del almacenamiento documental

Los documentos originales y procesados deberán almacenarse fuera de la exposición directa de la interfaz pública.

El acceso a los archivos deberá realizarse mediante controles de autorización de la aplicación o mecanismos equivalentes.

No deberá permitirse que un usuario construya directamente una ruta de almacenamiento para acceder a documentos ajenos.

Las referencias de almacenamiento no deberán revelar innecesariamente la estructura física del sistema.

Los documentos deberán conservar sus identificadores y relaciones documentales independientemente de su ubicación física.

---

# 16. Integridad documental

El sistema deberá calcular y conservar SHA-256 para:

- documento original;
- documento procesado.

Las huellas deberán mantenerse asociadas con los objetos documentales correspondientes.

La modificación de un objeto deberá producir una huella diferente, salvo la improbable colisión criptográfica.

La huella SHA-256 deberá utilizarse como mecanismo de identificación e integridad del contenido.

No deberá presentarse como firma electrónica.

---

# 17. Protección de la base de datos

La base de datos no deberá exponerse directamente a los usuarios.

Las cuentas utilizadas por la aplicación deberán disponer únicamente de los permisos necesarios.

Las credenciales administrativas no deberán utilizarse para operaciones funcionales ordinarias.

Las credenciales de conexión deberán mantenerse fuera del código fuente y del repositorio Git.

Cuando la infraestructura permita cifrado de almacenamiento, deberá priorizarse esta medida.

El acceso administrativo a la base de datos deberá estar restringido y registrado conforme a las capacidades del entorno.

---

# 18. Gestión de secretos

Los siguientes elementos deberán tratarse como secretos cuando sean aplicables:

- contraseñas;
- claves privadas;
- tokens;
- credenciales de base de datos;
- credenciales de servicios;
- claves de API;
- secretos de sesión.

Los secretos no deberán almacenarse:

- en Git;
- en código fuente;
- en archivos públicos;
- en documentación técnica;
- en registros;
- en imágenes de contenedor distribuidas sin protección.

El mecanismo concreto de gestión de secretos deberá determinarse de acuerdo con la infraestructura institucional disponible.

---

# 19. Comunicaciones

Las comunicaciones entre usuarios y PFPA-FIRMA deberán utilizar mecanismos cifrados.

La aplicación deberá desplegarse mediante HTTPS/TLS.

Las conexiones internas que transporten información sensible deberán protegerse conforme al nivel de riesgo y a las capacidades de la infraestructura.

No deberán enviarse credenciales ni información sensible mediante canales no cifrados.

Los certificados utilizados por los servicios deberán mantenerse vigentes y gestionarse conforme a los procedimientos institucionales correspondientes.

---

# 20. Protección de errores y registros

Los mensajes mostrados al usuario no deberán revelar información técnica innecesaria.

Los errores internos deberán registrarse con información suficiente para diagnóstico sin exponer secretos.

No deberán registrarse:

- contraseñas;
- tokens;
- claves privadas;
- secretos;
- credenciales;
- contenido completo de documentos cuando no sea necesario.

Los identificadores de operación y correlación deberán utilizarse para relacionar eventos.

---

# 21. Auditoría técnica

PFPA-FIRMA deberá registrar eventos relevantes de seguridad y operación.

Como mínimo deberá poder determinarse:

- usuario;
- operación;
- documento;
- evento;
- fecha y hora;
- componente;
- resultado.

Los eventos relacionados con:

- autenticación;
- autorización;
- recepción;
- validación;
- análisis antimalware;
- procesamiento;
- generación de folio;
- conservación;
- descarga;
- errores;
- administración

deberán poder identificarse cuando correspondan al flujo de la operación.

Los registros técnicos deberán protegerse contra acceso o modificación no autorizados.

---

# 22. Protección de la evidencia

Los elementos fundamentales de una evidencia documental no deberán poder modificarse silenciosamente mediante funciones administrativas ordinarias.

Cuando sea necesaria una corrección administrativa deberá conservarse el registro de:

- quién realizó la acción;
- cuándo;
- qué elemento fue afectado;
- motivo;
- resultado.

La evidencia funcional no deberá depender exclusivamente de registros técnicos temporales.

---

# 23. Administración

Las funciones administrativas deberán encontrarse separadas de las funciones ordinarias del usuario.

Las cuentas administrativas deberán ser individualizadas cuando la infraestructura lo permita.

Las operaciones administrativas relevantes deberán quedar registradas.

La administración no deberá utilizarse para alterar retroactivamente una operación sin dejar trazabilidad.

Los privilegios administrativos deberán limitarse a las funciones necesarias.

---

# 24. Dependencias y actualización

El sistema operativo, bibliotecas, componentes de aplicación y herramientas utilizadas para procesar documentos deberán mantenerse actualizados conforme a una estrategia de mantenimiento.

Las actualizaciones críticas de seguridad deberán evaluarse y aplicarse con prioridad.

Las dependencias deberán identificarse de manera reproducible.

El proyecto deberá evitar dependencias innecesarias que incrementen la superficie de ataque.

---

# 25. Respaldo y recuperación

Los mecanismos de respaldo deberán proteger conjuntamente:

- base de datos;
- documentos originales;
- documentos procesados;
- configuraciones;
- referencias necesarias para reconstruir las relaciones documentales.

Los respaldos deberán protegerse contra acceso no autorizado.

La estrategia definitiva deberá establecer:

- frecuencia;
- retención;
- RPO;
- RTO;
- ubicación;
- controles de acceso;
- procedimiento de restauración;
- procedimiento de validación posterior a la recuperación.

Los procedimientos de recuperación deberán probarse periódicamente.

---

# 26. Seguridad del entorno de desarrollo

El código fuente deberá mantenerse bajo control de versiones.

Los secretos reales de producción no deberán utilizarse en el entorno de desarrollo cuando exista una alternativa.

Los datos institucionales reales deberán evitarse en ambientes de desarrollo y pruebas salvo que exista una justificación y controles específicos.

Las configuraciones de desarrollo no deberán considerarse automáticamente equivalentes a las de producción.

---

# 27. Separación de ambientes

Cuando la infraestructura lo permita, deberán separarse los ambientes de:

- desarrollo;
- pruebas;
- producción.

Las credenciales y configuraciones deberán mantenerse diferenciadas.

Un cambio probado en desarrollo no deberá promoverse directamente a producción sin los controles definidos para el proyecto.

La estrategia concreta de ambientes deberá documentarse durante el diseño de despliegue.

---

# 28. Gestión de vulnerabilidades

Las vulnerabilidades identificadas en componentes propios o de terceros deberán:

1. registrarse;
2. evaluarse;
3. priorizarse;
4. corregirse o mitigarse;
5. verificarse posteriormente.

La criticidad deberá considerar al menos:

- impacto;
- probabilidad;
- exposición;
- facilidad de explotación;
- existencia de mitigaciones.

Las vulnerabilidades que afecten directamente el procesamiento de documentos deberán recibir especial atención.

---

# 29. Incidentes de seguridad

Los eventos que puedan indicar un incidente deberán poder identificarse y conservar evidencia suficiente para su análisis.

Entre otros:

- accesos no autorizados;
- múltiples fallos de autenticación;
- cargas maliciosas;
- explotación de componentes;
- modificación no autorizada de documentos;
- alteración de evidencia;
- comportamiento anómalo;
- exposición de información.

PFPA-FIRMA deberá integrarse posteriormente con los mecanismos institucionales de gestión y respuesta a incidentes que correspondan.

El procedimiento institucional específico de respuesta a incidentes deberá documentarse fuera de este documento cuando corresponda.

---

# 30. Controles fuera del MVP

Quedan fuera del alcance obligatorio del MVP, salvo que una decisión posterior los incorpore expresamente:

- firma PAdES;
- custodia de claves privadas para firma;
- sello de tiempo especializado;
- infraestructura propia de autoridad certificadora;
- servicio avanzado de verificación;
- QR criptográficamente vinculado a una firma;
- alta disponibilidad compleja;
- infraestructura distribuida;
- SIEM especializado;
- HSM.

La exclusión del MVP no implica que estas capacidades carezcan de valor. Significa que su diseño deberá realizarse cuando existan requisitos suficientes para justificar su incorporación.

---

# 31. Criterios de aceptación

La seguridad del MVP será técnicamente aceptable cuando pueda demostrarse que:

1. los usuarios se autentican mediante el mecanismo institucional definido;
2. las contraseñas institucionales no son almacenadas por PFPA-FIRMA;
3. las funciones se encuentran sujetas a autorización;
4. los documentos recibidos permanecen aislados antes del procesamiento;
5. los archivos pasan las validaciones definidas;
6. el análisis antimalware se ejecuta antes del procesamiento;
7. los archivos rechazados no ingresan al procesamiento;
8. el documento original permanece inalterado;
9. se conserva SHA-256 del original;
10. se conserva SHA-256 del procesado;
11. los PDF no están expuestos directamente a los usuarios;
12. las credenciales y secretos no forman parte del repositorio;
13. las comunicaciones utilizan mecanismos cifrados;
14. las operaciones relevantes generan trazabilidad;
15. los errores no exponen secretos;
16. los privilegios administrativos están restringidos;
17. existen mecanismos de respaldo;
18. existe un procedimiento de recuperación;
19. la recuperación puede probarse;
20. las operaciones completadas pueden relacionarse con usuario, documento, folio, hashes, evidencia y eventos.

---

# 32. Decisiones pendientes de seguridad

Antes de declarar aprobado este documento deberán definirse, como mínimo:

- mecanismo concreto de autenticación con Directorio Activo;
- mecanismo de autorización;
- gestión de sesiones;
- herramienta antimalware;
- aislamiento concreto del procesamiento PDF;
- bibliotecas PDF seleccionadas;
- mecanismo de gestión de secretos;
- configuración TLS;
- estrategia de registros;
- retención de logs;
- controles sobre almacenamiento documental;
- estrategia de respaldo;
- RPO;
- RTO;
- procedimiento de recuperación;
- estrategia de actualización y parchado;
- estrategia de análisis de vulnerabilidades;
- procedimiento de gestión de incidentes;
- separación definitiva de ambientes.

Las decisiones arquitectónicas que modifiquen materialmente estos controles deberán documentarse mediante ADR.

---

# 33. Estado del documento

Este documento constituye la definición inicial de seguridad de PFPA-FIRMA.

Permanece **En revisión** hasta que los controles y decisiones pendientes sean contrastados con la arquitectura, requisitos funcionales, requisitos no funcionales, modelo de datos y decisiones arquitectónicas vigentes.

Los controles deberán posteriormente vincularse con casos de prueba verificables.
