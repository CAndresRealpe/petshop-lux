// Utilidades generales de la interfaz
document.addEventListener("DOMContentLoaded", () => {
  // Los avisos desaparecen solos
  document.querySelectorAll(".toast").forEach((t, i) =>
    setTimeout(() => { t.style.transition = "opacity .5s"; t.style.opacity = 0; setTimeout(() => t.remove(), 500); }, 4000 + i * 500));
  // Confirmación antes de eliminar
  document.querySelectorAll("form[data-confirm]").forEach(f =>
    f.addEventListener("submit", e => { if (!confirm(f.dataset.confirm)) e.preventDefault(); }));
  // Registro: mostrar campos de tienda solo si el rol es tienda
  const campos = document.getElementById("campos-tienda");
  if (campos) document.querySelectorAll('input[name="rol"]').forEach(r =>
    r.addEventListener("change", () => { campos.hidden = r.value !== "tienda" || !r.checked; }));
});
