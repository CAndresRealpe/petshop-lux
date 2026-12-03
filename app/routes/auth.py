from datetime import datetime
from flask import Blueprint, flash, g, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash

from ..auth_utils import destino_seguro, login_required
from ..db import get_db
from ..services import EMAIL_RE

bp = Blueprint("auth", __name__)


@bp.route("/registro", methods=["GET", "POST"])
def registro():
    form, errores = {"rol": "cliente"}, {}
    if request.method == "POST":
        form = {k: (request.form.get(k) or "").strip() for k in
                ("nombre", "email", "rol", "nombre_tienda", "ciudad")}
        password = request.form.get("password", "")
        db = get_db()
        if len(form["nombre"]) < 3:
            errores["nombre"] = "Escribe tu nombre completo."
        form["email"] = form["email"].lower()
        if not EMAIL_RE.match(form["email"]):
            errores["email"] = "Correo no válido."
        elif db.one("SELECT id FROM usuarios WHERE email = ?", (form["email"],)):
            errores["email"] = "Ese correo ya está registrado."
        if len(password) < 8 or not any(c.isdigit() for c in password):
            errores["password"] = "Mínimo 8 caracteres e incluir un número."
        if form["rol"] not in ("cliente", "tienda"):
            form["rol"] = "cliente"  # nadie puede auto-registrarse como admin
        if form["rol"] == "tienda" and len(form["nombre_tienda"]) < 3:
            errores["nombre_tienda"] = "Escribe el nombre de tu tienda."
        if not errores:
            aprobado = 1 if form["rol"] == "cliente" else 0
            uid = db.insert(
                "INSERT INTO usuarios (nombre,email,password_hash,rol,aprobado,nombre_tienda,ciudad,creado) VALUES (?,?,?,?,?,?,?,?)",
                (form["nombre"], form["email"], generate_password_hash(password, method="pbkdf2:sha256"), form["rol"], aprobado,
                 form["nombre_tienda"] or None, form["ciudad"] or None, datetime.now().strftime("%Y-%m-%d %H:%M")))
            session.clear()
            session["user_id"] = uid
            if aprobado:
                flash("¡Cuenta creada! Bienvenido a PetShop Lux 🐾", "success")
                return redirect(url_for("mascotas.nueva"))
            flash("Tu tienda quedó pendiente de aprobación por el administrador.", "info")
            return redirect(url_for("auth.cuenta"))
        flash("Revisa los campos marcados.", "danger")
    return render_template("auth/registro.html", form=form, errores=errores)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = (request.form.get("email") or "").strip().lower()
        user = get_db().one("SELECT * FROM usuarios WHERE email = ?", (email,))
        if user and check_password_hash(user["password_hash"], request.form.get("password", "")):
            siguiente = request.form.get("next")
            session.clear()
            session["user_id"] = user["id"]
            flash(f"¡Hola de nuevo, {user['nombre'].split()[0]}! 👋", "success")
            return redirect(destino_seguro(siguiente, url_for("main.index")))
        flash("Correo o contraseña incorrectos.", "danger")
    return render_template("auth/login.html", next=request.args.get("next", ""))


@bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Sesión cerrada. ¡Hasta pronto!", "info")
    return redirect(url_for("main.index"))


@bp.route("/cuenta")
@login_required
def cuenta():
    db = get_db()
    mascotas = db.query("SELECT * FROM mascotas WHERE usuario_id = ?", (g.user["id"],))
    pedidos = db.one("SELECT COUNT(*) AS n FROM pedidos WHERE usuario_id = ?", (g.user["id"],))["n"]
    return render_template("auth/cuenta.html", mascotas=mascotas, n_pedidos=pedidos)
