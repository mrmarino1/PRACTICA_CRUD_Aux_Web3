/* Formularios: spinner al guardar, contador de caracteres y foco en el error */

document.querySelectorAll("form[data-formulario]").forEach((form) => {
  form.addEventListener("submit", () => {
    const boton = form.querySelector('[type="submit"]');
    if (!boton) return;
    boton.disabled = true;
    boton.innerHTML =
      '<span class="spinner-border spinner-border-sm me-2" aria-hidden="true"></span>Guardando…';
  });
});

document.querySelectorAll("[data-contador-para]").forEach((div) => {
  const input = document.getElementById(div.dataset.contadorPara);
  if (!input) return;
  const actualizar = () => { div.textContent = `${input.value.length}/${input.maxLength}`; };
  input.addEventListener("input", actualizar);
  actualizar();
});

const primerError = document.querySelector(".is-invalid");
if (primerError) primerError.focus();