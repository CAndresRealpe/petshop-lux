from datetime import datetime
from flask import Blueprint, flash, g, redirect, render_template, request, url_for

from ..db import get_db
from ..services import EMAIL_RE, buscar_productos, recordatorios

bp = Blueprint("main", __name__)


@bp.route("/")
def index():
    db = get_db()
    categorias = db.query("SELECT * FROM categorias ORDER BY id")
    destacados = buscar_productos(db, limite=6)
    tiendas = db.query("SELECT nombre_tienda, ciudad FROM usuarios WHERE rol='tienda' AND aprobado=1 ORDER BY id")
    urgentes = 0
    if g.user and g.user["rol"] == "cliente":
        urgentes = len([r for r in recordatorios(db, g.user["id"]) if r["estado"] != "ok"])
    return render_template("index.html", categorias=categorias, destacados=destacados,
                           tiendas=tiendas, urgentes=urgentes)


@bp.route("/contacto", methods=["GET", "POST"])
def contacto():
    form, errores = {}, {}
    if request.method == "POST":
        form = {k: (request.form.get(k) or "").strip() for k in ("nombre", "email", "mensaje")}
        if len(form["nombre"]) < 2:
            errores["nombre"] = "Escribe tu nombre."
        if not EMAIL_RE.match(form["email"]):
            errores["email"] = "Escribe un correo válido."
        if len(form["mensaje"]) < 10:
            errores["mensaje"] = "El mensaje debe tener al menos 10 caracteres."
        if not errores:
            get_db().insert("INSERT INTO mensajes (nombre,email,mensaje,creado) VALUES (?,?,?,?)",
                            (form["nombre"], form["email"], form["mensaje"][:1000],
                             datetime.now().strftime("%Y-%m-%d %H:%M")))
            flash("¡Mensaje enviado! Te responderemos pronto 💌", "success")
            return redirect(url_for("main.contacto"))  # patrón POST → redirect → GET
        flash("Revisa los campos marcados.", "danger")
    return render_template("contacto.html", form=form, errores=errores)
