"""Lógica de negocio reutilizable (validaciones, recompra, consultas comunes)."""
import re
from datetime import date, timedelta

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")

PRODUCTO_SQL = """
SELECT p.*, c.nombre AS categoria, c.color AS color,
       u.nombre_tienda AS tienda
FROM productos p
JOIN categorias c ON c.id = p.categoria_id
JOIN usuarios u ON u.id = p.tienda_id
"""


def buscar_productos(db, q="", categoria="", limite=60):
    sql, params, filtros = PRODUCTO_SQL, [], []
    if q:
        filtros.append("(LOWER(p.nombre) LIKE ? OR LOWER(p.descripcion) LIKE ?)")
        params += [f"%{q.lower()}%"] * 2
    if categoria:
        filtros.append("c.id = ?")
        params.append(int(categoria))
    if filtros:
        sql += " WHERE " + " AND ".join(filtros)
    sql += " ORDER BY p.ventas DESC, p.id LIMIT ?"
    params.append(limite)
    return db.query(sql, tuple(params))


# ---------- Recompra ----------
def dias_recompra(categoria, dias_base, peso_kg):
    """Alimento: a más peso, antes se acaba. Resto: días fijos por categoría."""
    if not dias_base:
        return None
    if categoria == "Alimento" and peso_kg:
        return max(7, min(60, round(dias_base * 10 / max(float(peso_kg), 2))))
    return dias_base


def fecha_recompra(categoria, dias_base, peso_kg, desde=None):
    d = dias_recompra(categoria, dias_base, peso_kg)
    if d is None:
        return None
    return ((desde or date.today()) + timedelta(days=d)).isoformat()


def recordatorios(db, usuario_id):
    filas = db.query(
        """SELECT i.producto_id, i.mascota_id, i.nombre, i.fecha_recompra,
                  p.emoji, p.precio, p.stock, m.nombre AS mascota, m.especie
           FROM pedido_items i
           JOIN pedidos o ON o.id = i.pedido_id
           JOIN productos p ON p.id = i.producto_id
           LEFT JOIN mascotas m ON m.id = i.mascota_id
           WHERE o.usuario_id = ? AND i.fecha_recompra IS NOT NULL
           ORDER BY o.id DESC""", (usuario_id,))
    vistos, salida = set(), []
    for r in filas:
        clave = (r["producto_id"], r["mascota_id"])
        if clave in vistos:
            continue
        vistos.add(clave)
        r["dias"] = (date.fromisoformat(r["fecha_recompra"]) - date.today()).days
        r["estado"] = "vencido" if r["dias"] < 0 else "pronto" if r["dias"] <= 7 else "ok"
        r["mascota_emoji"] = "🐱" if r["especie"] == "Gato" else "🐶"
        salida.append(r)
    return sorted(salida, key=lambda r: r["dias"])


# ---------- Validaciones (las usan los formularios y la API) ----------
def _entero(valor):
    try:
        return int(str(valor).strip())
    except (ValueError, TypeError):
        return None


def validar_producto(datos, db):
    errores = {}
    nombre = (datos.get("nombre") or "").strip()
    if len(nombre) < 3 or len(nombre) > 80:
        errores["nombre"] = "El nombre debe tener entre 3 y 80 caracteres."
    precio = _entero(datos.get("precio"))
    if precio is None or not 100 <= precio <= 10_000_000:
        errores["precio"] = "Escribe un precio válido en pesos (ej: 35000)."
    stock = _entero(datos.get("stock"))
    if stock is None or not 0 <= stock <= 9999:
        errores["stock"] = "El stock debe ser un número entre 0 y 9999."
    cat = _entero(datos.get("categoria_id"))
    if cat is None or not db.one("SELECT id FROM categorias WHERE id = ?", (cat,)):
        errores["categoria_id"] = "Selecciona una categoría."
    limpio = {"nombre": nombre, "descripcion": (datos.get("descripcion") or "").strip()[:400],
              "precio": precio, "stock": stock, "categoria_id": cat,
              "emoji": (datos.get("emoji") or "🐾").strip()[:4] or "🐾"}
    return limpio, errores


def validar_mascota(datos):
    errores = {}
    nombre = (datos.get("nombre") or "").strip()
    if len(nombre) < 2 or len(nombre) > 30:
        errores["nombre"] = "Escribe el nombre de tu mascota (2 a 30 letras)."
    especie = datos.get("especie")
    if especie not in ("Perro", "Gato"):
        errores["especie"] = "Selecciona perro o gato."
    edad, peso = _entero(datos.get("edad")), None
    if edad is None or not 0 <= edad <= 30:
        errores["edad"] = "Edad en años entre 0 y 30."
    try:
        peso = float(str(datos.get("peso_kg", "")).replace(",", "."))
        if not 0.3 <= peso <= 100:
            raise ValueError
    except ValueError:
        errores["peso_kg"] = "Peso en kg entre 0,3 y 100."
    limpio = {"nombre": nombre, "especie": especie, "raza": (datos.get("raza") or "").strip()[:40],
              "edad": edad, "peso_kg": peso}
    return limpio, errores
