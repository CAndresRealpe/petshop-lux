# 🐾 PetShop Lux — Marketplace de productos para mascotas (Flask)

App web móvil con recordatorios de recompra. Proyecto académico con los 7 temas del curso.

| Tema | Dónde está |
|---|---|
| 1. Flask + Jinja2 | `app/routes/main.py`, `app/templates/` (if, for, variables, render_template) |
| 2. Estructura profesional | App factory (`app/__init__.py`), Blueprints en `app/routes/`, `base.html` + `extends` + `include` |
| 3. Base de datos + CRUD | `app/db.py` (tablas, PK, FK) · CRUD de productos (`admin.py`) y mascotas (`mascotas.py`) |
| 4. Formularios | Contacto, registro, producto, mascota, checkout: POST → validar → guardar → redirect → flash |
| 5. Usuarios + seguridad | Login/registro/logout, sesiones, roles (cliente/tienda/admin), contraseñas con hash, CSRF, `.env` |
| 6. API REST | `app/routes/api.py` → `GET /api/productos`, `POST /api/productos`; consumida con `fetch` en `static/js/busqueda.js` |
| 7. IA + GitHub + Producción | Este repo, `Procfile`, `render.yaml`, despliegue en Render + PostgreSQL |

## Cuentas de demostración
| Rol | Correo | Contraseña |
|---|---|---|
| Cliente | laura@petshoplux.co | Cliente123! |
| Tienda | huellitas@petshoplux.co | Tienda123! |
| Admin | admin@petshoplux.co | Admin123! |

## Ejecutar en tu computador
```bash
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # Mac/Linux: cp .env.example .env
python run.py
```
Abre http://127.0.0.1:5000 (sin `DATABASE_URL` usa SQLite y crea las tablas y datos de ejemplo solos).

## Demostración de seguridad (tema 5)
Sin iniciar sesión, o como cliente, entra a `/admin/productos` → la app lo bloquea (login / 403).

## Probar la API
```bash
curl http://127.0.0.1:5000/api/productos
curl http://127.0.0.1:5000/api/productos/1
```

## GitHub
```bash
git init
git add .
git commit -m "PetShop Lux: primera versión"
git branch -M main
git remote add origin https://github.com/TU_USUARIO/petshop-lux.git
git push -u origin main
```

## Producción en Render + PostgreSQL
1. Crea la base en Supabase (Project Settings → Database → Connection string, *Session pooler*) o en Render (New → PostgreSQL). Copia la URL.
2. En Render: **New → Web Service** → conecta el repositorio de GitHub.
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn --preload -w 2 "app:create_app()"`
3. Variables de entorno: `SECRET_KEY` (texto largo aleatorio), `DATABASE_URL` (URL de PostgreSQL; con Supabase añade `?sslmode=require`), `FLASK_ENV=production`, `PYTHON_VERSION=3.12.3`.
4. Deploy. Al arrancar crea las tablas y carga los datos de ejemplo. Cada `git push` redespliega.
