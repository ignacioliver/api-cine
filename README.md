# API de cine

Proyecto final del módulo **APIs y Servicios de Datos** (Máster en Data Engineering, MLOps & Arquitectura Cloud, PontIA).

Autor: Ignacio Oliver

API REST hecha con FastAPI que sirve un catálogo de **2.986 películas** con su año, género, director, presupuesto, recaudación mundial y nota de IMDB. Permite buscarlas con filtros, ordenarlas y paginarlas, y también crear, reemplazar, modificar y borrar películas.

Algunas preguntas que se pueden responder con ella:

- ¿Cuáles son las películas mejor valoradas de terror desde el año 2000?
- ¿Qué ha recaudado más en todo el mundo de un director concreto?
- ¿Qué películas tuvieron un presupuesto enorme y una nota baja?

URL pública: _(añadir aquí la dirección de Render cuando esté desplegada)_

## Los datos

El dataset es `movies` del repositorio abierto [vega-datasets](https://github.com/vega/vega-datasets). El script `descargar_datos.py` hace un pequeño ETL:

1. **Extrae** el JSON original (3.201 películas).
2. **Transforma**: descarta las que no tienen título, presupuesto o nota de IMDB, saca el año de la fecha de estreno y pone nombres de columna en español.
3. **Carga** el resultado en `data/peliculas.csv`.

El CSV ya viene incluido. Hay datos que faltan en muchas películas (director, género, duración...) y se devuelven como `null`. Los importes están en dólares.

## Estructura

```
api_cine/
├── main.py               # la API
├── descargar_datos.py    # ETL: descarga y limpia el dataset
├── data/peliculas.csv    # datos ya limpios
├── test_api.py           # tests con pytest
├── requirements.txt
├── Dockerfile
├── render.yaml           # configuración opcional para Render
├── DESPLIEGUE_RENDER.md  # paso a paso para publicarla
└── README.md
```

## Cómo ejecutarlo en local

Hace falta Python 3.10 o superior. Desde la carpeta del proyecto:

```bash
# 1. Crear y activar el entorno virtual
python -m venv .venv
.venv\Scripts\activate          # en macOS o Linux: source .venv/bin/activate

# 2. Instalar las librerías
pip install -r requirements.txt

# 3. Arrancar la API
uvicorn main:app --reload
```

Abre http://127.0.0.1:8000/docs para probarla desde el navegador.

### Con Docker

```bash
docker build -t api-cine .
docker run -p 8000:8000 api-cine
```

## Endpoints

| Método | Ruta | Qué hace | Códigos |
|--------|------|----------|---------|
| GET | `/health` | Comprueba que la API está viva | 200 |
| GET | `/v1/generos` | Lista los géneros disponibles | 200 |
| GET | `/v1/peliculas` | Listado con filtros, orden y paginación | 200 · 422 |
| GET | `/v1/peliculas/{id}` | Detalle de una película | 200 · 404 |
| POST | `/v1/peliculas` | Crear una película | 201 · 401 · 422 |
| PUT | `/v1/peliculas/{id}` | Reemplazarla entera | 200 · 401 · 404 · 422 |
| PATCH | `/v1/peliculas/{id}` | Cambiar solo algunos campos | 200 · 401 · 404 · 422 |
| DELETE | `/v1/peliculas/{id}` | Borrarla | 204 · 401 · 404 |

### Parámetros del listado

| Parámetro | Descripción |
|-----------|-------------|
| `buscar` | texto que debe contener el título |
| `genero` | género exacto (ver `/v1/generos`), da igual mayúsculas o minúsculas |
| `director` | texto que debe contener el nombre del director |
| `anio_desde`, `anio_hasta` | rango de años de estreno |
| `valoracion_min` | nota mínima de IMDB (0 a 10) |
| `ordenar_por` | `id`, `anio`, `valoracion_imdb`, `presupuesto` o `recaudacion_mundial` |
| `orden` | `asc` o `desc` |
| `pagina` | número de página, desde 1 |
| `por_pagina` | de 1 a 100 (por defecto 10) |

Ejemplos:

```
/v1/peliculas?genero=Horror&anio_desde=2000&valoracion_min=6&ordenar_por=valoracion_imdb&orden=desc
/v1/peliculas?director=nolan&ordenar_por=recaudacion_mundial&orden=desc
/v1/peliculas?buscar=star&por_pagina=5&pagina=2
```

La respuesta incluye `total`, el número de películas que cumplen los filtros. Las películas que no tienen el dato por el que se ordena aparecen al final.

### API key

POST, PUT, PATCH y DELETE necesitan la cabecera `X-API-Key`. Por defecto vale `clave-secreta-123`; se cambia con la variable de entorno `API_KEY`.

```bash
curl -X PATCH http://127.0.0.1:8000/v1/peliculas/1 \
  -H "X-API-Key: clave-secreta-123" \
  -H "Content-Type: application/json" \
  -d '{"valoracion_imdb": 8.0}'
```

En `/docs`, en los endpoints que la piden, hay un campo `x-api-key` donde escribir la clave antes de pulsar Execute.

## Tests

```bash
pytest
```

15 tests con `TestClient`: listado, paginación, filtros, búsqueda, orden, detalle, 404, 422, 401 y las operaciones de crear, reemplazar, modificar y borrar.

## Notas

- Los datos viven en un diccionario en memoria: los cambios se pierden al parar o reiniciar la API.
- Es una muestra de películas, casi todas estrenadas hasta 2010 (unas pocas tienen fechas posteriores en el dataset original), no un catálogo actualizado.
