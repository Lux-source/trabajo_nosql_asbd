# Senderos: rutas de senderismo y reseñas en MongoDB

Trabajo de NoSQL. Arquitectura de Sistemas Big Data (MUBDCN, UCLM, curso 2026-27)

**Alumnos:** Elvira Lara Alfaro y Lucian Andrei Negoita

**Vídeo:** PENDIENTE, pegar aquí el enlace

## Qué hace este proyecto

Simula la base de datos de una web de senderismo, con 150 rutas y 933 reseñas inventadas, y responde a cuatro preguntas:

1. ¿Qué rutas de dificultad media hay en una provincia con menos de 15 km?
2. ¿Cuáles son las 5 rutas mejor valoradas y cuántas reseñas tiene cada una?
3. ¿Qué rutas pasan por un mirador o un refugio?
4. ¿Qué provincias tienen más rutas y qué nota media sacan?

## Contenido

- `docker-compose.yml`: MongoDB 7.0 en un contenedor, puerto 27017 solo en localhost.
- `requirements.txt`: librerías de Python necesarias (pymongo, Faker, notebook).
- `generar_datos.py`: genera las rutas y las reseñas (150 rutas y 933 reseñas) con semilla fija. Los alias de los usuarios se generan con Faker. También se puede ejecutar como script para cargar la base de datos.
- `senderos_mongodb.ipynb`: notebook de la demostración. Conexión, creación de colecciones, validador e índices, carga, inserción, consulta, actualización y borrado y las 4 preguntas.

## Cómo reproducir la demostración

Requisitos: Docker con Docker Compose y Python 3.10 o superior

1. Arrancar MongoDB:

   ```bash
   docker compose up -d
   docker compose ps
   ```

2. Crear un entorno virtual e instalar las dependencias:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```

3. Abrir el notebook y ejecutarlo entero, de arriba abajo:

   ```bash
   jupyter notebook senderos_mongodb.ipynb
   ```

   El notebook borra y vuelve a crear la base de datos `senderos`, así que se puede ejecutar las veces que haga falta y siempre da el mismo resultado.

4. Opcional, cargar solo los datos sin abrir el notebook:

   ```bash
   python generar_datos.py
   ```

5. Al terminar, parar el contenedor y borrar los datos:

   ```bash
   docker compose down -v
   ```

## Modelo de datos

- Colección `rutas`: un documento por ruta, con los tramos y los puntos de interés embebidos. El `_id` es un código legible (`R-0001`). Tiene un validador `$jsonSchema` con los campos mínimos obligatorios.
- Colección `resenas`: un documento por reseña, que referencia a su ruta con `ruta_id`.
- Índices: `rutas(provincia, dificultad, distancia_km)`, `resenas(ruta_id, fecha)` y `rutas(puntos_interes.tipo)`, este último multiclave y creado en el apartado 6 para comparar el plan de ejecución antes y después.
