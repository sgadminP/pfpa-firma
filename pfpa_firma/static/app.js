/* PFPA-FIRMA: comportamiento de la interfaz. Sin dependencias externas. */
(function () {
  "use strict";

  // ---- Mostrar u ocultar contraseña ---------------------------------------
  document.querySelectorAll("[data-mostrar]").forEach(function (boton) {
    boton.addEventListener("click", function () {
      var campo = document.getElementById(boton.getAttribute("data-mostrar"));
      var visible = campo.type === "text";
      campo.type = visible ? "password" : "text";
      boton.setAttribute("aria-pressed", String(!visible));
      boton.setAttribute("aria-label", visible ? "Mostrar contraseña" : "Ocultar contraseña");
    });
  });

  // ---- Visor de PDF --------------------------------------------------------
  var visor = document.getElementById("visor");
  var marco = document.getElementById("visor-marco");
  var tituloVisor = document.getElementById("visor-titulo");
  var urlTemporal = null;

  function abrirVisor(url, titulo) {
    if (!visor || typeof visor.showModal !== "function") {
      window.open(url, "_blank", "noopener");
      return;
    }
    tituloVisor.textContent = titulo || "Vista previa";
    marco.src = url;
    visor.showModal();
  }

  function cerrarVisor() {
    if (!visor) return;
    visor.close();
  }

  if (visor) {
    document.getElementById("visor-cerrar").addEventListener("click", cerrarVisor);
    visor.addEventListener("click", function (e) { if (e.target === visor) cerrarVisor(); });
    visor.addEventListener("close", function () { marco.src = "about:blank"; });
  }

  document.querySelectorAll("[data-vista-previa]").forEach(function (enlace) {
    enlace.addEventListener("click", function (e) {
      e.preventDefault();
      abrirVisor(enlace.getAttribute("data-vista-previa"), enlace.getAttribute("data-titulo"));
    });
  });

  // ---- Confirmaciones ------------------------------------------------------
  document.querySelectorAll("[data-confirmar]").forEach(function (boton) {
    boton.addEventListener("click", function (e) {
      if (!window.confirm(boton.getAttribute("data-confirmar"))) e.preventDefault();
    });
  });
  document.querySelectorAll("form[data-confirmar-envio]").forEach(function (form) {
    form.addEventListener("submit", function (e) {
      if (!window.confirm(form.getAttribute("data-confirmar-envio"))) e.preventDefault();
    });
  });

  // ---- Formularios en línea: secciones y campos condicionales --------------
  var formSolicitud = document.getElementById("form-solicitud");
  if (formSolicitud) {
    var condicionados = Array.prototype.slice.call(formSolicitud.querySelectorAll("[data-visible-si]"));

    var oculto = function (el) {
      var actual = el;
      while (actual && actual !== formSolicitud) {
        if (actual.hidden) return true;
        actual = actual.parentElement;
      }
      return false;
    };

    var valor = function (nombre) {
      var el = formSolicitud.elements[nombre];
      if (!el || oculto(el)) return el && el.type === "checkbox" ? false : "";
      return el.type === "checkbox" ? el.checked : el.value;
    };

    var cumple = function (condicion) {
      return Object.keys(condicion).every(function (campo) {
        if (campo === "$alguno") return condicion[campo].some(cumple);
        return condicion[campo].indexOf(valor(campo)) !== -1;
      });
    };

    var evaluar = function () {
      for (var vuelta = 0; vuelta < 3; vuelta++) {
        condicionados.forEach(function (el) {
          el.hidden = !cumple(JSON.parse(el.getAttribute("data-visible-si")));
        });
      }
    };
    formSolicitud.addEventListener("change", evaluar);
    evaluar();
  }

  // ---- Selección del archivo a sellar --------------------------------------
  var entrada = document.getElementById("documento");
  if (!entrada) return;

  var zona = document.getElementById("zona");
  var seleccion = document.getElementById("seleccion");
  var nombre = document.getElementById("seleccion-nombre");
  var tamano = document.getElementById("seleccion-tamano");
  var error = document.getElementById("carga-error");
  var botonSellar = document.getElementById("btn-sellar");
  var maxBytes = parseInt(entrada.getAttribute("data-max-mb"), 10) * 1024 * 1024;

  function legible(bytes) {
    if (bytes < 1024) return bytes + " B";
    if (bytes < 1024 * 1024) return Math.round(bytes / 1024) + " KB";
    return (bytes / 1024 / 1024).toFixed(1) + " MB";
  }

  function mostrarError(texto) {
    error.textContent = texto;
    error.hidden = !texto;
  }

  function liberar() {
    if (urlTemporal) { URL.revokeObjectURL(urlTemporal); urlTemporal = null; }
  }

  function actualizar() {
    liberar();
    mostrarError("");
    var archivo = entrada.files && entrada.files[0];
    if (!archivo) {
      seleccion.hidden = true;
      zona.hidden = false;
      botonSellar.disabled = true;
      return;
    }
    var esPdf = archivo.type === "application/pdf" || /\.pdf$/i.test(archivo.name);
    if (!esPdf) {
      entrada.value = "";
      actualizar();
      mostrarError("Solo se admiten archivos PDF.");
      return;
    }
    if (archivo.size > maxBytes) {
      entrada.value = "";
      actualizar();
      mostrarError("El archivo excede el tamaño máximo permitido (" + legible(maxBytes) + ").");
      return;
    }
    nombre.textContent = archivo.name;
    tamano.textContent = legible(archivo.size);
    zona.hidden = true;
    seleccion.hidden = false;
    botonSellar.disabled = false;
  }

  entrada.addEventListener("change", actualizar);

  document.getElementById("btn-quitar").addEventListener("click", function () {
    entrada.value = "";
    actualizar();
  });

  document.getElementById("btn-previsualizar").addEventListener("click", function () {
    var archivo = entrada.files && entrada.files[0];
    if (!archivo) return;
    liberar();
    // Se fuerza el tipo PDF para que el navegador use su visor y no intente ejecutar otra cosa.
    urlTemporal = URL.createObjectURL(new Blob([archivo], { type: "application/pdf" }));
    abrirVisor(urlTemporal, archivo.name);
  });

  // Arrastrar y soltar sobre la zona
  ["dragenter", "dragover"].forEach(function (evento) {
    zona.addEventListener(evento, function (e) { e.preventDefault(); zona.classList.add("activa"); });
  });
  ["dragleave", "drop"].forEach(function (evento) {
    zona.addEventListener(evento, function (e) { e.preventDefault(); zona.classList.remove("activa"); });
  });
  zona.addEventListener("drop", function (e) {
    if (e.dataTransfer && e.dataTransfer.files.length) {
      entrada.files = e.dataTransfer.files;
      actualizar();
    }
  });

  // Evita el doble envío
  document.getElementById("form-carga").addEventListener("submit", function (e) {
    botonSellar.disabled = true;
    botonSellar.textContent = "Sellando…";
  });
})();
