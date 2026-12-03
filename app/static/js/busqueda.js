// Búsqueda en vivo: CONSUME la API REST propia (GET /api/productos) con fetch()
(function () {
  const input = document.getElementById("buscador");
  const lista = document.getElementById("lista");
  const conteo = document.getElementById("conteo");
  const csrf = document.querySelector('meta[name="csrf"]').content;
  const cop = n => "$" + Number(n).toLocaleString("es-CO");
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  let timer;

  function tarjeta(p) {
    const tag = p.stock === 0 ? '<em class="tag out">Agotado</em>' : p.stock <= 5 ? `<em class="tag warn">¡Últimas ${p.stock}!</em>` : "";
    return `<article class="pcard">
      <a class="pcard-img" href="/productos/${p.id}" style="background:${esc(p.color)}"><span>${esc(p.emoji)}</span>${tag}</a>
      <div class="pcard-body"><small>${esc(p.categoria)}</small>
        <h3><a href="/productos/${p.id}">${esc(p.nombre)}</a></h3>
        <div class="rating">★ ${p.rating.toFixed(1)}</div>
        <div class="pcard-foot"><strong>${cop(p.precio)}</strong>
          <form method="post" action="/carrito/agregar/${p.id}">
            <input type="hidden" name="csrf_token" value="${csrf}"><input type="hidden" name="next" value="/productos/">
            <button class="btn-add" aria-label="Agregar al carrito" ${p.stock === 0 ? "disabled" : ""}>+</button>
          </form></div></div></article>`;
  }

  async function buscar() {
    const params = new URLSearchParams({ q: input.value.trim(), categoria: input.dataset.categoria || "" });
    try {
      const r = await fetch("/api/productos?" + params);
      const datos = await r.json();
      lista.innerHTML = datos.length ? datos.map(tarjeta).join("") : '<p class="muted">No encontramos productos 🐾</p>';
      conteo.textContent = `${datos.length} producto${datos.length === 1 ? "" : "s"}`;
    } catch (e) { conteo.textContent = "No se pudo conectar con el servidor."; }
  }
  input.addEventListener("input", () => { clearTimeout(timer); timer = setTimeout(buscar, 250); });
})();
