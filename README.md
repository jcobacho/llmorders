# llmorders

Pequeño proyecto en Python para prueba técnica: generación de pedidos, limpieza de datos, carga en DuckDB y vistas SQL analíticas.

Estado actual:
- Generador de CSV con errores intencionales.
- Pipeline de limpieza y carga a DuckDB.
- Vistas SQL de ventas por mes/país y top 10 clientes.
- Arquitectura de adaptadores LLM con `gemini` por defecto y `openai` como alternativa.
- API FastAPI con healthcheck (`/health`), tabla HTML paginada (`/orders`) y endpoint NL->SQL (`/ask`).
- Filtro inteligente en `/orders` con `filter_id` para evitar llamadas repetidas al LLM durante la paginación.
- Página raíz (`/`) con formulario para preguntar y redireccionar a `/orders` filtrado.

## Requisitos

- Python 3.11+

## 1) Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2) Configuración

Copiar variables de entorno:

```bash
cp .env.example .env
```

Variables relevantes:
- `LLM_PROVIDER=gemini` (default)
- `LLM_MODEL=gemini-flash-latest`
- `GEMINI_API_KEY=...` (obligatoria si usas Gemini)
- `GEMINI_API_VERSION=v1beta` (recomendado para `gemini-flash-latest`)
- `OPENAI_API_KEY=...` (obligatoria si usas OpenAI)
- `DUCKDB_PATH=data/orders.duckdb`

Valores válidos del dataset para filtros:
- `pais`: `España`, `México`, `Argentina`, `Chile`, `Colombia`, `Perú`, `Portugal`
- `estado`: `pagado`, `pendiente`, `cancelado`

No subas `.env` al repositorio.

## 3) Generar datos de pedidos

```bash
python -m src.generate_data --rows 1200 --seed 42
```

Salida por defecto: `data/orders_raw.csv`.

El generador inyecta errores intencionales:
- duplicados,
- fechas inválidas,
- importes vacíos.

## 4) Limpiar y cargar a DuckDB

```bash
python -m src.clean_load --input data/orders_raw.csv --output data/orders_clean.csv
```

Esto:
- limpia y deduplica,
- elimina fechas inválidas,
- elimina importes vacíos/no numéricos,
- elimina importes negativos,
- permite importes en `0` (órdenes gratis),
- escribe/actualiza tabla `orders` en `data/orders.duckdb`.

## 5) Crear vistas SQL

Aplicar vistas en DuckDB:

```bash
python -c "import duckdb; c=duckdb.connect('data/orders.duckdb'); c.execute(open('sql/02_views.sql','r',encoding='utf-8').read()); c.close()"
```

Vistas creadas:
- `vw_sales_by_month_country`
- `vw_top_10_customers`

## 6) Levantar API

```bash
uvicorn src.app:app --reload
```

Healthcheck:

```bash
curl http://127.0.0.1:8000/health
```

Entrada principal del flujo con chat/filtro:

```bash
xdg-open "http://127.0.0.1:8000/"
```

Ver tabla HTML de órdenes con paginación (100 por página):

```bash
xdg-open "http://127.0.0.1:8000/orders?page=1"
```

Hacer pregunta en lenguaje natural (LLM -> SQL read-only validado):

```bash
curl -X POST "http://127.0.0.1:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"question": "cuánto vendimos en España en marzo"}'
```

Comportamiento de errores:
- si falla el LLM, responde `502` con detalle claro,
- si el SQL generado no es válido o no es read-only, responde `400`,
- si falla la ejecución SQL, responde `400` con detalle.

Crear filtro paginable (una llamada LLM y luego solo DB en cambios de página):

```bash
curl -X POST "http://127.0.0.1:8000/filters" \
  -H "Content-Type: application/json" \
  -d '{"question": "órdenes pagadas de España"}'
```

Respuesta esperada:

```json
{
  "filter_id": "...",
  "sql": "SELECT id FROM orders ..."
}
```

Usa el `filter_id` en la lista de órdenes:

```bash
xdg-open "http://127.0.0.1:8000/orders?page=1&filter_id=TU_FILTER_ID"
```

## 7) Tests

```bash
pytest -q
```

Actualmente hay tests de:
- limpieza de datos,
- configuración/factory del adaptador LLM.
- validación de SQL read-only,
- endpoint `/ask` con LLM simulado,
- flujo `/filters` + `filter_id`,
- página raíz `/`.

## Decisiones técnicas

- DuckDB para ejecución local simple (sin servidor).
- Adaptador LLM con patrón Strategy + Factory para intercambiar proveedor por `env`.
- Gemini por defecto, OpenAI como alternativa.

## Qué haría con más tiempo

- Validador SQL más robusto con parser SQL dedicado.
- Tests de integración sobre DB temporal.
- Usar un framework de frontend (por ejemplo React o Vue) para separar mejor la interfaz en componentes y facilitar mantenimiento.
- Observabilidad (logs estructurados y métricas).

## Uso de IA en el proyecto

- Pedí ayuda para definir arquitectura modular (ETL, API, SQL guard, adaptadores LLM).
- Pedí ayuda para perfeccionar el contexto para los LLM debido a resultados poco favorables.
- Acepté sugerencias sobre separación por capas, validación defensiva y commits incrementales.
- Corregí manualmente decisiones de proveedor para dejar `gemini` como default y restringir a `gemini/openai`.
- Corregí la estructura inicial para los LLM por una estructura más flexible usando patrones de diseño.
- Ajusté manualmente la configuración para almacenamiento local en DuckDB y claves por `env`.
