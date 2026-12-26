"""Pruebas del trabajo contra un MongoDB real en localhost:27017.

    python pruebas/pruebas.py

1. Ejecuta el notebook entero, celda a celda, dos veces seguidas.
2. Recalcula cada respuesta en Python puro, a partir de los datos generados y sin usar MongoDB,
   y la compara con lo que devuelve la base de datos.

Escribe el resultado en pruebas/resultado_pruebas.txt. Termina con código 0 si todo va bien.
"""
import contextlib
import io
import json
import platform
import sys
import traceback
from collections import defaultdict
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))

import pymongo
from pymongo import MongoClient
from pymongo.errors import WriteError

from generar_datos import generar_resenas, generar_rutas

lineas, fallos = [], 0


def anota(texto=""):
    print(texto)
    lineas.append(texto)


def prueba(nombre, funcion):
    """Ejecuta una prueba. La función devuelve un texto con el detalle o lanza una excepción."""
    global fallos
    try:
        anota(f"OK     {nombre}: {funcion()}")
    except Exception as error:
        fallos += 1
        anota(f"FALLO  {nombre}: {type(error).__name__}: {error}")


def iguales(obtenido, esperado):
    if obtenido != esperado:
        raise AssertionError(f"\n         esperado: {esperado}\n         obtenido: {obtenido}")


def ejecutar_notebook():
    """Ejecuta las celdas de código en orden y devuelve sus variables, cuántas son y su salida."""
    notebook = json.loads((RAIZ / "senderos_mongodb.ipynb").read_text(encoding="utf-8"))
    variables, salida, n = {}, io.StringIO(), 0
    for i, celda in enumerate(notebook["cells"]):
        if celda["cell_type"] != "code":
            continue
        try:
            with contextlib.redirect_stdout(salida):
                exec(compile("".join(celda["source"]), f"celda {i}", "exec"), variables)
        except Exception as error:
            raise RuntimeError(f"celda {i}: {type(error).__name__}: {error}") from error
        n += 1
    return variables, n, salida.getvalue()


# ---------- respuestas esperadas, calculadas sin MongoDB ----------
RUTAS = generar_rutas(150)
RESENAS = generar_resenas(RUTAS)
POR_ID = {r["_id"]: r for r in RUTAS}
NOTAS = defaultdict(list)
for _r in RESENAS:
    NOTAS[_r["ruta_id"]].append(_r["puntuacion"])


def tiene(ruta, tipos, km_max=float("inf")):
    return any(p["tipo"] in tipos and p["km"] <= km_max for p in ruta["puntos_interes"])


def esperado_p1():
    r = [x for x in RUTAS if x["provincia"] == "Albacete" and x["dificultad"] == "media" and x["distancia_km"] < 15]
    return [x["_id"] for x in sorted(r, key=lambda x: x["distancia_km"])]


def esperado_p2():
    medias = [(sum(v) / len(v), len(v), k) for k, v in NOTAS.items() if len(v) >= 5]
    medias.sort(key=lambda t: (-t[0], -t[1]))
    return [(POR_ID[k]["nombre"], round(m, 2), n) for m, n, k in medias[:5]]


def esperado_p4():
    g = defaultdict(lambda: [0, 0, 0])
    for r in RUTAS:
        notas = NOTAS.get(r["_id"], [])
        g[r["provincia"]][0] += 1
        g[r["provincia"]][1] += len(notas)
        g[r["provincia"]][2] += sum(notas)
    return {p: (n, m, round(s / max(m, 1), 2)) for p, (n, m, s) in g.items()}


def esperado_tipos():
    g = defaultdict(int)
    for r in RUTAS:
        for tipo in {p["tipo"] for p in r["puntos_interes"]}:
            g[tipo] += 1
    return dict(g)


def main():
    anota(f"Pruebas del trabajo NoSQL (Senderos), {datetime.now():%Y-%m-%d %H:%M}")
    anota(f"Python {platform.python_version()}, pymongo {pymongo.version}, {platform.platform()}")
    cliente = MongoClient("mongodb://localhost:27017", serverSelectionTimeoutMS=5000)
    try:
        cliente.admin.command("ping")
    except Exception as error:
        anota(f"FALLO  conexión: {type(error).__name__}. ¿Está arrancado el contenedor? docker compose up -d")
        return 1
    anota(f"MongoDB {cliente.server_info()['version']}")
    anota()

    estado = {}

    def notebook():
        estado["v"], n, estado["salida"] = ejecutar_notebook()
        return f"{n} celdas de código sin errores"

    prueba("01 notebook entero de arriba abajo", notebook)
    if "v" not in estado:
        anota("\nNo se puede seguir: el notebook no termina.")
        return 1
    v, bd = estado["v"], cliente["senderos"]

    def carga():
        iguales((bd.rutas.count_documents({}), bd.resenas.count_documents({})), (150, len(RESENAS)))
        return f"150 rutas y {len(RESENAS)} reseñas"

    def huerfanas():
        ids = {r["_id"] for r in bd.rutas.find({}, {"_id": 1})}
        iguales([r["ruta_id"] for r in bd.resenas.find({}, {"ruta_id": 1}) if r["ruta_id"] not in ids], [])
        return "todas las reseñas apuntan a una ruta que existe"

    def validador():
        for mala in ({"_id": "X-1", "nombre": "a", "provincia": "b", "dificultad": "extrema", "distancia_km": 3.0},
                     {"_id": "X-2", "nombre": "a", "provincia": "b", "dificultad": "baja"}):
            try:
                bd.rutas.insert_one(mala)
            except WriteError:
                continue
            bd.rutas.delete_one({"_id": mala["_id"]})
            raise AssertionError(f"ha aceptado {mala}")
        return "rechaza dificultad inventada y ruta sin distancia"

    def crud():
        for texto in ("Insertada: R-9999", "Documentos modificados: 1", "Reseñas borradas: 1", "Rutas borradas:   1"):
            if texto not in estado["salida"]:
                raise AssertionError(f"no aparece '{texto}' en la salida del notebook")
        iguales(bd.rutas.count_documents({"_id": "R-9999"}), 0)
        return "inserta, actualiza y borra R-9999 sin dejar rastro"

    def p1():
        obtenido = [r["_id"] for r in bd.rutas.find(v["filtro_p1"]).sort("distancia_km", 1)]
        iguales(obtenido, esperado_p1())
        return f"{len(obtenido)} rutas"

    def p2():
        obtenido = [(r["ruta"], r["nota_media"], r["n_resenas"]) for r in bd.resenas.aggregate(v["pipeline_p2"])]
        iguales(obtenido, esperado_p2())
        return f"la primera es {obtenido[0][0]} con {obtenido[0][1]}"

    def p3():
        a, b = bd.rutas.count_documents(v["filtro_p3"]), bd.rutas.count_documents(v["filtro_refugio_cerca"])
        iguales((a, b), (sum(tiene(r, ("mirador", "refugio")) for r in RUTAS), sum(tiene(r, ("refugio",), 5) for r in RUTAS)))
        return f"{a} rutas con mirador o refugio, {b} con refugio en los primeros 5 km"

    def p4():
        filas = list(bd.rutas.aggregate(v["pipeline_p4"]))
        iguales({f["provincia"]: (f["n_rutas"], f["n_resenas"], f["nota_media"]) for f in filas}, esperado_p4())
        iguales([f["n_rutas"] for f in filas], sorted((f["n_rutas"] for f in filas), reverse=True))
        return f"{len(filas)} provincias, la primera {filas[0]['provincia']} con {filas[0]['n_rutas']} rutas"

    def tipos():
        obtenido = {f["tipo"]: f["n_rutas"] for f in bd.rutas.aggregate(v["pipeline_tipos"])}
        iguales(obtenido, esperado_tipos())
        return f"{len(obtenido)} tipos de punto de interés"

    def indice():
        filtro, n = v["filtro_refugio"], sum(tiene(r, ("refugio",)) for r in RUTAS)
        bd.rutas.drop_index("idx_tipo_punto_interes")
        antes = v["plan"](bd.rutas, filtro)
        bd.rutas.create_index([("puntos_interes.tipo", 1)], name="idx_tipo_punto_interes")
        despues = v["plan"](bd.rutas, filtro)
        if "COLLSCAN" not in antes["etapas"] or "IXSCAN" not in despues["etapas"]:
            raise AssertionError(f"antes {antes}, después {despues}")
        iguales((antes["documentos_examinados"], despues["documentos_examinados"], despues["documentos_devueltos"]), (150, n, n))
        return f"COLLSCAN examina 150 documentos, IXSCAN examina {n}"

    def otra_vez():
        _, _, salida = ejecutar_notebook()
        distintas = [a for a, b in zip(estado["salida"].splitlines(), salida.splitlines()) if a != b and "ObjectId" not in a]
        iguales(distintas, [])
        return "la segunda ejecución da la misma salida"

    for nombre, funcion in (("02 carga", carga), ("03 referencias", huerfanas), ("04 validador", validador), ("05 CRUD", crud),
                            ("06 pregunta 1", p1), ("07 pregunta 2", p2), ("08 pregunta 3", p3), ("09 pregunta 4", p4),
                            ("10 $unwind por tipo", tipos), ("11 índice", indice), ("12 repetible", otra_vez)):
        prueba(nombre, funcion)

    anota()
    anota("RESULTADO: todo correcto" if not fallos else f"RESULTADO: {fallos} pruebas con fallo")
    anota()
    anota("========== Salida del notebook ==========")
    lineas.append(estado["salida"])
    return 1 if fallos else 0


if __name__ == "__main__":
    try:
        codigo = main()
    except Exception:
        anota(traceback.format_exc())
        codigo = 1
    (Path(__file__).resolve().parent / "resultado_pruebas.txt").write_text("\n".join(lineas), encoding="utf-8")
    sys.exit(codigo)
