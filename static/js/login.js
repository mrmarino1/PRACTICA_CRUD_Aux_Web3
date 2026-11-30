/* Página de login: envía las credenciales y deja la sesión en una cookie HttpOnly */
(() => {
  const form = document.getElementById("formLogin");
  if (!form) return;

  const inputUsuario = document.getElementById("username");
  const inputPassword = document.getElementById("password");
  const errorLogin = document.getElementById("errorLogin");
  const boton = form.querySelector('[type="submit"]');
  const textoBoton = boton.innerHTML;

  function mostrarError(mensaje) {
    errorLogin.textContent = mensaje;
    errorLogin.hidden = false;
    mostrarAlerta(mensaje, "danger");
  }

  // Ojo para ver u ocultar la contraseña
  document.getElementById("verPassword").addEventListener("click", (e) => {
    const visible = inputPassword.type === "text";
    inputPassword.type = visible ? "password" : "text";
    e.currentTarget.innerHTML = `<i class="bi bi-eye${visible ? "" : "-slash"}"></i>`;
    e.currentTarget.setAttribute("aria-label", visible ? "Mostrar contraseña" : "Ocultar contraseña");
    inputPassword.focus();
  });

  // Mensaje al llegar desde "Salir"
  if (new URLSearchParams(location.search).has("salio")) {
    mostrarAlerta("Cerraste sesión correctamente.", "success");
    history.replaceState(null, "", location.pathname);
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    errorLogin.hidden = true;
    inputUsuario.classList.remove("is-invalid");
    inputPassword.classList.remove("is-invalid");

    const username = inputUsuario.value.trim();
    const password = inputPassword.value;

    if (!username || !password) {
      if (!username) inputUsuario.classList.add("is-invalid");
      if (!password) inputPassword.classList.add("is-invalid");
      mostrarError("Escribe tu usuario y tu contraseña.");
      return;
    }

    boton.disabled = true;
    boton.innerHTML =
      '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Entrando…';

    try {
      const resp = await fetch("/login", {
        method: "POST",
        headers: { "Content-Type": "application/json", Accept: "application/json" },
        body: JSON.stringify({ username, password }),
      });
      const datos = await resp.json().catch(() => ({}));
      if (!resp.ok) throw new Error(datos.mensaje || "No se pudo iniciar sesión.");

      // El mensaje de bienvenida se muestra en la página a la que vamos
      try {
        sessionStorage.setItem(
          "mensajeInicio",
          JSON.stringify(["success", `Bienvenido, ${datos.username} (${datos.rol}).`])
        );
      } catch (_) { /* sin almacenamiento: no pasa nada */ }

      location.href = form.dataset.siguiente || "/carreras";
    } catch (error) {
      inputPassword.classList.add("is-invalid");
      mostrarError(error.message);
      inputPassword.value = "";
      inputPassword.focus();
      boton.disabled = false;
      boton.innerHTML = textoBoton;
    }
  });
})();
