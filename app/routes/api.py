"""API REST sencilla en JSON.
GET  /api/productos           lista (filtros ?q= & ?categoria=)
GET  /api/productos/<id>      un producto
GET  /api/categorias          categorías
POST /api/productos           crea producto (requiere sesión de tienda/admin, body JSON)"""
from datetime import datetime
from flask import Blueprint, g, jsonify, request

from ..db import get_db
from ..services import PRODUCTO_SQL, buscar_productos, validar_producto

bp = Blueprint("api", __name__, url_prefix="/api")


def _json(p):
    return {"id": p["id"], "nombre": p["nombre"], "descripcion": p["descripcion"], "precio": p["precio"],
            "stock": p["stock"], "emoji": p["emoji"], "categoria": p["categoria"], "color": p["color"],
            "tienda": p["tienda"], "rating": p["rating"]}


@bp.get("/productos")
def listar():
    cat = request.args.get("categoria", "")
    filas = buscar_productos(get_db(), (request.args.get("q") or "").strip(), cat if cat.isdigit() else "")
    return jsonify([_json(p) for p in filas])


@bp.get("/productos/<int:id>")
def obtener(id):
    p = get_db().one(PRODUCTO_SQL + " WHERE p.id = ?", (id,))
    if not p:
        return jsonify({"error": "Producto no encontrado"}), 404
    return jsonify(_json(p))


@bp.get("/categorias")
def categorias():
    return jsonify(get_db().query("SELECT id, nombre, emoji FROM categorias ORDER BY id"))


@bp.post("/productos")
def crear():
    if not g.get("user"):
        return jsonify({"error": "Debes iniciar sesión"}), 401
    if g.user["rol"] not in ("admin", "tienda") or (g.user["rol"] == "tienda" and not g.user["aprobado"]):
        return jsonify({"error": "No tienes permiso para crear productos"}), 403
    datos = request.get_json(silent=True)
    if not isinstance(datos, dict):
        return jsonify({"error": "Envía un JSON válido (Content-Type: application/json)"}), 400
    db = get_db()
    limpio, errores = validar_producto(datos, db)
    if errores:
        return jsonify({"error": "Datos inválidos", "detalles": errores}), 400
    nuevo = db.insert("""INSERT INTO productos (nombre,descripcion,precio,stock,emoji,categoria_id,tienda_id,creado)
                         VALUES (?,?,?,?,?,?,?,?)""",
                      (limpio["nombre"], limpio["descripcion"], limpio["precio"], limpio["stock"], limpio["emoji"],
                       limpio["categoria_id"], g.user["id"], datetime.now().strftime("%Y-%m-%d %H:%M")))
    return jsonify(_json(db.one(PRODUCTO_SQL + " WHERE p.id = ?", (nuevo,)))), 201
