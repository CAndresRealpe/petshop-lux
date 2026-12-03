from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..auth_utils import roles_required
from ..db import get_db
from ..services import validar_producto
from datetime import datetime

bp = Blueprint("admin", __name__, url_prefix="/admin")
ESTADOS = ["Confirmado", "En camino", "Entregado", "Cancelado"]


def _es_admin():
    return g.user["rol"] == "admin"


def _tienda_activa():
    return _es_admin() or g.user["aprobado"] == 1


@bp.route("/")
@roles_required("admin", "tienda")
def panel():
    db = get_db()
    if _es_admin():
        stats = {
            "ventas": db.one("SELECT COALESCE(SUM(total),0) AS n FROM pedidos WHERE estado != 'Cancelado'")["n"],
            "pedidos": db.one("SELECT COUNT(*) AS n FROM pedidos")["n"],
            "productos": db.one("SELECT COUNT(*) AS n FROM productos")["n"],
            "clientes": db.one("SELECT COUNT(*) AS n FROM usuarios WHERE rol='cliente'")["n"],
            "pendientes": db.one("SELECT COUNT(*) AS n FROM usuarios WHERE rol='tienda' AND aprobado=0")["n"],
            "mensajes": db.one("SELECT COUNT(*) AS n FROM mensajes")["n"],
        }
    else:
        uid = g.user["id"]
        stats = {
            "ventas": db.one("""SELECT COALESCE(SUM(i.cantidad*i.precio_unit),0) AS n FROM pedido_items i
                                JOIN productos p ON p.id=i.producto_id WHERE p.tienda_id=?""", (uid,))["n"],
            "pedidos": db.one("""SELECT COUNT(DISTINCT i.pedido_id) AS n FROM pedido_items i
                                 JOIN productos p ON p.id=i.producto_id WHERE p.tienda_id=?""", (uid,))["n"],
            "productos": db.one("SELECT COUNT(*) AS n FROM productos WHERE tienda_id=?", (uid,))["n"],
            "bajo_stock": db.one("SELECT COUNT(*) AS n FROM productos WHERE tienda_id=? AND stock<=5", (uid,))["n"],
        }
    return render_template("admin/panel.html", stats=stats)


# ---------------- CRUD de productos ----------------
@bp.route("/productos")
@roles_required("admin", "tienda")
def productos():
    sql = """SELECT p.*, c.nombre AS categoria, u.nombre_tienda AS tienda FROM productos p
             JOIN categorias c ON c.id=p.categoria_id JOIN usuarios u ON u.id=p.tienda_id"""
    if _es_admin():
        filas = get_db().query(sql + " ORDER BY p.id DESC")
    else:
        filas = get_db().query(sql + " WHERE p.tienda_id = ? ORDER BY p.id DESC", (g.user["id"],))
    return render_template("admin/productos.html", productos=filas)


def _propio_o_404(id):
    p = get_db().one("SELECT * FROM productos WHERE id = ?", (id,))
    if not p or (not _es_admin() and p["tienda_id"] != g.user["id"]):
        abort(404)
    return p


@bp.route("/productos/nuevo", methods=["GET", "POST"])
@roles_required("admin", "tienda")
def producto_nuevo():
    if not _tienda_activa():
        flash("Tu tienda aún no ha sido aprobada por el administrador.", "warning")
        return redirect(url_for("admin.panel"))
    db = get_db()
    form, errores = {"stock": 10, "emoji": "🐾"}, {}
    if request.method == "POST":
        form = request.form.to_dict()
        limpio, errores = validar_producto(form, db)
        if not errores:
            db.insert("""INSERT INTO productos (nombre,descripcion,precio,stock,emoji,categoria_id,tienda_id,creado)
                         VALUES (?,?,?,?,?,?,?,?)""",
                      (limpio["nombre"], limpio["descripcion"], limpio["precio"], limpio["stock"], limpio["emoji"],
                       limpio["categoria_id"], g.user["id"], datetime.now().strftime("%Y-%m-%d %H:%M")))
            flash("Producto creado ✅", "success")
            return redirect(url_for("admin.productos"))
        flash("Revisa los campos marcados.", "danger")
    categorias = db.query("SELECT * FROM categorias ORDER BY id")
    return render_template("admin/producto_form.html", form=form, errores=errores,
                           categorias=categorias, editar=False)


@bp.route("/productos/<int:id>/editar", methods=["GET", "POST"])
@roles_required("admin", "tienda")
def producto_editar(id):
    db = get_db()
    p = _propio_o_404(id)
    form, errores = dict(p), {}
    if request.method == "POST":
        form = request.form.to_dict()
        limpio, errores = validar_producto(form, db)
        if not errores:
            db.execute("""UPDATE productos SET nombre=?, descripcion=?, precio=?, stock=?, emoji=?, categoria_id=?
                          WHERE id=?""",
                       (limpio["nombre"], limpio["descripcion"], limpio["precio"], limpio["stock"],
                        limpio["emoji"], limpio["categoria_id"], id))
            flash("Producto actualizado ✅", "success")
            return redirect(url_for("admin.productos"))
        flash("Revisa los campos marcados.", "danger")
    categorias = db.query("SELECT * FROM categorias ORDER BY id")
    return render_template("admin/producto_form.html", form=form, errores=errores,
                           categorias=categorias, editar=True, id=id)


@bp.route("/productos/<int:id>/eliminar", methods=["POST"])
@roles_required("admin", "tienda")
def producto_eliminar(id):
    p = _propio_o_404(id)
    get_db().execute("DELETE FROM productos WHERE id = ?", (id,))
    flash(f"«{p['nombre']}» eliminado.", "info")
    return redirect(url_for("admin.productos"))


# ---------------- Pedidos ----------------
@bp.route("/pedidos")
@roles_required("admin", "tienda")
def pedidos():
    db = get_db()
    if _es_admin():
        peds = db.query("""SELECT o.*, u.nombre AS cliente FROM pedidos o
                           JOIN usuarios u ON u.id=o.usuario_id ORDER BY o.id DESC""")
    else:
        peds = db.query("""SELECT DISTINCT o.*, u.nombre AS cliente FROM pedidos o
                           JOIN usuarios u ON u.id=o.usuario_id
                           JOIN pedido_items i ON i.pedido_id=o.id
                           JOIN productos p ON p.id=i.producto_id
                           WHERE p.tienda_id=? ORDER BY o.id DESC""", (g.user["id"],))
    for o in peds:
        extra, params = ("", (o["id"],)) if _es_admin() else (" AND p.tienda_id = ?", (o["id"], g.user["id"]))
        o["items"] = db.query(f"""SELECT i.nombre, i.cantidad FROM pedido_items i
                                  LEFT JOIN productos p ON p.id=i.producto_id WHERE i.pedido_id=?{extra}""", params)
    return render_template("admin/pedidos.html", pedidos=peds, estados=ESTADOS)


@bp.route("/pedidos/<int:id>/estado", methods=["POST"])
@roles_required("admin", "tienda")
def pedido_estado(id):
    estado = request.form.get("estado")
    if estado not in ESTADOS:
        abort(400)
    db = get_db()
    if not _es_admin():
        propio = db.one("""SELECT 1 AS ok FROM pedido_items i JOIN productos p ON p.id=i.producto_id
                           WHERE i.pedido_id=? AND p.tienda_id=?""", (id, g.user["id"]))
        if not propio:
            abort(403)
    db.execute("UPDATE pedidos SET estado=? WHERE id=?", (estado, id))
    flash(f"Pedido #{id} → {estado}", "success")
    return redirect(url_for("admin.pedidos"))


# ---------------- Solo administrador ----------------
@bp.route("/usuarios")
@roles_required("admin")
def usuarios():
    filas = get_db().query("SELECT * FROM usuarios ORDER BY rol, id")
    return render_template("admin/usuarios.html", usuarios=filas)


@bp.route("/usuarios/<int:id>/aprobar", methods=["POST"])
@roles_required("admin")
def usuario_aprobar(id):
    db = get_db()
    u = db.one("SELECT * FROM usuarios WHERE id = ? AND rol = 'tienda'", (id,))
    if not u:
        abort(404)
    nuevo = 0 if u["aprobado"] else 1
    db.execute("UPDATE usuarios SET aprobado = ? WHERE id = ?", (nuevo, id))
    flash(f"{u['nombre_tienda']}: {'aprobada ✅' if nuevo else 'suspendida'}", "success")
    return redirect(url_for("admin.usuarios"))


@bp.route("/mensajes")
@roles_required("admin")
def mensajes():
    filas = get_db().query("SELECT * FROM mensajes ORDER BY id DESC")
    return render_template("admin/mensajes.html", mensajes=filas)
