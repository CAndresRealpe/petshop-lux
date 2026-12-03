import secrets
from flask import Flask, abort, g, render_template, request, session

from config import Config


def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    from .db import close_db, get_db, init_db
    app.teardown_appcontext(close_db)

    # --- Blueprints: cada funcionalidad vive en su propio archivo ---
    from .routes.main import bp as main_bp
    from .routes.auth import bp as auth_bp
    from .routes.productos import bp as productos_bp
    from .routes.carrito import bp as carrito_bp
    from .routes.mascotas import bp as mascotas_bp
    from .routes.admin import bp as admin_bp
    from .routes.api import bp as api_bp
    for b in (main_bp, auth_bp, productos_bp, carrito_bp, mascotas_bp, admin_bp, api_bp):
        app.register_blueprint(b)

    @app.before_request
    def antes_de_cada_peticion():
        # Usuario actual (si hay sesión)
        uid = session.get("user_id")
        g.user = get_db().one("SELECT * FROM usuarios WHERE id = ?", (uid,)) if uid else None
        if uid and not g.user:
            session.clear()
        # Protección CSRF para formularios POST (la API JSON se protege por Content-Type)
        if request.method == "POST" and not request.path.startswith("/api/"):
            enviado = request.form.get("csrf_token", "")
            if not secrets.compare_digest(enviado, session.get("_csrf", "x")):
                abort(400)

    @app.context_processor
    def inyectar():
        def csrf_token():
            if "_csrf" not in session:
                session["_csrf"] = secrets.token_hex(16)
            return session["_csrf"]
        carrito = session.get("cart", {})
        return {"csrf_token": csrf_token, "usuario": g.get("user"),
                "cart_count": sum(carrito.values())}

    @app.template_filter("cop")
    def cop(valor):
        return "$" + f"{int(valor or 0):,}".replace(",", ".")

    @app.template_filter("fecha")
    def fecha(valor):
        return (valor or "")[:10]

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.errorhandler(400)
    @app.errorhandler(403)
    @app.errorhandler(404)
    @app.errorhandler(500)
    def error(e):
        textos = {400: ("Solicitud inválida", "Recarga la página e inténtalo de nuevo."),
                  403: ("Acceso denegado", "No tienes permisos para entrar a esta sección."),
                  404: ("No encontrado", "La página que buscas no existe."),
                  500: ("Algo salió mal", "Tuvimos un problema. Inténtalo más tarde.")}
        code = getattr(e, "code", 500)
        titulo, msg = textos.get(code, textos[500])
        return render_template("error.html", code=code, titulo=titulo, msg=msg), code

    init_db(app)
    return app
