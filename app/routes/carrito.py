from datetime import datetime
from flask import Blueprint, abort, flash, g, redirect, render_template, request, session, url_for

from ..auth_utils import destino_seguro, login_required, roles_required
from ..db import get_db
from ..services import PRODUCTO_SQL, fecha_recompra

bp = Blueprint("carrito", __name__)

METODOS = ["Nequi (simulado)", "Tarjeta (simulada)", "Contraentrega"]


def detalle_carrito():
    """Convierte {id: cantidad} de la sesión en filas con producto, cantidad y subtotal."""
    carrito = session.get("cart", {})
    items, total = [], 0
    for pid, cant in carrito.items():
        p = get_db().one(PRODUCTO_SQL + " WHERE p.id = ?", (int(pid),))
        if not p:
            continue
        p["cantidad"] = cant
        p["subtotal"] = p["precio"] * cant
        total += p["subtotal"]
        items.append(p)
    return items, total


@bp.route("/carrito")
def ver():
    items, total = detalle_carrito()
    return render_template("carrito/ver.html", items=items, total=total)


@bp.route("/carrito/agregar/<int:id>", methods=["POST"])
def agregar(id):
    p = get_db().one("SELECT id, nombre, stock FROM productos WHERE id = ?", (id,))
    if not p:
        abort(404)
    try:
        cant = max(1, min(20, int(request.form.get("cantidad", 1))))
    except ValueError:
        cant = 1
    carrito = session.get("cart", {})
    nueva = carrito.get(str(id), 0) + cant
    if nueva > p["stock"]:
        flash(f"Solo quedan {p['stock']} unidades de {p['nombre']}.", "warning")
    else:
        carrito[str(id)] = nueva
        session["cart"] = carrito
        flash(f"{p['nombre']} agregado al carrito 🛍️", "success")
    return redirect(destino_seguro(request.form.get("next"), url_for("carrito.ver")))


@bp.route("/carrito/actualizar/<int:id>", methods=["POST"])
def actualizar(id):
    carrito = session.get("cart", {})
    clave, accion = str(id), request.form.get("accion")
    if clave in carrito:
        stock = get_db().one("SELECT stock FROM productos WHERE id = ?", (id,))["stock"]
        if accion == "mas" and carrito[clave] < stock:
            carrito[clave] += 1
        elif accion == "menos":
            carrito[clave] -= 1
        elif accion == "quitar":
            carrito[clave] = 0
        if carrito[clave] <= 0:
            del carrito[clave]
        session["cart"] = carrito
    return redirect(url_for("carrito.ver"))


@bp.route("/checkout", methods=["GET", "POST"])
@roles_required("cliente")
def checkout():
    db = get_db()
    items, total = detalle_carrito()
    if not items:
        flash("Tu carrito está vacío.", "info")
        return redirect(url_for("productos.lista"))
    mascotas = db.query("SELECT * FROM mascotas WHERE usuario_id = ?", (g.user["id"],))
    form, errores = {"metodo": METODOS[0]}, {}
    if request.method == "POST":
        form = request.form.to_dict()
        direccion = (form.get("direccion") or "").strip()
        if len(direccion) < 8:
            errores["direccion"] = "Escribe una dirección de entrega completa."
        if form.get("metodo") not in METODOS:
            errores["metodo"] = "Selecciona un método de pago."
        mascota_id = int(form["mascota_id"]) if (form.get("mascota_id") or "").isdigit() else None
        if mascota_id and not any(m["id"] == mascota_id for m in mascotas):
            mascota_id = None
        for it in items:
            if it["cantidad"] > it["stock"]:
                errores["stock"] = f"Ya no hay suficiente stock de {it['nombre']}."
        if not errores:
            try:
                pid = db.insert(
                    "INSERT INTO pedidos (usuario_id,total,estado,direccion,metodo_pago,creado) VALUES (?,?,?,?,?,?)",
                    (g.user["id"], total, "Confirmado", direccion, form["metodo"],
                     datetime.now().strftime("%Y-%m-%d %H:%M")), commit=False)
                masc = next((m for m in mascotas if m["id"] == mascota_id), None)
                cat_dias = {c["id"]: c for c in db.query("SELECT * FROM categorias")}
                for it in items:
                    cat = cat_dias[it["categoria_id"]]
                    fecha = fecha_recompra(cat["nombre"], cat["dias_duracion"], masc["peso_kg"] if masc else None) if masc else None
                    db.insert("INSERT INTO pedido_items (pedido_id,producto_id,mascota_id,nombre,cantidad,precio_unit,fecha_recompra) VALUES (?,?,?,?,?,?,?)",
                              (pid, it["id"], mascota_id, it["nombre"], it["cantidad"], it["precio"], fecha), commit=False)
                    db.execute("UPDATE productos SET stock = stock - ?, ventas = ventas + ? WHERE id = ?",
                               (it["cantidad"], it["cantidad"], it["id"]), commit=False)
                db.commit()
            except Exception:
                db.rollback()
                flash("No pudimos procesar el pedido. Inténtalo de nuevo.", "danger")
                return redirect(url_for("carrito.checkout"))
            session.pop("cart", None)
            flash("¡Pedido confirmado! 🎉 (pago simulado)", "success")
            return redirect(url_for("carrito.pedido", id=pid))
        flash(errores.get("stock", "Revisa los campos marcados."), "danger")
    return render_template("carrito/checkout.html", items=items, total=total, mascotas=mascotas,
                           form=form, errores=errores, metodos=METODOS)


@bp.route("/pedidos")
@login_required
def pedidos():
    filas = get_db().query("SELECT * FROM pedidos WHERE usuario_id = ? ORDER BY id DESC", (g.user["id"],))
    return render_template("carrito/pedidos.html", pedidos=filas)


@bp.route("/pedidos/<int:id>")
@login_required
def pedido(id):
    db = get_db()
    ped = db.one("SELECT * FROM pedidos WHERE id = ?", (id,))
    if not ped or (ped["usuario_id"] != g.user["id"] and g.user["rol"] != "admin"):
        abort(404)
    items = db.query("""SELECT i.*, p.emoji, m.nombre AS mascota FROM pedido_items i
                        LEFT JOIN productos p ON p.id = i.producto_id
                        LEFT JOIN mascotas m ON m.id = i.mascota_id WHERE i.pedido_id = ?""", (id,))
    return render_template("carrito/pedido.html", p=ped, items=items)
