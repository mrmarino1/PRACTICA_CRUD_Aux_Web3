/* Utilidades compartidas: API, toasts, avatares, tema y modal de eliminar */

// ---------- API ----------
async function api(url) {
  const resp = await fetch(url, { headers: { Accept: "application/json" } });
  let datos = null;
  try { datos = await resp.json(); } catch (_) { /* respuesta sin JSON */ }
  if (!resp.ok || !datos || datos.ok === false) {
    throw new Error((datos && datos.mensaje) || "No se pudo completar la solicitud.");
  }
  return datos;
}

// Escapa texto antes de meterlo en HTML (evita inyectar código desde los datos).
const MAPA_HTML = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };
function esc(valor) {
  return String(valor ?? "").replace(/[&<>"']/g, (c) => MAPA_HTML[c]);
}

// ---------- SESIÓN (el rol llega desde el servidor en <body data-rol>) ----------
const ROL = document.body.dataset.rol || "";          // "", "editor" o "admin"
const PUEDE_EDITAR = ROL === "editor" || ROL === "admin";
const ES_ADMIN = ROL === "admin";

// ---------- TOASTS ----------
const ICONOS_TOAST = {
  success: "check-circle-fill",
  danger: "exclamation-octagon-fill",
  warning: "exclamation-triangle-fill",
  info: "info-circle-fill",
};

// tipo = success | danger | warning | info
function mostrarAlerta(mensaje, tipo = "success", ms = 5000) {
  const contenedor = document.getElementById("toasts");
  if (!contenedor) return;

  const el = document.createElement("div");
  el.className = `toast toast-cafe toast-${tipo}`;
  el.setAttribute("role", tipo === "danger" ? "alert" : "status");
  el.setAttribute("aria-live", tipo === "danger" ? "assertive" : "polite");
  el.setAttribute("aria-atomic", "true");
  el.innerHTML = `
    <div class="d-flex align-items-center gap-2 p-3">
      <i class="bi bi-${ICONOS_TOAST[tipo] || ICONOS_TOAST.info} toast-icono"></i>
      <div class="flex-grow-1">${esc(mensaje)}</div>
      <button type="button" class="btn-close" data-bs-dismiss="toast" aria-label="Cerrar"></button>
    </div>
    <div class="toast-progreso" style="animation-duration:${ms}ms"></div>`;
  contenedor.appendChild(el);

  const toast = new bootstrap.Toast(el, { delay: ms });
  el.addEventListener("hidden.bs.toast", () => el.remove());
  toast.show();
}

// ---------- TABLAS ----------
// Filas "esqueleto" que se ven mientras llegan los datos.
function filasEsqueleto(columnas, filas = 4) {
  const celda = '<td><span class="placeholder col-8"></span></td>';
  return Array.from(
    { length: filas },
    () => `<tr class="placeholder-glow">${celda.repeat(columnas)}</tr>`
  ).join("");
}

function activarTooltips(raiz = document) {
  document.querySelectorAll(".tooltip").forEach((t) => t.remove());
  raiz.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) =>
    bootstrap.Tooltip.getOrCreateInstance(el)
  );
}

function filaVacia(columnas, icono, texto) {
  return `<tr><td colspan="${columnas}"><div class="vacio">
    <i class="bi bi-${icono}"></i>${esc(texto)}</div></td></tr>`;
}
// Botones de "Acciones" según el rol: todos ven; editor y admin editan; solo admin elimina.
function botonesAccion({ ver, editar, eliminar, nombre }) {
  let html = "";
  if (ver) {
    html += `<a class="btn btn-sm btn-outline-secondary" href="${ver}"
      data-bs-toggle="tooltip" title="Ver estudiantes" aria-label="Ver estudiantes"><i class="bi bi-eye"></i></a> `;
  }
  if (editar && PUEDE_EDITAR) {
    html += `<a class="btn btn-sm btn-outline-secondary" href="${editar}"
      data-bs-toggle="tooltip" title="Editar" aria-label="Editar"><i class="bi bi-pencil-square"></i></a> `;
  }
  if (eliminar && ES_ADMIN) {
    html += `<button type="button" class="btn btn-sm btn-outline-danger"
      data-eliminar-url="${eliminar}" data-eliminar-nombre="${esc(nombre)}"
      data-bs-toggle="tooltip" title="Eliminar" aria-label="Eliminar"><i class="bi bi-trash3"></i></button>`;
  }
  return html || '<span class="text-muted small"><i class="bi bi-lock me-1"></i>Solo lectura</span>';
}

// Cierra la sesión (revoca el token) y vuelve al login.
async function cerrarSesion() {
  try { await fetch("/api/logout", { method: "POST" }); } catch (_) { /* salimos igual */ }
  location.href = "/login?salio=1";
}
// ---------- AVATARES ----------
// Círculo con iniciales (también es el respaldo si la imagen no carga).
function avatarIniciales(nombre, apellido) {
  const n = nombre || "";
  const a = apellido || "";
  const iniciales = ((n.charAt(0) || "?") + a.charAt(0)).toUpperCase();
  const suma = [...(n + a)].reduce((acc, ch) => acc + ch.charCodeAt(0), 0);
  const clase = ["av-sky", "av-butter", "av-latte"][suma % 3];
  return `<span class="avatar ${clase}" aria-hidden="true">${esc(iniciales)}</span>`;
}

// Avatar ilustrado de DiceBear. La semilla es el id, no el nombre.
function avatar(nombre, apellido, id) {
  const semilla = encodeURIComponent("estudiante-" + (id ?? `${nombre}${apellido}`));
  const url =
    `https://api.dicebear.com/9.x/adventurer/svg?seed=${semilla}` +
    `&amp;backgroundColor=9ccbea,f7e7a6,efe2d2`;
  return `<img class="avatar-img" src="${url}" alt="" width="38" height="38" loading="lazy"
               referrerpolicy="no-referrer" data-n="${esc(nombre)}" data-a="${esc(apellido)}">`;
}

// Si la imagen falla (sin internet, API caída), vuelve a las iniciales.
// "error" no burbujea, por eso se escucha en la fase de captura.
document.addEventListener("error", (e) => {
  const img = e.target;
  if (img.tagName === "IMG" && img.classList.contains("avatar-img")) {
    img.outerHTML = avatarIniciales(img.dataset.n, img.dataset.a);
  }
}, true);

// ---------- NÚMEROS ANIMADOS ----------
function animarNumero(el, destino, decimales = 0, ms = 900) {
  const reducir = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reducir || destino === 0) { el.textContent = destino.toFixed(decimales); return; }
  const inicio = performance.now();
  function paso(ahora) {
    const t = Math.min((ahora - inicio) / ms, 1);
    const suave = 1 - Math.pow(1 - t, 3);
    el.textContent = (destino * suave).toFixed(decimales);
    if (t < 1) requestAnimationFrame(paso);
  }
  requestAnimationFrame(paso);
}

// ---------- MODO OSCURO ----------
function temaActual() {
  return document.documentElement.getAttribute("data-bs-theme") || "light";
}

function actualizarBotonTema() {
  const btn = document.getElementById("btnTema");
  if (!btn) return;
  const oscuro = temaActual() === "dark";
  btn.innerHTML = oscuro
    ? '<i class="bi bi-sun-fill"></i>'
    : '<i class="bi bi-moon-stars-fill"></i>';
  const texto = oscuro ? "Cambiar a modo claro" : "Cambiar a modo oscuro";
  btn.setAttribute("aria-label", texto);
  btn.title = texto;
}

// ---------- EVENTOS ----------
document.addEventListener("DOMContentLoaded", () => {
  actualizarBotonTema();

  // Mensajes de Flask (flash) -> toasts
  const flash = document.getElementById("flash-data");
  if (flash) {
    try {
      JSON.parse(flash.textContent).forEach(([categoria, mensaje]) =>
        mostrarAlerta(mensaje, categoria)
      );
    } catch (_) { /* si el JSON viene mal, no pasa nada */ }
  }
  // Mensaje pendiente (por ejemplo, la bienvenida tras iniciar sesión)
  try {
    const pendiente = sessionStorage.getItem("mensajeInicio");
    if (pendiente) {
      sessionStorage.removeItem("mensajeInicio");
      const [tipo, texto] = JSON.parse(pendiente);
      mostrarAlerta(texto, tipo);
    }
  } catch (_) { /* sin almacenamiento */ }
});

document.addEventListener("click", (e) => {
  // Botón Salir
  if (e.target.closest("#btnSalir")) { cerrarSesion(); return; }
  // Botón de tema
  if (e.target.closest("#btnTema")) {
    const nuevo = temaActual() === "dark" ? "light" : "dark";
    const html = document.documentElement;
    html.classList.add("cambiando-tema");
    html.setAttribute("data-bs-theme", nuevo);
    try { localStorage.setItem("tema", nuevo); } catch (_) { /* sin almacenamiento */ }
    actualizarBotonTema();
    setTimeout(() => html.classList.remove("cambiando-tema"), 400);
    return;
  }

  // Modal de confirmación: cualquier botón con data-eliminar-url lo abre.
  // El formulario del modal envía un POST normal (como pide el enunciado).
  const boton = e.target.closest("[data-eliminar-url]");
  if (!boton) return;
  bootstrap.Tooltip.getInstance(boton)?.hide();
  document.getElementById("formEliminar").action = boton.dataset.eliminarUrl;
  document.getElementById("modalEliminarTexto").textContent =
    `¿Seguro que quieres eliminar «${boton.dataset.eliminarNombre}»? Esta acción no se puede deshacer.`;
  bootstrap.Modal.getOrCreateInstance(document.getElementById("modalEliminar")).show();
});