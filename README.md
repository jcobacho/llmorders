# llmorders

Pequeno proyecto en Python para prueba tecnica: generacion de pedidos, limpieza de datos, carga en PostgreSQL y vistas SQL analiticas.

Estado actual:
- Generador de CSV con errores intencionales.
- Pipeline de limpieza y carga a PostgreSQL.
- Vistas SQL de ventas por mes/pais y top 10 clientes.
- Arquitectura de adaptadores LLM con `gemini` por defecto y `openai` como alternativa.
- API FastAPI base con healthcheck (`/health`).

## Requisitos

- Python 3.11+
- Docker + Docker Compose

## 1) Instalacion

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## 2) Configuracion

Copiar variables de entorno:

```bash
cp .env.example .env
```

Variables relevantes:
- `LLM_PROVIDER=gemini` (default)
- `LLM_MODEL=gemini-flash-latest`
- `GEMINI_API_KEY=...` (obligatoria si usas Gemini)
- `OPENAI_API_KEY=...` (obligatoria si usas OpenAI)

No subas `.env` al repositorio.

## 3) Levantar PostgreSQL

```bash
docker compose up -d
```

El contenedor ejecuta `sql/init/01_bootstrap.sql` automaticamente en el primer arranque para crear roles y esquema base.

## 4) Generar datos de pedidos

```bash
python src/generate_data.py --rows 1200 --seed 42
```

Salida por defecto: `data/orders_raw.csv`.

El generador inyecta errores intencionales:
- duplicados,
- fechas invalidas,
- importes vacios.

## 5) Limpiar y cargar a PostgreSQL

```bash
python src/clean_load.py --input data/orders_raw.csv --output data/orders_clean.csv
```

Esto:
- limpia y deduplica,
- crea `analytics.orders` si no existe,
- trunca y recarga `analytics.orders` usando `DATABASE_URL_WRITER`.

## 6) Crear vistas SQL

Aplicar vistas:

```bash
docker compose exec -T postgres psql -U postgres -d llmorders -f sql/02_views.sql
```

Vistas creadas:
- `analytics.vw_sales_by_month_country`
- `analytics.vw_top_10_customers`

## 7) Levantar API

```bash
uvicorn src.app:app --reload
```

Healthcheck:

```bash
curl http://127.0.0.1:8000/health
```

Ver tabla HTML de ordenes con paginacion (100 por pagina):

```bash
xdg-open "http://127.0.0.1:8000/orders?page=1"
```

## 8) Tests

```bash
pytest -q
```

Actualmente hay tests de:
- limpieza de datos,
- configuracion/factory del adaptador LLM.

## Decisiones tecnicas

- PostgreSQL en Docker para entorno reproducible.
- Roles separados (`orders_writer`, `orders_reader`) para principio de minimo privilegio.
- Adaptador LLM con patron Strategy + Factory para intercambiar proveedor por `env`.
- Gemini por defecto, OpenAI como alternativa.

## Que haria con mas tiempo

- Endpoint `/ask` completo (NL -> SQL -> validacion -> ejecucion read-only).
- Validador SQL mas robusto con parser SQL dedicado.
- Tests de integracion con DB en contenedor efimero.
- Dockerfile y comando unico de bootstrap.
- Observabilidad (logs estructurados y metricas).

## Uso de IA en el proyecto

- Pedi ayuda para definir arquitectura modular (ETL, API, SQL guard, adaptadores LLM).
- Acepte sugerencias sobre separacion por capas, validacion defensiva y commits incrementales.
- Corregi manualmente decisiones de proveedor para dejar `gemini` como default y restringir a `gemini/openai`.
- Ajuste manualmente configuracion de seguridad para roles de base de datos y claves por `env`.
