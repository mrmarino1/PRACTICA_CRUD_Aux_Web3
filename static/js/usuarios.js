/* Usuarios (solo admin): lista y alta por la API JSON. La baja usa el modal compartido. */
(() => {
  const tabla = document.getElementById("tablaUsuarios");
  const form = document.getElementById("formUsuario");
  if (!tabla || !form) return;

  const YO = tabla.dataset.yo || "";
  const boton = form.querySelector('[type="submit"]');
  const textoBoton = boton.innerHTML;

  function filaUsuario(u, i) {
    const esYo = u.username === YO;
    const accion = esYo
      ? '<span class="text-muted small"><i class="bi bi-person-check me-1"></i>Tu sesión</span>'
      : `<button type="button" class="btn btn-sm btn-outline-danger"
           data-eliminar-url="/usuarios/${u.id}/eliminar" data-eliminar-nombre="${esc(u.username)}"
           data-bs-toggle="tooltip" title="Eliminar" aria-label="Eliminar">
           <i class="bi bi-trash3"></i></button>`;

    return `<tr class="fila-animada" style="animation-delay:${i * 40}ms">
      <td>
        <div class="d-flex align-items-center gap-2">
          ${avatarIniciales(u.username.charAt(0), u.username.charAt(1))}
          <span class="fw-semibold">${esc(u.username)}</span>
          ${esYo ? '<span class="badge badge-conteo">tú</span>' : ""}
        </div>
      </td>
      <td><span class="badge badge-rol-${esc(u.rol)}">${esc(u.rol)}</span></td>
      <td class="text-end text-nowrap">${accion}</td>
    </tr>`;
  }

  async function cargarUsuarios() {
    tabla.innerHTML = filasEsqueleto(3);
    try {
      const { usuarios } = await api("/api/usuarios");
      tabla.innerHTML = usuarios.length
        ? usuarios.map(filaUsuario).join("")
        : filaVacia(3, "people", "Aún no hay usuarios.");
      activarTooltips(tabla);
    } catch (error) {
      tabla.innerHTML = filaVacia(3, "exclamation-octagon", "No se pudo cargar la lista de usuarios.");
      mostrarAlerta(error.message, "danger");
    }
  }

  function limpiarErrores() {
    form.querySelectorAll(".is-invalid").forEach((el) => el.classList.remove("is-invalid"));
    form.querySelectorAll("[data-error-de]").forEach((el) => { el.textContent = ""; });
  }

  function marcarErrores(errores) {
    Object.entries(errores || {}).forEach(([campo, mensaje]) => {
      const input = form.elements[campo];
      const aviso = form.querySelector(`[data-error-de="${campo}"]`);
      if (input) input.classList.add("is-invalid");
      if (aviso) aviso.textContent = mensaje;
    });
    const primero = form.querySelector(".is-invalid");
    if (primero) primero.focus();
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    limpiarErrores();

    const cuerpo = {
      username: form.elements.username.value.trim(),
      password: form.elements.password.value,
      rol: form.elements.rol.value,
    };

    boton.disabled = true;
    boton.innerHTML =
      '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Creando…';

    try {
      const resp = await fetch("/api/usuarios", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify(cuerpo),
      });
      const datos = await resp.json().catch(() => ({}));

      if (!resp.ok) {
        marcarErrores(datos.errores);
        const tipo = resp.status === 409 ? "warning" : "danger";
        mostrarAlerta(datos.mensaje || `No se pudo crear el usuario (error ${resp.status}).`, tipo);
        return;
      }

      mostrarAlerta(datos.mensaje, "success");
      form.reset();
      cargarUsuarios();
    } catch (error) {
      mostrarAlerta("No se pudo conectar con el servidor.", "danger");
    } finally {
      boton.disabled = false;
      boton.innerHTML = textoBoton;
    }
  });

  cargarUsuarios();
})();