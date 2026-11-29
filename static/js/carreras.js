/* Carreras: resumen, distribución, listado con conteo y detalle (datos desde la API) */

const COLORES_BARRA = ["bg-sky", "bg-butter", "bg-latte"];

// ---------- RESUMEN (tarjetas + últimos) ----------
async function cargarResumen() {
  try {
    const r = await api("/api/resumen");
    animarNumero(document.getElementById("statCarreras"), r.total_carreras);
    animarNumero(document.getElementById("statEstudiantes"), r.total_estudiantes);
    animarNumero(document.getElementById("statPromedio"), r.promedio, 1);
    document.getElementById("statTop").textContent = r.carrera_top || "Sin datos aún";

    const lista = document.getElementById("ultimos");
    lista.innerHTML = r.ultimos.length
      ? r.ultimos.map((e, i) => `
          <li class="list-group-item d-flex align-items-center gap-3 py-3 fila-animada"
              style="animation-delay:${i * 60}ms">
            ${avatar(e.nombre, e.apellido, e.id)}
            <div class="flex-grow-1 text-truncate">
              <div class="fw-semibold">${esc(e.nombre)} ${esc(e.apellido)}</div>
              <div class="small text-muted text-truncate">${esc(e.correo)}</div>
            </div>
            <span class="badge badge-conteo text-truncate" style="max-width:9rem">${esc(e.carrera)}</span>
          </li>`).join("")
      : '<li class="list-group-item"><div class="vacio py-4"><i class="bi bi-person-plus"></i>Aún no hay estudiantes registrados.</div></li>';
  } catch (error) {
    mostrarAlerta("No se pudo cargar el resumen.", "warning");
  }
}

// ---------- DISTRIBUCIÓN (barras de progreso de Bootstrap) ----------
function dibujarDistribucion(carreras) {
  const cont = document.getElementById("distribucion");
  const total = carreras.reduce((suma, c) => suma + c.total_estudiantes, 0);

  if (!carreras.length || total === 0) {
    cont.innerHTML = '<div class="vacio py-4"><i class="bi bi-bar-chart"></i>Aún no hay estudiantes para mostrar la distribución.</div>';
    return;
  }

  cont.innerHTML = carreras.map((c, i) => {
    const pct = Math.round((c.total_estudiantes / total) * 100);
    return `<div class="mb-3">
      <div class="d-flex justify-content-between small mb-1">
        <span class="fw-semibold">${esc(c.nombre)}</span>
        <span class="text-muted">${c.total_estudiantes} · ${pct}%</span>
      </div>
      <div class="progress" role="progressbar" aria-label="${esc(c.nombre)}"
           aria-valuenow="${pct}" aria-valuemin="0" aria-valuemax="100">
        <div class="progress-bar ${COLORES_BARRA[i % COLORES_BARRA.length]}" style="width:0" data-ancho="${pct}"></div>
      </div>
    </div>`;
  }).join("");

  // Las barras crecen desde 0 (la transición ya viene en Bootstrap).
  setTimeout(() => {
    cont.querySelectorAll(".progress-bar").forEach((b) => { b.style.width = b.dataset.ancho + "%"; });
  }, 60);
}

// ---------- LISTADO ----------
const tablaCarreras = document.getElementById("tablaCarreras");

function filaCarrera(c, i) {
  return `<tr class="fila-animada" style="animation-delay:${i * 40}ms">
    <td>
      <div class="d-flex align-items-center gap-2">
        <img class="thumb-carrera" src="https://picsum.photos/seed/carrera-${c.id}/96/96"
             alt="" width="38" height="38" loading="lazy" onerror="this.remove()">
        <a class="fw-semibold" href="/carreras/${c.id}">${esc(c.nombre)}</a>
      </div>
    </td>
    <td>${c.descripcion ? esc(c.descripcion) : '<span class="text-muted">—</span>'}</td>
    <td class="text-center"><span class="badge badge-conteo">${c.total_estudiantes}</span></td>
    <td class="text-end text-nowrap">
      <a class="btn btn-sm btn-outline-secondary" href="/carreras/${c.id}"
         data-bs-toggle="tooltip" title="Ver estudiantes" aria-label="Ver estudiantes"><i class="bi bi-eye"></i></a>
      <a class="btn btn-sm btn-outline-secondary" href="/carreras/${c.id}/editar"
         data-bs-toggle="tooltip" title="Editar" aria-label="Editar"><i class="bi bi-pencil-square"></i></a>
      <button type="button" class="btn btn-sm btn-outline-danger"
         data-eliminar-url="/carreras/${c.id}/eliminar" data-eliminar-nombre="${esc(c.nombre)}"
         data-bs-toggle="tooltip" title="Eliminar" aria-label="Eliminar"><i class="bi bi-trash3"></i></button>
    </td>
  </tr>`;
}

async function cargarCarreras() {
  tablaCarreras.innerHTML = filasEsqueleto(4);
  try {
    const { carreras } = await api("/api/carreras");
    tablaCarreras.innerHTML = carreras.length
      ? carreras.map(filaCarrera).join("")
      : filaVacia(4, "journal-bookmark", "Aún no hay carreras. Crea la primera con «Nueva carrera».");
    activarTooltips(tablaCarreras);
    dibujarDistribucion(carreras);
  } catch (error) {
    tablaCarreras.innerHTML = filaVacia(4, "exclamation-octagon", "No se pudieron cargar las carreras.");
    mostrarAlerta(error.message, "danger");
  }
}

// ---------- DETALLE ----------
const tablaDetalle = document.getElementById("tablaDetalle");

async function cargarDetalle(id) {
  tablaDetalle.innerHTML = filasEsqueleto(3);
  try {
    const { estudiantes } = await api(`/api/carreras/${id}`);
    document.getElementById("totalEstudiantes").textContent = estudiantes.length;
    tablaDetalle.innerHTML = estudiantes.length
      ? estudiantes.map((e, i) => `<tr class="fila-animada" style="animation-delay:${i * 40}ms">
          <td><div class="d-flex align-items-center gap-2">${avatar(e.nombre, e.apellido, e.id)}
              <span class="fw-semibold">${esc(e.apellido)}</span></div></td>
          <td>${esc(e.nombre)}</td><td>${esc(e.correo)}</td>
        </tr>`).join("")
      : filaVacia(3, "people", "Esta carrera todavía no tiene estudiantes.");
  } catch (error) {
    tablaDetalle.innerHTML = filaVacia(3, "exclamation-octagon", "No se pudo cargar la lista.");
    mostrarAlerta(error.message, "danger");
  }
}

if (tablaCarreras) { cargarResumen(); cargarCarreras(); }
if (tablaDetalle) cargarDetalle(tablaDetalle.dataset.carreraId);