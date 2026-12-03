"""Capa de base de datos.
- Si existe DATABASE_URL  -> PostgreSQL (Render / Supabase)
- Si no existe            -> SQLite local (para desarrollar sin instalar nada)
El SQL se escribe una sola vez con marcadores '?'."""
import sqlite3
from flask import current_app, g

SCHEMA = """
CREATE TABLE IF NOT EXISTS usuarios (
    id {PK},
    nombre TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    rol TEXT NOT NULL DEFAULT 'cliente',          -- cliente | tienda | admin
    aprobado INTEGER NOT NULL DEFAULT 1,          -- las tiendas nuevas esperan aprobación
    nombre_tienda TEXT,
    ciudad TEXT,
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS categorias (
    id {PK},
    nombre TEXT NOT NULL UNIQUE,
    emoji TEXT NOT NULL,
    color TEXT NOT NULL,
    dias_duracion INTEGER NOT NULL DEFAULT 0      -- cada cuántos días se recompra (0 = no aplica)
);
CREATE TABLE IF NOT EXISTS productos (
    id {PK},
    nombre TEXT NOT NULL,
    descripcion TEXT,
    precio INTEGER NOT NULL,
    stock INTEGER NOT NULL DEFAULT 0,
    emoji TEXT NOT NULL DEFAULT '🐾',
    rating REAL NOT NULL DEFAULT 4.5,
    ventas INTEGER NOT NULL DEFAULT 0,
    categoria_id INTEGER NOT NULL REFERENCES categorias(id),
    tienda_id INTEGER NOT NULL REFERENCES usuarios(id),
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS mascotas (
    id {PK},
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id) ON DELETE CASCADE,
    nombre TEXT NOT NULL,
    especie TEXT NOT NULL,
    raza TEXT,
    edad INTEGER NOT NULL DEFAULT 1,
    peso_kg REAL NOT NULL DEFAULT 5
);
CREATE TABLE IF NOT EXISTS pedidos (
    id {PK},
    usuario_id INTEGER NOT NULL REFERENCES usuarios(id),
    total INTEGER NOT NULL,
    estado TEXT NOT NULL DEFAULT 'Confirmado',
    direccion TEXT NOT NULL,
    metodo_pago TEXT NOT NULL,
    creado TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pedido_items (
    id {PK},
    pedido_id INTEGER NOT NULL REFERENCES pedidos(id) ON DELETE CASCADE,
    producto_id INTEGER REFERENCES productos(id) ON DELETE SET NULL,
    mascota_id INTEGER REFERENCES mascotas(id) ON DELETE SET NULL,
    nombre TEXT NOT NULL,
    cantidad INTEGER NOT NULL,
    precio_unit INTEGER NOT NULL,
    fecha_recompra TEXT
);
CREATE TABLE IF NOT EXISTS mensajes (
    id {PK},
    nombre TEXT NOT NULL,
    email TEXT NOT NULL,
    mensaje TEXT NOT NULL,
    creado TEXT NOT NULL
);
"""


class Database:
    def __init__(self, conn, pg):
        self.conn, self.pg = conn, pg

    def _sql(self, sql):
        return sql.replace("?", "%s") if self.pg else sql

    def _cur(self):
        if self.pg:
            from psycopg2.extras import RealDictCursor
            return self.conn.cursor(cursor_factory=RealDictCursor)
        return self.conn.cursor()

    def query(self, sql, params=()):
        cur = self._cur()
        cur.execute(self._sql(sql), params)
        rows = [dict(r) for r in cur.fetchall()]
        cur.close()
        return rows

    def one(self, sql, params=()):
        rows = self.query(sql, params)
        return rows[0] if rows else None

    def execute(self, sql, params=(), commit=True):
        cur = self._cur()
        cur.execute(self._sql(sql), params)
        n = cur.rowcount
        cur.close()
        if commit:
            self.conn.commit()
        return n

    def insert(self, sql, params=(), commit=True):
        cur = self._cur()
        cur.execute(self._sql(sql) + " RETURNING id", params)
        new_id = cur.fetchone()["id"]
        cur.close()
        if commit:
            self.conn.commit()
        return new_id

    def commit(self):
        self.conn.commit()

    def rollback(self):
        self.conn.rollback()


def _connect(app):
    url = app.config["DATABASE_URL"]
    if url:
        import psycopg2
        return Database(psycopg2.connect(url), True)
    conn = sqlite3.connect(app.config["SQLITE_PATH"])
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return Database(conn, False)


def get_db():
    if "db" not in g:
        g.db = _connect(current_app)
    return g.db


def close_db(_exc=None):
    db = g.pop("db", None)
    if db is not None:
        db.conn.close()


def init_db(app):
    """Crea las tablas si no existen y carga datos de ejemplo la primera vez."""
    with app.app_context():
        db = get_db()
        pk = "SERIAL PRIMARY KEY" if db.pg else "INTEGER PRIMARY KEY AUTOINCREMENT"
        schema = SCHEMA.replace("{PK}", pk)
        if db.pg:
            cur = db.conn.cursor()
            cur.execute(schema)
            cur.close()
            db.commit()
        else:
            db.conn.executescript(schema)
        from .seed import cargar_datos_demo
        cargar_datos_demo(db)
