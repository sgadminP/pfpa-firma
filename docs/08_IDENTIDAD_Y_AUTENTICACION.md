# PFPA-FIRMA — Identidad y Autenticación

**Estado:** Borrador
**Versión:** 0.1
**Proyecto:** PFPA-FIRMA

---

# 1. Propósito

Este documento define los principios y requisitos de identidad, autenticación, sesión y autorización aplicables a PFPA-FIRMA durante la Fase 1 — MVP.

El documento establece la separación entre la identidad institucional utilizada para autenticar al usuario y la lógica funcional de procesamiento documental.

---

# 2. Principios

PFPA-FIRMA deberá observar los siguientes principios:

1. La identidad institucional será proporcionada inicialmente por el Directorio Activo institucional.
2. PFPA-FIRMA no almacenará contraseñas institucionales.
3. La autenticación no constituye firma electrónica.
4. La identidad autenticada deberá asociarse inequívocamente con la operación documental realizada.
5. La lógica documental no deberá depender directamente de la implementación específica del proveedor de identidad.
6. La autorización deberá evaluarse independientemente de la autenticación.
7. Los atributos de identidad utilizados para generar evidencia deberán obtenerse de fuentes institucionales o de registros controlados por el sistema.
8. La identidad utilizada para una operación deberá quedar registrada como parte de su trazabilidad.

---

# 3. Proveedor de identidad

El proveedor inicial de identidad del MVP será el Directorio Activo institucional.

PFPA-FIRMA no implementará un proveedor de identidad propio.

La integración concreta con el Directorio Activo deberá definirse durante el diseño de implementación, de acuerdo con los mecanismos institucionales disponibles.

La arquitectura deberá utilizar una abstracción interna de identidad que permita sustituir posteriormente el proveedor sin modificar sustancialmente la lógica documental.

---

# 4. Identidad autenticada

Una vez completada satisfactoriamente la autenticación, PFPA-FIRMA deberá disponer de una identidad institucional asociada a la sesión.

Como mínimo deberá poder obtenerse un identificador institucional estable del usuario.

Cuando sean necesarios para la operación o generación de evidencia, podrán conservarse atributos adicionales como:

- nombre;
- correo institucional;
- cargo;
- otros atributos institucionales estrictamente necesarios.

Los atributos deberán conservarse conforme a los principios de minimización y necesidad definidos para el sistema.

---

# 5. Asociación con la operación

Toda operación documental deberá estar asociada a la identidad autenticada que la realizó.

La asociación deberá conservarse aunque posteriormente la operación resulte rechazada, fallida, cancelada o no pueda completarse.

PFPA-FIRMA deberá registrar la identidad utilizada para ejecutar cada actuación documental.

El sistema no deberá sobrescribir retrospectivamente la identidad asociada a una actuación mediante operaciones ordinarias.

---

# 6. Autenticación y contenido documental

La autenticación identifica a la persona que utiliza PFPA-FIRMA en una determinada operación.

PFPA-FIRMA no deberá interpretar la autenticación como una validación automática de los nombres, cargos o personas mencionadas dentro del documento PDF.

Durante el MVP, el sistema no deberá validar que la identidad autenticada corresponda necesariamente con la persona indicada en el contenido funcional del documento.

Una discrepancia entre la identidad autenticada y la información contenida en el documento deberá permanecer como una condición documental que podrá ser identificada y valorada por los responsables correspondientes.

---

# 7. Autorización

La autenticación exitosa no implica autorización para acceder a cualquier información o función del sistema.

PFPA-FIRMA deberá aplicar controles de autorización, como mínimo, sobre:

- creación de operaciones;
- consulta de operaciones;
- consulta de evidencia;
- descarga de documentos;
- funciones administrativas;
- configuración;
- reportería;
- recuperación cuando corresponda.

Las verificaciones de autorización deberán realizarse del lado servidor.

Los controles de interfaz no deberán considerarse suficientes para proteger información o funciones restringidas.

---

# 8. Sesión

La identidad autenticada deberá mantenerse mediante un mecanismo de sesión seguro.

Las sesiones deberán:

- utilizar comunicaciones cifradas;
- contar con expiración por inactividad;
- contar con mecanismos de invalidación;
- evitar exposición innecesaria de identificadores;
- impedir reutilización indebida de sesiones.

Los identificadores de sesión no deberán registrarse en texto completo cuando ello permita su reutilización.

---

# 9. Protección de credenciales

PFPA-FIRMA no deberá almacenar contraseñas institucionales.

Las credenciales institucionales no deberán registrarse en:

- código fuente;
- repositorio Git;
- archivos de configuración versionados;
- registros de aplicación;
- mensajes de error;
- bitácoras técnicas.

Las credenciales utilizadas por componentes técnicos deberán gestionarse mediante mecanismos de secretos definidos para el entorno.

---

# 10. Evidencia de identidad

Cuando los datos de identidad formen parte de la evidencia documental visible, el sistema deberá conservar los datos utilizados para generar dicha evidencia de manera asociada a la actuación correspondiente.

La evidencia histórica no deberá depender exclusivamente de una consulta posterior al Directorio Activo para reconstruir los datos que fueron presentados al momento de la actuación.

La evidencia de identidad no deberá confundirse con una firma electrónica criptográfica.

---

# 11. Desacoplamiento del proveedor

La lógica funcional de PFPA-FIRMA deberá trabajar contra una abstracción interna de identidad.

La aplicación no deberá distribuir dependencias específicas del Directorio Activo dentro de los componentes de procesamiento documental, foliado, evidencia o trazabilidad.

La sustitución futura del proveedor de identidad deberá poder realizarse mediante el componente o mecanismo de integración correspondiente.

---

# 12. Capacidades fuera del MVP

Quedan fuera del alcance obligatorio del MVP:

- desarrollo de un proveedor de identidad propio;
- infraestructura propia de autenticación institucional;
- firma electrónica derivada de la autenticación;
- validación criptográfica de identidad;
- integración obligatoria con certificados de firma;
- mecanismos avanzados de federación de identidad no requeridos por el entorno institucional.

Estas capacidades podrán evaluarse en fases posteriores cuando existan requisitos suficientes.

---

# 13. Criterios de aceptación

El modelo de identidad y autenticación será técnicamente aceptable cuando pueda demostrarse que:

1. el usuario puede autenticarse mediante el mecanismo institucional definido;
2. PFPA-FIRMA recibe una identidad institucional válida;
3. la identidad queda asociada a la operación;
4. las contraseñas institucionales no son almacenadas;
5. las funciones restringidas están sujetas a autorización;
6. la sesión utiliza comunicaciones cifradas;
7. una operación conserva la identidad con la que fue realizada;
8. los datos utilizados para evidencia histórica pueden reconstruirse sin depender exclusivamente de una consulta posterior al proveedor de identidad;
9. la autenticación no se presenta como firma electrónica;
10. la lógica documental permanece desacoplada del proveedor de identidad.

---

# 14. Decisiones pendientes

Antes de declarar aprobado este documento deberán definirse, como mínimo:

- mecanismo concreto de integración con Directorio Activo;
- protocolo o mecanismo de autenticación;
- atributos institucionales disponibles;
- estrategia de sesión;
- mecanismo de autorización;
- tiempos de expiración de sesión;
- mecanismo de gestión de secretos;
- tratamiento de cambios en atributos institucionales.

Las decisiones que afecten materialmente a la arquitectura deberán documentarse mediante ADR.

---

# 15. Estado del documento

Este documento constituye la definición inicial de identidad y autenticación de PFPA-FIRMA.

Permanece **En revisión** hasta que sus definiciones sean contrastadas con la implementación, seguridad, arquitectura, requisitos funcionales y modelo de evidencia.
