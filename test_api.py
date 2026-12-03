# test_api.py - Tests con pytest y TestClient. Ejecutar con:  pytest
import pytest
from fastapi.testclient import TestClient

import main

cliente = TestClient(main.app)
CABECERA = {"X-API-Key": main.API_KEY}

NUEVA = {
    "titulo": "Mi película de prueba",
    "anio": 2020,
    "genero": "Drama",
    "director": "Alguien",
    "presupuesto": 1000000,
    "valoracion_imdb": 7.5,
}


@pytest.fixture(autouse=True)
def datos_limpios():
    # antes de cada test volvemos a los datos originales
    main.peliculas.clear()
    main.peliculas.update(main.cargar_datos())


def test_health():
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_generos():
    r = cliente.get("/v1/generos")
    assert r.status_code == 200
    assert "Drama" in r.json()


def test_listado_con_paginacion():
    r = cliente.get("/v1/peliculas?pagina=2&por_pagina=5")
    datos = r.json()
    assert r.status_code == 200
    assert datos["total"] == len(main.peliculas)
    assert len(datos["resultados"]) == 5
    assert datos["resultados"][0]["id"] == 6


def test_filtros():
    r = cliente.get("/v1/peliculas?genero=horror&anio_desde=2000&valoracion_min=6&por_pagina=100")
    datos = r.json()
    assert datos["total"] > 0
    for p in datos["resultados"]:
        assert p["genero"] == "Horror"
        assert p["anio"] >= 2000
        assert p["valoracion_imdb"] >= 6


def test_buscar_por_titulo():
    r = cliente.get("/v1/peliculas?buscar=godfather")
    assert r.json()["total"] >= 1


def test_ordenar_por_valoracion():
    r = cliente.get("/v1/peliculas?ordenar_por=valoracion_imdb&orden=desc&por_pagina=3")
    notas = [p["valoracion_imdb"] for p in r.json()["resultados"]]
    assert notas == sorted(notas, reverse=True)


def test_orden_no_valido():
    assert cliente.get("/v1/peliculas?ordenar_por=color").status_code == 422


def test_detalle_y_404():
    assert cliente.get("/v1/peliculas/1").status_code == 200
    r = cliente.get("/v1/peliculas/99999")
    assert r.status_code == 404
    assert r.json()["detail"] == "Película no encontrada"


def test_crear():
    r = cliente.post("/v1/peliculas", json=NUEVA, headers=CABECERA)
    assert r.status_code == 201
    assert r.json()["id"] == len(main.peliculas)


def test_crear_sin_api_key():
    assert cliente.post("/v1/peliculas", json=NUEVA).status_code == 401


def test_crear_con_dato_invalido():
    malo = {**NUEVA, "valoracion_imdb": 15}
    assert cliente.post("/v1/peliculas", json=malo, headers=CABECERA).status_code == 422


def test_put():
    r = cliente.put("/v1/peliculas/1", json=NUEVA, headers=CABECERA)
    assert r.status_code == 200
    assert r.json()["titulo"] == "Mi película de prueba"
    assert r.json()["id"] == 1


def test_patch():
    antes = cliente.get("/v1/peliculas/1").json()
    r = cliente.patch("/v1/peliculas/1", json={"valoracion_imdb": 9.9}, headers=CABECERA)
    assert r.status_code == 200
    assert r.json()["valoracion_imdb"] == 9.9
    assert r.json()["titulo"] == antes["titulo"]


def test_patch_null_en_campo_obligatorio():
    r = cliente.patch("/v1/peliculas/1", json={"titulo": None}, headers=CABECERA)
    assert r.status_code == 422


def test_borrar():
    assert cliente.delete("/v1/peliculas/1", headers=CABECERA).status_code == 204
    assert cliente.get("/v1/peliculas/1").status_code == 404
    assert cliente.delete("/v1/peliculas/1", headers=CABECERA).status_code == 404
