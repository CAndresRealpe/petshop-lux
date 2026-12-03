from functools import wraps
from flask import abort, flash, g, redirect, request, url_for


def login_required(f):
    @wraps(f)
    def envoltura(*a, **kw):
        if not g.get("user"):
            flash("Inicia sesión para continuar.", "warning")
            return redirect(url_for("auth.login", next=request.path))
        return f(*a, **kw)
    return envoltura


def roles_required(*roles):
    """Autorización: solo deja pasar a los roles indicados; a los demás les responde 403."""
    def decorador(f):
        @wraps(f)
        @login_required
        def envoltura(*a, **kw):
            if g.user["rol"] not in roles:
                abort(403)
            return f(*a, **kw)
        return envoltura
    return decorador


def destino_seguro(url, defecto):
    """Evita 'open redirect': solo rutas internas."""
    return url if url and url.startswith("/") and not url.startswith("//") else defecto
