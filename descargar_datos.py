# Descarga el dataset de películas, lo limpia y lo guarda en data/peliculas.csv
# Solo hace falta ejecutarlo una vez: el CSV ya viene incluido en el proyecto.
import csv

import requests

URL = "https://raw.githubusercontent.com/vega/vega-datasets/main/data/movies.json"

# 1. EXTRAER 
respuesta = requests.get(URL, timeout=30)
respuesta.raise_for_status()
registros = respuesta.json()
print("Registros descargados:", len(registros))

#  2. TRANSFORMAR 
filas = []
for r in registros:
    # Descartamos las películas sin título, sin presupuesto o sin nota de IMDB
    if r["Title"] is None or r["Production Budget"] is None or r["IMDB Rating"] is None:
        continue
    fila = {
        "id": len(filas) + 1,
        "titulo": r["Title"],
        "anio": int(r["Release Date"][-4:]),         # "Jun 12 1998" -> 1998
        "genero": r["Major Genre"],
        "clasificacion": r["MPAA Rating"],
        "director": r["Director"],
        "distribuidora": r["Distributor"],
        "duracion_min": r["Running Time min"],
        "presupuesto": r["Production Budget"],
        "recaudacion_mundial": r["Worldwide Gross"],
        "valoracion_imdb": r["IMDB Rating"],
        "votos_imdb": r["IMDB Votes"],
    }
    # los datos que faltan (None) se guardan como celda vacía en el CSV
    for clave in fila:
        if fila[clave] is None:
            fila[clave] = ""
    filas.append(fila)

#  3. CARGAR 
with open("data/peliculas.csv", "w", encoding="utf-8", newline="") as fichero:
    escritor = csv.DictWriter(fichero, fieldnames=list(filas[0].keys()))
    escritor.writeheader()
    escritor.writerows(filas)

print("Guardadas", len(filas), "películas en data/peliculas.csv")
