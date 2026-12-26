"""Genera y carga los datos del caso de uso "Senderos": rutas de senderismo y reseñas.

Uso como script (borra y recarga la base de datos):
    python generar_datos.py

Uso desde el notebook:
    from generar_datos import generar_rutas, generar_resenas

Los datos son sintéticos y reproducibles: misma semilla, mismos datos.
"""
import random
from datetime import datetime, timedelta

from faker import Faker

SEMILLA = 42
FECHA_REFERENCIA = datetime(2026, 12, 1)  # fija, para que las fechas no cambien entre ejecuciones

# provincia: (comunidad autónoma, longitud, latitud) del centro aproximado
PROVINCIAS = {
    "Albacete": ("Castilla-La Mancha", -2.10, 38.70),
    "Cuenca": ("Castilla-La Mancha", -2.00, 40.20),
    "Guadalajara": ("Castilla-La Mancha", -2.60, 40.90),
    "Madrid": ("Comunidad de Madrid", -3.90, 40.80),
    "Ávila": ("Castilla y León", -5.20, 40.30),
    "León": ("Castilla y León", -5.60, 42.90),
    "Asturias": ("Principado de Asturias", -5.90, 43.20),
    "Cantabria": ("Cantabria", -4.20, 43.10),
    "Huesca": ("Aragón", 0.00, 42.60),
    "Lleida": ("Cataluña", 1.00, 42.50),
    "Navarra": ("Comunidad Foral de Navarra", -1.30, 42.90),
    "Granada": ("Andalucía", -3.30, 37.10),
}

# Localidades reales de cada provincia, para que el nombre de la ruta sea coherente con su provincia.
# (Faker en español devuelve provincias en city(), y saldrían rutas "de Sevilla" en Albacete.)
LOCALIDADES = {
    "Albacete": ["Riópar", "Ayna", "Letur", "Nerpio", "Yeste", "Bogarra"],
    "Cuenca": ["Uña", "Beteta", "Tragacete", "Vega del Codorno", "Priego"],
    "Guadalajara": ["Tamajón", "Zaorejas", "Majaelrayo", "Checa", "Valverde de los Arroyos"],
    "Madrid": ["Cercedilla", "Rascafría", "Patones", "Navacerrada", "Montejo de la Sierra"],
    "Ávila": ["Hoyos del Espino", "El Arenal", "Candeleda", "Guisando", "Navarredonda de Gredos"],
    "León": ["Posada de Valdeón", "Riaño", "Boñar", "Villamanín", "Burón"],
    "Asturias": ["Cangas de Onís", "Somiedo", "Caso", "Ponga", "Taramundi"],
    "Cantabria": ["Potes", "Camaleño", "Cabuérniga", "Soba", "Reinosa"],
    "Huesca": ["Benasque", "Torla", "Bielsa", "Canfranc", "Alquézar"],
    "Lleida": ["Espot", "Vielha", "Taüll", "La Pobla de Segur", "Sort"],
    "Navarra": ["Ochagavía", "Isaba", "Burguete", "Zugarramurdi", "Baztan"],
    "Granada": ["Capileira", "Monachil", "Güéjar Sierra", "Trevélez", "Lanjarón"],
}

PREFIJOS = ["Senda", "Ruta", "Camino", "Vuelta", "Subida", "Travesía"]
PARAJES = ["del Hayedo", "de la Garganta", "del Nacimiento", "de los Miradores", "del Barranco",
           "de la Laguna", "del Pinar", "de las Cascadas", "del Collado", "de la Hoz",
           "de los Pastores", "del Castañar", "de la Cresta", "del Río", "de las Ermitas"]
TIPOS_PUNTO = ["mirador", "refugio", "fuente", "cascada", "ermita", "puente", "cueva", "laguna"]
NOMBRES_PUNTO = {
    "mirador": ["Mirador del Águila", "Mirador de la Peña", "Balcón del Valle", "Mirador del Collado"],
    "refugio": ["Refugio de la Majada", "Refugio del Puerto", "Refugio de los Cazadores", "Cabaña del Pastor"],
    "fuente": ["Fuente Fría", "Fuente del Tejo", "Fuente de la Teja", "Manantial del Haya"],
    "cascada": ["Cascada del Chorro", "Salto del Molino", "Chorrera de la Umbría", "Cola de Caballo"],
    "ermita": ["Ermita de San Roque", "Ermita de la Virgen del Monte", "Ermita de San Miguel"],
    "puente": ["Puente Viejo", "Puente de los Arrieros", "Pasarela del Estrecho"],
    "cueva": ["Cueva del Moro", "Cueva de los Murciélagos", "Abrigo de la Solana"],
    "laguna": ["Laguna Grande", "Laguna del Pico", "Ibón Azul"],
}
FIRMES = ["sendero", "pista forestal", "camino empedrado", "pedrera", "asfalto"]
MATERIAL = ["bastones", "botas de montaña", "frontal", "chubasquero", "crema solar", "crampones",
            "mapa o GPS", "2 litros de agua", "gorra", "guantes"]
EPOCAS = ["primavera", "verano", "otoño", "invierno"]
NIVELES_USUARIO = ["principiante", "habitual", "experto"]
COMENTARIOS = {
    5: ["Espectacular, de las mejores que he hecho.", "Vistas increíbles y muy bien señalizada.",
        "Repetiremos seguro, perfecta para un día completo."],
    4: ["Muy recomendable, aunque el último tramo se hace largo.", "Bonita y variada, con buenas sombras.",
        "Buena ruta, conviene madrugar para evitar gente."],
    3: ["Correcta, sin más. El paisaje mejora al final.", "Está bien, pero la señalización falla en algún cruce.",
        "Entretenida, aunque demasiada pista forestal."],
    2: ["Mal señalizada, nos perdimos dos veces.", "Mucho asfalto y poco paisaje.",
        "Más dura de lo que indica la ficha."],
    1: ["Sendero cerrado por desprendimientos, no pudimos terminarla.", "Muy descuidada y llena de maleza.",
        "No la recomiendo, tramos peligrosos sin proteger."],
}


def generar_rutas(n=150, semilla=SEMILLA):
    """Devuelve n documentos de la colección `rutas`.

    Cada ruta lleva EMBEBIDOS sus tramos y sus puntos de interés: son pocos, pertenecen
    solo a esa ruta y se leen siempre con ella.
    """
    rnd = random.Random(semilla)
    rnd_localidad = random.Random(semilla + 2)  # generador aparte: cambiar la lista no altera el resto de datos
    provincias = list(PROVINCIAS)
    rutas = []
    for i in range(1, n + 1):
        provincia = rnd.choice(provincias)
        comunidad, lon, lat = PROVINCIAS[provincia]
        localidad = rnd_localidad.choice(LOCALIDADES[provincia])
        dificultad = rnd.choices(["baja", "media", "alta"], weights=[35, 45, 20])[0]
        rango_km = {"baja": (3, 10), "media": (7, 20), "alta": (14, 32)}[dificultad]
        distancia = round(rnd.uniform(*rango_km), 1)
        desnivel = int(distancia * rnd.uniform(*{"baja": (15, 40), "media": (40, 80), "alta": (70, 120)}[dificultad]))

        # tramos: entre 2 y 4, cuyas distancias suman la distancia total
        n_tramos = rnd.randint(2, 4)
        cortes = sorted(rnd.uniform(0.15, 0.85) for _ in range(n_tramos - 1))
        partes = [b - a for a, b in zip([0.0] + cortes, cortes + [1.0])]
        tramos = [{"orden": k + 1,
                   "nombre": f"Tramo {k + 1}",
                   "distancia_km": round(distancia * p, 1),
                   "firme": rnd.choice(FIRMES)} for k, p in enumerate(partes)]

        # puntos de interés: entre 0 y 4, ordenados por punto kilométrico
        puntos = []
        for tipo in rnd.sample(TIPOS_PUNTO, rnd.randint(0, 4)):
            puntos.append({"nombre": rnd.choice(NOMBRES_PUNTO[tipo]),
                           "tipo": tipo,
                           "km": round(rnd.uniform(0.5, distancia - 0.3), 1)})
        puntos.sort(key=lambda p: p["km"])

        rutas.append({
            "_id": f"R-{i:04d}",
            "nombre": f"{rnd.choice(PREFIJOS)} {rnd.choice(PARAJES)} de {localidad}",
            "provincia": provincia,
            "comunidad": comunidad,
            "dificultad": dificultad,
            "distancia_km": distancia,
            "desnivel_m": desnivel,
            "duracion_h": round(distancia / 4 + desnivel / 600, 1),
            "circular": rnd.random() < 0.55,
            "epocas": sorted(rnd.sample(EPOCAS, rnd.randint(1, 3)), key=EPOCAS.index),
            "inicio": {
                "localidad": localidad,
                "coordenadas": {"type": "Point",
                                "coordinates": [round(lon + rnd.uniform(-0.4, 0.4), 4),
                                                round(lat + rnd.uniform(-0.3, 0.3), 4)]},
            },
            "tramos": tramos,
            "puntos_interes": puntos,
            "material": rnd.sample(MATERIAL, rnd.randint(2, 4)),
            "fecha_alta": FECHA_REFERENCIA - timedelta(days=rnd.randint(30, 900)),
        })
    return rutas


def generar_resenas(rutas, semilla=SEMILLA):
    """Devuelve los documentos de la colección `resenas`.

    Cada reseña REFERENCIA a su ruta con `ruta_id`: las reseñas crecen sin límite, las escriben
    los usuarios de forma independiente y se consultan también por separado.
    """
    rnd = random.Random(semilla + 1)
    fake = Faker("es_ES")
    fake.seed_instance(semilla + 1)
    usuarios = [{"alias": fake.user_name(), "nivel": rnd.choice(NIVELES_USUARIO)} for _ in range(120)]
    resenas = []
    for ruta in rutas:
        calidad = rnd.uniform(2.2, 4.8)           # nota "real" de la ruta, para que las medias difieran
        for _ in range(rnd.choice([0, 1, 2, 3, 5, 6, 7, 8, 9, 10, 12, 14])):
            puntuacion = min(5, max(1, round(rnd.gauss(calidad, 0.8))))
            resenas.append({
                "ruta_id": ruta["_id"],
                "usuario": rnd.choice(usuarios),
                "puntuacion": puntuacion,
                "comentario": rnd.choice(COMENTARIOS[puntuacion]),
                "fecha": FECHA_REFERENCIA - timedelta(days=rnd.randint(0, 700), minutes=rnd.randint(0, 1439)),
                "con_ninos": rnd.random() < 0.25,
                "votos_utiles": rnd.randint(0, 40),
            })
    return resenas


if __name__ == "__main__":
    from pymongo import MongoClient

    cliente = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=3000)
    cliente.admin.command("ping")
    bd = cliente["senderos"]
    bd.rutas.drop()
    bd.resenas.drop()
    rutas = generar_rutas()
    resenas = generar_resenas(rutas)
    bd.rutas.insert_many(rutas)
    bd.resenas.insert_many(resenas)
    print(f"Cargadas {bd.rutas.count_documents({})} rutas y {bd.resenas.count_documents({})} reseñas en la base de datos 'senderos'.")
    print("Nota: el notebook crea además el validador de esquema y los índices.")
