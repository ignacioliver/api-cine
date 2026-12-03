# Arrancar con:  uvicorn main:app --reload
# Probar en:     http://127.0.0.1:8000/docs
import csv
import os
from typing import Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from pydantic import BaseModel, Field

app = FastAPI(
    title="API de cine",
    description="Catálogo de casi 3.000 películas con presupuesto, recaudación y notas de IMDB.",
)

# Clave para crear, cambiar y borrar. Se puede cambiar con la variable de entorno API_KEY
API_KEY = os.getenv("API_KEY", "clave-secreta-123")


# Modelos de Pydantic 
class PeliculaNueva(BaseModel):
    """Lo que hay que enviar para crear una película."""
    titulo: str = Field(min_length=1)
    anio: int = Field(ge=1880, le=2100)
    genero: str | None = None
    clasificacion: str | None = None
    director: str | None = None
    distribuidora: str | None = None
    duracion_min: int | None = Field(default=None, gt=0)
    presupuesto: float = Field(ge=0)
    recaudacion_mundial: float | None = Field(default=None, ge=0)
    valoracion_imdb: float = Field(ge=0, le=10)
    votos_imdb: int | None = Field(default=None, ge=0)


class PeliculaCambios(BaseModel):
    """Para el PATCH: todos los campos son opcionales."""
    titulo: str | None = Field(default=None, min_length=1)
    anio: int | None = Field(default=None, ge=1880, le=2100)
    genero: str | None = None
    clasificacion: str | None = None
    director: str | None = None
    distribuidora: str | None = None
    duracion_min: int | None = Field(default=None, gt=0)
    presupuesto: float | None = Field(default=None, ge=0)
    recaudacion_mundial: float | None = Field(default=None, ge=0)
    valoracion_imdb: float | None = Field(default=None, ge=0, le=10)
    votos_imdb: int | None = Field(default=None, ge=0)


class Pelicula(PeliculaNueva):
    """Lo que devuelve la API: la película con su id."""
    id: int


class PaginaPeliculas(BaseModel):
    total: int
    pagina: int
    por_pagina: int
    resultados: list[Pelicula]


# Datos 
def texto(valor):
    """Una celda vacía del CSV pasa a ser None."""
    return valor or None


def entero(valor):
    return int(float(valor)) if valor != "" else None


def decimal(valor):
    return float(valor) if valor != "" else None


def cargar_datos():
    peliculas = {}
    with open("data/peliculas.csv", encoding="utf-8") as fichero:
        for fila in csv.DictReader(fichero):
            id_pelicula = int(fila["id"])
            peliculas[id_pelicula] = {
                "id": id_pelicula,
                "titulo": fila["titulo"],
                "anio": int(fila["anio"]),
                "genero": texto(fila["genero"]),
                "clasificacion": texto(fila["clasificacion"]),
                "director": texto(fila["director"]),
                "distribuidora": texto(fila["distribuidora"]),
                "duracion_min": entero(fila["duracion_min"]),
                "presupuesto": float(fila["presupuesto"]),
                "recaudacion_mundial": decimal(fila["recaudacion_mundial"]),
                "valoracion_imdb": float(fila["valoracion_imdb"]),
                "votos_imdb": entero(fila["votos_imdb"]),
            }
    return peliculas


# Nuestra "base de datos": un diccionario en memoria (se reinicia al parar la API)
peliculas = cargar_datos()


def comprobar_api_key(x_api_key: str | None = Header(default=None)):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="API key incorrecta o ausente")


def buscar_pelicula(pelicula_id: int):
    if pelicula_id not in peliculas:
        raise HTTPException(status_code=404, detail="Película no encontrada")
    return peliculas[pelicula_id]


# Endpoints 
@app.get("/health")
def salud():
    return {"status": "ok", "peliculas": len(peliculas)}


@app.get("/v1/generos")
def listar_generos():
    """Géneros que hay en el catálogo, para saber qué valores se pueden filtrar."""
    generos = set()
    for p in peliculas.values():
        if p["genero"] is not None:
            generos.add(p["genero"])
    return sorted(generos)


@app.get("/v1/peliculas", response_model=PaginaPeliculas)
def listar_peliculas(
    buscar: str | None = None,
    genero: str | None = None,
    director: str | None = None,
    anio_desde: int | None = None,
    anio_hasta: int | None = None,
    valoracion_min: float | None = Query(default=None, ge=0, le=10),
    ordenar_por: Literal["id", "anio", "valoracion_imdb", "presupuesto", "recaudacion_mundial"] = "id",
    orden: Literal["asc", "desc"] = "asc",
    pagina: int = Query(default=1, ge=1),
    por_pagina: int = Query(default=10, ge=1, le=100),
):
    resultado = []
    for p in peliculas.values():
        if buscar is not None and buscar.lower() not in p["titulo"].lower():
            continue
        if genero is not None and (p["genero"] is None or p["genero"].lower() != genero.lower()):
            continue
        if director is not None and (p["director"] is None or director.lower() not in p["director"].lower()):
            continue
        if anio_desde is not None and p["anio"] < anio_desde:
            continue
        if anio_hasta is not None and p["anio"] > anio_hasta:
            continue
        if valoracion_min is not None and p["valoracion_imdb"] < valoracion_min:
            continue
        resultado.append(p)

    # Ordenamos. Las películas sin dato (None) van siempre al final.
    con_dato = [p for p in resultado if p[ordenar_por] is not None]
    sin_dato = [p for p in resultado if p[ordenar_por] is None]
    con_dato.sort(key=lambda p: p[ordenar_por], reverse=(orden == "desc"))
    resultado = con_dato + sin_dato

    # la página 1 empieza en 0, la 2 en por_pagina, etc.
    inicio = (pagina - 1) * por_pagina
    return {
        "total": len(resultado),
        "pagina": pagina,
        "por_pagina": por_pagina,
        "resultados": resultado[inicio:inicio + por_pagina],
    }


@app.get("/v1/peliculas/{pelicula_id}", response_model=Pelicula)
def ver_pelicula(pelicula_id: int):
    return buscar_pelicula(pelicula_id)


@app.post("/v1/peliculas", response_model=Pelicula, status_code=201,
          dependencies=[Depends(comprobar_api_key)])
def crear_pelicula(pelicula: PeliculaNueva):
    nuevo_id = max(peliculas, default=0) + 1
    peliculas[nuevo_id] = {"id": nuevo_id, **pelicula.model_dump()}
    return peliculas[nuevo_id]


@app.put("/v1/peliculas/{pelicula_id}", response_model=Pelicula,
         dependencies=[Depends(comprobar_api_key)])
def reemplazar_pelicula(pelicula_id: int, pelicula: PeliculaNueva):
    buscar_pelicula(pelicula_id)
    peliculas[pelicula_id] = {"id": pelicula_id, **pelicula.model_dump()}
    return peliculas[pelicula_id]


@app.patch("/v1/peliculas/{pelicula_id}", response_model=Pelicula,
           dependencies=[Depends(comprobar_api_key)])
def modificar_pelicula(pelicula_id: int, cambios: PeliculaCambios):
    actual = buscar_pelicula(pelicula_id)
    # exclude_unset: solo los campos que el cliente ha enviado
    datos = cambios.model_dump(exclude_unset=True)
    for campo, valor in datos.items():
        # estos cuatro campos son obligatorios y no pueden quedarse en null
        if valor is None and campo in ("titulo", "anio", "presupuesto", "valoracion_imdb"):
            raise HTTPException(status_code=422, detail=f"El campo {campo} no puede ser null")
    actual.update(datos)
    return actual


@app.delete("/v1/peliculas/{pelicula_id}", status_code=204,
            dependencies=[Depends(comprobar_api_key)])
def borrar_pelicula(pelicula_id: int):
    buscar_pelicula(pelicula_id)
    del peliculas[pelicula_id]
