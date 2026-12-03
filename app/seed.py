"""Datos de ejemplo (inventados) para que la app se vea completa en la demo."""
from datetime import date, datetime, timedelta
from werkzeug.security import generate_password_hash

from .services import fecha_recompra

CATEGORIAS = [
    ("Alimento", "🍖", "#FFE9D6", 30), ("Snacks", "🦴", "#FFF3C4", 21),
    ("Antipulgas", "🛡️", "#DDF5E3", 30), ("Higiene", "🧴", "#DCEBFF", 45),
    ("Accesorios", "🎾", "#EADFFF", 0), ("Salud", "💊", "#FFDDE6", 30),
]

# nombre, descripción, precio, stock, emoji, categoría, tienda(0-2), rating, ventas
PRODUCTOS = [
    ("Concentrado Premium Adultos 8 kg", "Alimento balanceado con pollo y arroz para perros adultos.", 142000, 25, "🍖", "Alimento", 0, 4.8, 120),
    ("Alimento Húmedo Pollo para Gatos", "Lata de 85 g, textura suave y sabor irresistible.", 6500, 80, "🥫", "Alimento", 1, 4.6, 210),
    ("Concentrado Cachorros 4 kg", "Con DHA para un crecimiento sano. Razas medianas.", 89000, 30, "🐕", "Alimento", 0, 4.7, 95),
    ("Alimento Gatos Esterilizados 3 kg", "Bajo en grasa, cuida el peso y las vías urinarias.", 76000, 18, "🐟", "Alimento", 2, 4.9, 88),
    ("Galletas de Avena para Perro", "Horneadas, sin colorantes. Bolsa de 250 g.", 12000, 60, "🦴", "Snacks", 2, 4.5, 140),
    ("Snack Dental Anti-sarro", "Ayuda a limpiar los dientes y refresca el aliento.", 18500, 45, "🦷", "Snacks", 0, 4.6, 76),
    ("Premios de Salmón para Gato", "Bocaditos crujientes ricos en omega 3.", 14900, 50, "🍣", "Snacks", 1, 4.8, 102),
    ("Pipeta Antipulgas Perro 10-20 kg", "Protección por 30 días contra pulgas y garrapatas.", 38000, 40, "🛡️", "Antipulgas", 1, 4.9, 175),
    ("Pipeta Antipulgas Gato", "Aplicación en el cuello, efecto por 30 días.", 32000, 35, "💧", "Antipulgas", 1, 4.7, 130),
    ("Collar Antipulgas 8 meses", "Protección de larga duración, resistente al agua.", 45000, 22, "📿", "Antipulgas", 0, 4.4, 64),
    ("Shampoo de Avena Hipoalergénico", "Para pieles sensibles. Frasco de 500 ml.", 24000, 38, "🧴", "Higiene", 2, 4.6, 90),
    ("Arena Sanitaria Aglomerante 10 kg", "Controla olores hasta por 10 días.", 39900, 28, "🪣", "Higiene", 2, 4.7, 150),
    ("Cepillo Desenredante", "Cerdas suaves, mango ergonómico antideslizante.", 16500, 33, "🪮", "Higiene", 0, 4.3, 55),
    ("Cama Ortopédica Mediana", "Espuma viscoelástica y funda lavable.", 119000, 12, "🛏️", "Accesorios", 0, 4.9, 48),
    ("Pelota Resistente con Sonido", "Caucho natural, ideal para morder y jugar.", 9900, 90, "🎾", "Accesorios", 1, 4.5, 160),
    ("Correa Reflectiva + Arnés", "Ajustable y acolchado para paseos seguros de noche.", 48000, 20, "🦮", "Accesorios", 2, 4.8, 72),
    ("Rascador Torre para Gatos", "Tres niveles con sisal y casita superior.", 135000, 9, "🐈", "Accesorios", 0, 4.7, 36),
    ("Multivitamínico Masticable", "Defensas, piel y pelaje. 60 tabletas.", 42000, 30, "💊", "Salud", 1, 4.6, 83),
    ("Desparasitante Oral", "Tableta de amplio espectro, para perros y gatos.", 22000, 41, "🧪", "Salud", 1, 4.5, 99),
]


def _ahora(dias_atras=0):
    return (datetime.now() - timedelta(days=dias_atras)).strftime("%Y-%m-%d %H:%M")


def cargar_datos_demo(db):
    if db.one("SELECT id FROM usuarios LIMIT 1"):
        return  # ya hay datos
    h = lambda p: generate_password_hash(p, method="pbkdf2:sha256")
    ahora = _ahora()

    # --- Usuarios de prueba ---
    admin = db.insert("INSERT INTO usuarios (nombre,email,password_hash,rol,aprobado,ciudad,creado) VALUES (?,?,?,?,?,?,?)",
                      ("Administrador Lux", "admin@petshoplux.co", h("Admin123!"), "admin", 1, "La Cruz, Nariño", ahora))
    tiendas = []
    for nombre, email, tienda, ciudad in [
        ("Marcela Ortiz", "huellitas@petshoplux.co", "Huellitas del Sur", "La Cruz, Nariño"),
        ("Dr. Julián Cabrera", "patas@petshoplux.co", "Veterinaria Patas & Co", "Pasto, Nariño"),
        ("Sandra Burbano", "mundo@petshoplux.co", "Mundo Mascotas Nariño", "San Pablo, Nariño")]:
        tiendas.append(db.insert(
            "INSERT INTO usuarios (nombre,email,password_hash,rol,aprobado,nombre_tienda,ciudad,creado) VALUES (?,?,?,?,?,?,?,?)",
            (nombre, email, h("Tienda123!"), "tienda", 1, tienda, ciudad, ahora)))
    # Una tienda pendiente para que el admin pueda aprobarla en la demo
    db.insert("INSERT INTO usuarios (nombre,email,password_hash,rol,aprobado,nombre_tienda,ciudad,creado) VALUES (?,?,?,?,?,?,?,?)",
              ("Camilo Erazo", "camilo@petshoplux.co", h("Tienda123!"), "tienda", 0, "Peluditos Express", "Belén, Nariño", ahora))
    laura = db.insert("INSERT INTO usuarios (nombre,email,password_hash,rol,aprobado,ciudad,creado) VALUES (?,?,?,?,?,?,?)",
                      ("Laura Gómez", "laura@petshoplux.co", h("Cliente123!"), "cliente", 1, "La Cruz, Nariño", ahora))
    db.insert("INSERT INTO usuarios (nombre,email,password_hash,rol,aprobado,ciudad,creado) VALUES (?,?,?,?,?,?,?)",
              ("Andrés Muñoz", "andres@petshoplux.co", h("Cliente123!"), "cliente", 1, "Pasto, Nariño", ahora))

    # --- Categorías y productos ---
    cats = {}
    for n, e, c, d in CATEGORIAS:
        cats[n] = db.insert("INSERT INTO categorias (nombre,emoji,color,dias_duracion) VALUES (?,?,?,?)", (n, e, c, d))
    prods = {}
    for n, d, pr, st, em, cat, t, rt, ve in PRODUCTOS:
        prods[n] = db.insert(
            "INSERT INTO productos (nombre,descripcion,precio,stock,emoji,rating,ventas,categoria_id,tienda_id,creado) VALUES (?,?,?,?,?,?,?,?,?,?)",
            (n, d, pr, st, em, rt, ve, cats[cat], tiendas[t], ahora))

    # --- Mascotas de Laura ---
    max_id = db.insert("INSERT INTO mascotas (usuario_id,nombre,especie,raza,edad,peso_kg) VALUES (?,?,?,?,?,?)",
                       (laura, "Max", "Perro", "Labrador", 4, 28))
    mishi = db.insert("INSERT INTO mascotas (usuario_id,nombre,especie,raza,edad,peso_kg) VALUES (?,?,?,?,?,?)",
                      (laura, "Mishi", "Gato", "Criollo", 3, 4))

    # --- Pedidos históricos de Laura (generan recordatorios de recompra) ---
    def pedido(dias_atras, items, estado="Entregado"):
        total = sum(pr * q for _, _, pr, q in items)
        pid = db.insert("INSERT INTO pedidos (usuario_id,total,estado,direccion,metodo_pago,creado) VALUES (?,?,?,?,?,?)",
                        (laura, total, estado, "Cra 5 # 4-12, La Cruz, Nariño", "Nequi (simulado)", _ahora(dias_atras)))
        desde = date.today() - timedelta(days=dias_atras)
        for nombre, mascota, precio, qty in items:
            cat = next(c for c in CATEGORIAS if c[0] == next(p[5] for p in PRODUCTOS if p[0] == nombre))
            peso = 28 if mascota == max_id else 4
            db.insert("INSERT INTO pedido_items (pedido_id,producto_id,mascota_id,nombre,cantidad,precio_unit,fecha_recompra) VALUES (?,?,?,?,?,?,?)",
                      (pid, prods[nombre], mascota, nombre, qty, precio, fecha_recompra(cat[0], cat[3], peso, desde)))

    pedido(9, [("Concentrado Premium Adultos 8 kg", max_id, 142000, 1)])
    pedido(33, [("Pipeta Antipulgas Perro 10-20 kg", max_id, 38000, 1), ("Pipeta Antipulgas Gato", mishi, 32000, 1)])
    pedido(12, [("Premios de Salmón para Gato", mishi, 14900, 2), ("Shampoo de Avena Hipoalergénico", max_id, 24000, 1)], "En camino")
    db.commit()
