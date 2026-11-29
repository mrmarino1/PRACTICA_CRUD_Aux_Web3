/* Estudiantes: búsqueda + filtro + paginación combinados, todo por la API JSON */
(() => {
  const tabla = document.getElementById("tablaEstudiantes");
  if (!tabla) return;

  const inputBuscar = document.getElementById("buscar");
  const selectCarrera = document.getElementById("filtroCarrera");
  const btnLimpiar = document.getElementById("btnLimpiar");
  const formFiltros = document.getElementById("formFiltros");
  const resumen = document.getElementById("resumen");
  const paginacion = document.getElementById("paginacion");

  // El estado se lee de la URL, así que recargar la página conserva la búsqueda.
  const params = new URLSearchParams(location.search);
  const estado = {
    q: params.get("q") || "",
    carrera: params.get("carrera") || "",
    pagina: parseInt(params.get("pagina"), 10) || 1,
  };
  let ultimaPeticion = 0; // evita que una respuesta lenta pise a una más nueva

  function filaEstudiante(e, i) {
    const completo = `${e.nombre} ${e.apellido}`;
    return `<tr class="fila-animada" style="animation-delay:${i * 40}ms">
            <td><div class="d-flex align-items-center gap-2">${avatar(e.nombre, e.apellido, e.id)}
          <span class="fw-semibold">${esc(e.apellido)}</span></div></td>
      <td>${esc(e.nombre)}</td>
      <td>${esc(e.correo)}</td>
      <td><a href="/carreras/${e.carrera_id}">${esc(e.carrera)}</a></td>
      <td class="text-end text-nowrap">
        <a class="btn btn-sm btn-outline-secondary" href="/estudiantes/${e.id}/editar"
           data-bs-toggle="tooltip" title="Editar" aria-label="Editar"><i class="bi bi-pencil-square"></i></a>
        <button type="button" class="btn btn-sm btn-outline-danger"
           data-eliminar-url="/estudiantes/${e.id}/eliminar" data-eliminar-nombre="${esc(completo)}"
           data-bs-toggle="tooltip" title="Eliminar" aria-label="Eliminar"><i class="bi bi-trash3"></i></button>
      </td>
    </tr>`;
  }

  function itemPagina(numero, texto, { activo = false, deshabilitado = false } = {}) {
    return `<li class="page-item ${activo ? "active" : ""} ${deshabilitado ? "disabled" : ""}">
      <a class="page-link" href="#" data-pagina="${numero}">${texto}</a></li>`;
  }

  function dibujarPaginacion(pagina, totalPaginas) {
    if (totalPaginas <= 1) { paginacion.innerHTML = ""; return; }
    const desde = Math.max(1, pagina - 2);
    const hasta = Math.min(totalPaginas, pagina + 2);
    let html = itemPagina(pagina - 1, "Anterior", { deshabilitado: pagina === 1 });
    for (let n = desde; n <= hasta; n++) {
      html += itemPagina(n, n, { activo: n === pagina });
    }
    html += itemPagina(pagina + 1, "Siguiente", { deshabilitado: pagina === totalPaginas });
    paginacion.innerHTML = html;
  }

  async function cargarEstudiantes() {
    const miPeticion = ++ultimaPeticion;
    tabla.innerHTML = filasEsqueleto(5);

    const p = new URLSearchParams();
    if (estado.q) p.set("q", estado.q);
    if (estado.carrera) p.set("carrera", estado.carrera);
    if (estado.pagina > 1) p.set("pagina", estado.pagina);
    const qs = p.toString();
    history.replaceState(null, "", qs ? `?${qs}` : location.pathname);

    try {
      const datos = await api("/api/estudiantes" + (qs ? `?${qs}` : ""));
      if (miPeticion !== ultimaPeticion) return;

      estado.pagina = datos.pagina;
      tabla.innerHTML = datos.estudiantes.length
        ? datos.estudiantes.map(filaEstudiante).join("")
        : filaVacia(5, "search", "No se encontraron estudiantes con esos criterios.");
      resumen.textContent = `${datos.total} resultado(s) · página ${datos.pagina} de ${datos.total_paginas}`;
      dibujarPaginacion(datos.pagina, datos.total_paginas);
      activarTooltips(tabla);
    } catch (error) {
      if (miPeticion !== ultimaPeticion) return;
      tabla.innerHTML = filaVacia(5, "exclamation-octagon", "No se pudieron cargar los estudiantes.");
      resumen.textContent = "";
      paginacion.innerHTML = "";
      mostrarAlerta(error.message, "danger");
    }
  }

  async function cargarFiltroCarreras() {
    try {
      const { carreras } = await api("/api/carreras");
      selectCarrera.innerHTML =
        '<option value="">Todas las carreras</option>' +
        carreras.map((c) => `<option value="${c.id}">${esc(c.nombre)}</option>`).join("");
      selectCarrera.value = estado.carrera;
    } catch (error) {
      mostrarAlerta("No se pudo cargar la lista de carreras para el filtro.", "warning");
    }
  }

  // ---- Eventos ----
  let temporizador;
  inputBuscar.addEventListener("input", () => {
    clearTimeout(temporizador); // espera a que dejes de escribir (300 ms)
    temporizador = setTimeout(() => {
      estado.q = inputBuscar.value.trim();
      estado.pagina = 1;
      cargarEstudiantes();
    }, 300);
  });

  selectCarrera.addEventListener("change", () => {
    estado.carrera = selectCarrera.value;
    estado.pagina = 1;
    cargarEstudiantes();
  });

  btnLimpiar.addEventListener("click", () => {
    inputBuscar.value = "";
    selectCarrera.value = "";
    Object.assign(estado, { q: "", carrera: "", pagina: 1 });
    cargarEstudiantes();
  });

  formFiltros.addEventListener("submit", (e) => e.preventDefault());

  paginacion.addEventListener("click", (e) => {
    const enlace = e.target.closest("[data-pagina]");
    if (!enlace) return;
    e.preventDefault();
    if (enlace.closest(".disabled")) return;
    estado.pagina = parseInt(enlace.dataset.pagina, 10);
    cargarEstudiantes();
  });

  // ---- Inicio ----
  inputBuscar.value = estado.q;
  cargarFiltroCarreras();
  cargarEstudiantes();
})();