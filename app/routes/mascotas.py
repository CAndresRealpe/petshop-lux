from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from ..auth_utils import login_required, roles_required
from ..db import get_db
from ..services import recordatorios, validar_mascota

bp = Blueprint("mascotas", __name__)


@bp.route("/mascotas")
@roles_required("cliente")
def lista():
    mascotas = get_db().query("SELECT * FROM mascotas WHERE usuario_id = ? ORDER BY id", (g.user["id"],))
    return render_template("mascotas/lista.html", mascotas=mascotas)


@bp.route("/mascotas/nueva", methods=["GET", "POST"])
@roles_required("cliente")
def nueva():
    form, errores = {"especie": "Perro"}, {}
    if request.method == "POST":
        form = request.form.to_dict()
        limpio, errores = validar_mascota(form)
        if not errores:
            get_db().insert("INSERT INTO mascotas (usuario_id,nombre,especie,raza,edad,peso_kg) VALUES (?,?,?,?,?,?)",
                            (g.user["id"], limpio["nombre"], limpio["especie"], limpio["raza"],
                             limpio["edad"], limpio["peso_kg"]))
            flash(f"¡{limpio['nombre']} fue agregado a tu familia! 🐾", "success")
            return redirect(url_for("mascotas.lista"))
        flash("Revisa los campos marcados.", "danger")
    return render_template("mascotas/form.html", form=form, errores=errores, editar=False)


def _mia(id):
    m = get_db().one("SELECT * FROM mascotas WHERE id = ? AND usuario_id = ?", (id, g.user["id"]))
    if not m:
        abort(404)
    return m


@bp.route("/mascotas/<int:id>/editar", methods=["GET", "POST"])
@roles_required("cliente")
def editar(id):
    m = _mia(id)
    form, errores = dict(m), {}
    if request.method == "POST":
        form = request.form.to_dict()
        limpio, errores = validar_mascota(form)
        if not errores:
            get_db().execute("UPDATE mascotas SET nombre=?, especie=?, raza=?, edad=?, peso_kg=? WHERE id=?",
                             (limpio["nombre"], limpio["especie"], limpio["raza"], limpio["edad"],
                              limpio["peso_kg"], id))
            flash("Datos actualizados ✅", "success")
            return redirect(url_for("mascotas.lista"))
        flash("Revisa los campos marcados.", "danger")
    return render_template("mascotas/form.html", form=form, errores=errores, editar=True, id=id)


@bp.route("/mascotas/<int:id>/eliminar", methods=["POST"])
@roles_required("cliente")
def eliminar(id):
    m = _mia(id)
    get_db().execute("DELETE FROM mascotas WHERE id = ?", (id,))
    flash(f"{m['nombre']} fue eliminado.", "info")
    return redirect(url_for("mascotas.lista"))


@bp.route("/recordatorios")
@login_required
def avisos():
    lista = recordatorios(get_db(), g.user["id"])
    return render_template("mascotas/recordatorios.html", lista=lista)
