from flask import Blueprint, abort, render_template, request

from ..db import get_db
from ..services import PRODUCTO_SQL, buscar_productos

bp = Blueprint("productos", __name__, url_prefix="/productos")


@bp.route("/")
def lista():
    db = get_db()
    q = (request.args.get("q") or "").strip()
    categoria = request.args.get("categoria", "")
    categoria = categoria if categoria.isdigit() else ""
    productos = buscar_productos(db, q, categoria)
    categorias = db.query("SELECT * FROM categorias ORDER BY id")
    return render_template("productos/lista.html", productos=productos, categorias=categorias,
                           q=q, categoria=categoria)


@bp.route("/<int:id>")
def detalle(id):
    db = get_db()
    producto = db.one(PRODUCTO_SQL + " WHERE p.id = ?", (id,))
    if not producto:
        abort(404)
    relacionados = db.query(PRODUCTO_SQL + " WHERE p.categoria_id = ? AND p.id != ? LIMIT 4",
                            (producto["categoria_id"], id))
    return render_template("productos/detalle.html", p=producto, relacionados=relacionados)
