from html import escape
from math import ceil
from urllib.parse import quote_plus

import duckdb
from fastapi import Depends, FastAPI, Query
from fastapi.exceptions import HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.dependencies import get_llm_client
from src.filter_store import filter_store
from src.llm import LLMClient
from src.settings import settings
from src.sql_guard import SQLValidationError, validate_orders_filter_sql, validate_read_only_sql

app = FastAPI(title=settings.app_name)

PAGE_SIZE = 100
ALLOWED_QUERY_OBJECTS = {"orders", "vw_sales_by_month_country", "vw_top_10_customers"}
ASK_CONTEXT = """
Allowed objects:
- orders(id, fecha, cliente, pais, producto, importe, estado)
- vw_sales_by_month_country(month, pais, total_orders, total_sales)
- vw_top_10_customers(cliente, total_orders, total_spent)

Valid values:
- pais: España, Mexico, Argentina, Chile, Colombia, Peru, Portugal
- estado: pagado, pendiente, cancelado

Data period:
- orders.fecha spans 2024-01-01 to 2024-12-31.
- If the user asks for a month without year (for example "marzo"), use year 2024.

Rules:
- Generate a single read-only SELECT query.
- Use only the allowed objects.
- Use exact values from the valid lists when filtering by pais or estado.
- Return SQL only, with no markdown and no explanation text.
- Return exactly one SQL statement.
""".strip()

FILTER_CONTEXT = """
Allowed objects:
- orders(id, fecha, cliente, pais, producto, importe, estado)

Valid values:
- pais: España, Mexico, Argentina, Chile, Colombia, Peru, Portugal
- estado: pagado, pendiente, cancelado

Data period:
- orders.fecha spans 2024-01-01 to 2024-12-31.
- If the user asks for a month without year (for example "marzo"), use year 2024.

Filter mode rules:
- Return exactly one SQL statement.
- Return SQL only, with no markdown and no explanation text.
- The SQL must be exactly a filter-id query shape: SELECT id FROM orders WHERE ...
- The selected column must be id from orders (id or alias.id).
- Do not use SELECT *.
- Do not use aggregate functions (SUM, COUNT, AVG, MIN, MAX).
- Do not use GROUP BY, HAVING, UNION, subqueries, or CTEs.
- Use exact values from the valid lists when filtering by pais or estado.
""".strip()


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    sql: str
    rows: list[dict]


class FilterRequest(BaseModel):
    question: str


class FilterResponse(BaseModel):
    filter_id: str
    sql: str


def _render_orders_html(
    rows: list[dict],
    page: int,
    total_rows: int,
    total_pages: int,
    active_filter_id: str = "",
    active_filter_question: str = "",
    filter_error: str = "",
) -> str:
    query_suffix = f"&filter_id={quote_plus(active_filter_id)}" if active_filter_id else ""

    body_rows = []
    for row in rows:
        body_rows.append(
            "<tr>"
            f"<td>{row['id']}</td>"
            f"<td>{escape(str(row['fecha']))}</td>"
            f"<td>{escape(str(row['cliente']))}</td>"
            f"<td>{escape(str(row['pais']))}</td>"
            f"<td>{escape(str(row['producto']))}</td>"
            f"<td class='text-end'>{float(row['importe']):,.2f}</td>"
            f"<td>{escape(str(row['estado']))}</td>"
            "</tr>"
        )

    if not body_rows:
        body_rows = ["<tr><td colspan='7' class='text-center text-muted py-4'>No hay datos</td></tr>"]

    nav_links = []
    prev_page = max(1, page - 1)
    next_page = min(total_pages, page + 1)

    prev_disabled = "disabled" if page <= 1 else ""
    next_disabled = "disabled" if page >= total_pages else ""

    nav_links.append(
        f"<li class='page-item {prev_disabled}'><a class='page-link' href='/orders?page={prev_page}{query_suffix}'>Previous</a></li>"
    )

    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    for page_num in range(start, end + 1):
        active = "active" if page_num == page else ""
        nav_links.append(
            f"<li class='page-item {active}'><a class='page-link' href='/orders?page={page_num}{query_suffix}'>{page_num}</a></li>"
        )

    nav_links.append(
        f"<li class='page-item {next_disabled}'><a class='page-link' href='/orders?page={next_page}{query_suffix}'>Next</a></li>"
    )

    filter_banner = ""
    if active_filter_id and active_filter_question:
        filter_banner = (
            "<div class='alert alert-info d-flex justify-content-between align-items-center mb-3'>"
            f"<div><strong>Filtro activo:</strong> {escape(active_filter_question)}</div>"
            "<a href='/orders?page=1' class='btn btn-sm btn-outline-secondary'>Limpiar filtro</a>"
            "</div>"
        )
    elif filter_error:
        filter_banner = (
            "<div class='alert alert-warning d-flex justify-content-between align-items-center mb-3'>"
            f"<div>{escape(filter_error)}</div>"
            "<a href='/orders?page=1' class='btn btn-sm btn-outline-secondary'>Volver</a>"
            "</div>"
        )

    return f"""
<!doctype html>
<html lang='es'>
  <head>
    <meta charset='utf-8'>
    <meta name='viewport' content='width=device-width, initial-scale=1'>
    <title>Orders</title>
    <link href='https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css' rel='stylesheet'>
  </head>
  <body class='bg-light'>
    <div class='container py-4'>
      <div class='d-flex justify-content-between align-items-center mb-3'>
        <h1 class='h3 mb-0'>Orders</h1>
        <span class='badge text-bg-primary'>Total rows: {total_rows}</span>
      </div>
      {filter_banner}
      <div class='card shadow-sm'>
        <div class='card-body'>
          <div class='mb-3 text-muted'>Page {page} of {total_pages} (showing {PAGE_SIZE} per page)</div>
          <div class='table-responsive'>
            <table class='table table-striped table-hover align-middle'>
              <thead class='table-dark'>
                <tr>
                  <th>ID</th>
                  <th>Fecha</th>
                  <th>Cliente</th>
                  <th>Pais</th>
                  <th>Producto</th>
                  <th class='text-end'>Importe</th>
                  <th>Estado</th>
                </tr>
              </thead>
              <tbody>
                {''.join(body_rows)}
              </tbody>
            </table>
          </div>
          <nav aria-label='Orders pagination'>
            <ul class='pagination justify-content-center mb-0'>
              {''.join(nav_links)}
            </ul>
          </nav>
        </div>
      </div>

      <button
        type='button'
        class='btn btn-primary rounded-circle shadow'
        style='position: fixed; right: 24px; bottom: 24px; width: 56px; height: 56px; z-index: 1055;'
        data-bs-toggle='modal'
        data-bs-target='#askModal'
        aria-label='Open query chat'
      >
        ?
      </button>

      <div class='modal fade' id='askModal' tabindex='-1' aria-hidden='true'>
        <div class='modal-dialog'>
          <div class='modal-content'>
            <div class='modal-header'>
              <h5 class='modal-title'>Filtrar ordenes con IA</h5>
              <button type='button' class='btn-close' data-bs-dismiss='modal' aria-label='Close'></button>
            </div>
            <div class='modal-body'>
              <div id='askError' class='alert alert-danger d-none' role='alert'></div>
              <label for='askQuestion' class='form-label'>Pregunta</label>
              <textarea class='form-control' id='askQuestion' rows='3' placeholder='Ej: ordenes pagadas de España en marzo'></textarea>
            </div>
            <div class='modal-footer'>
              <button type='button' class='btn btn-secondary' data-bs-dismiss='modal'>Cancelar</button>
              <button type='button' class='btn btn-primary' id='askSubmit'>Aplicar filtro</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <script src='https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js'></script>
    <script>
      (function() {{
        const button = document.getElementById('askSubmit');
        const questionInput = document.getElementById('askQuestion');
        const errorBox = document.getElementById('askError');

        async function submitQuestion() {{
          const question = questionInput.value.trim();
          if (!question) {{
            errorBox.textContent = 'La pregunta no puede estar vacia.';
            errorBox.classList.remove('d-none');
            return;
          }}

          button.disabled = true;
          button.textContent = 'Procesando...';
          errorBox.classList.add('d-none');

          try {{
            const response = await fetch('/filters', {{
              method: 'POST',
              headers: {{ 'Content-Type': 'application/json' }},
              body: JSON.stringify({{ question }})
            }});
            const data = await response.json();
            if (!response.ok) {{
              throw new Error(data.detail || 'No se pudo crear el filtro');
            }}
            window.location.href = `/orders?page=1&filter_id=${{encodeURIComponent(data.filter_id)}}`;
          }} catch (err) {{
            errorBox.textContent = err.message;
            errorBox.classList.remove('d-none');
            button.disabled = false;
            button.textContent = 'Aplicar filtro';
          }}
        }}

        button.addEventListener('click', submitQuestion);
      }})();
    </script>
  </body>
</html>
""".strip()


def _render_error_html(message: str) -> str:
    return f"""
<!doctype html>
<html lang='en'>
  <head>
    <meta charset='utf-8'>
    <meta name='viewport' content='width=device-width, initial-scale=1'>
    <title>Orders error</title>
    <link href='https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css' rel='stylesheet'>
  </head>
  <body class='bg-light'>
    <div class='container py-4'>
      <div class='alert alert-danger' role='alert'>
        <h1 class='h5'>Unable to load orders</h1>
        <p class='mb-0'>{escape(message)}</p>
      </div>
    </div>
  </body>
</html>
""".strip()


def _render_home_html() -> str:
    return """
<!doctype html>
<html lang='es'>
  <head>
    <meta charset='utf-8'>
    <meta name='viewport' content='width=device-width, initial-scale=1'>
    <title>Orders Query</title>
    <link href='https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css' rel='stylesheet'>
  </head>
  <body class='bg-light'>
    <div class='container py-4'>
      <div class='d-flex justify-content-between align-items-center mb-3'>
        <h1 class='h3 mb-0'>Orders</h1>
        <a href='/orders?page=1' class='btn btn-outline-secondary btn-sm'>Ver todas</a>
      </div>

      <div class='card shadow-sm'>
        <div class='card-body'>
          <h2 class='h5'>Filtrar ordenes con IA</h2>
          <p class='text-muted mb-3'>Escribe una pregunta y te llevamos a la lista filtrada con paginacion.</p>

          <div id='askError' class='alert alert-danger d-none' role='alert'></div>

          <label for='askQuestion' class='form-label'>Pregunta</label>
          <textarea class='form-control mb-3' id='askQuestion' rows='4' placeholder='Ej: ordenes pagadas de España en marzo'></textarea>

          <div class='d-flex gap-2'>
            <button type='button' class='btn btn-primary' id='askSubmit'>Aplicar filtro</button>
            <a href='/orders?page=1' class='btn btn-light border'>Cancelar</a>
          </div>
        </div>
      </div>
    </div>

    <script>
      (function() {
        const button = document.getElementById('askSubmit');
        const questionInput = document.getElementById('askQuestion');
        const errorBox = document.getElementById('askError');

        async function submitQuestion() {
          const question = questionInput.value.trim();
          if (!question) {
            errorBox.textContent = 'La pregunta no puede estar vacia.';
            errorBox.classList.remove('d-none');
            return;
          }

          button.disabled = true;
          button.textContent = 'Procesando...';
          errorBox.classList.add('d-none');

          try {
            const response = await fetch('/filters', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ question })
            });
            const data = await response.json();
            if (!response.ok) {
              throw new Error(data.detail || 'No se pudo crear el filtro');
            }
            window.location.href = `/orders?page=1&filter_id=${encodeURIComponent(data.filter_id)}`;
          } catch (err) {
            errorBox.textContent = err.message;
            errorBox.classList.remove('d-none');
            button.disabled = false;
            button.textContent = 'Aplicar filtro';
          }
        }

        button.addEventListener('click', submitQuestion);
      })();
    </script>
  </body>
</html>
""".strip()


@app.get("/", response_class=HTMLResponse)
def home() -> HTMLResponse:
    return HTMLResponse(content=_render_home_html())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


def _generate_sql_from_llm(question: str, llm_client: LLMClient, filter_mode: bool = False) -> str:
    prompt_context = FILTER_CONTEXT if filter_mode else ASK_CONTEXT

    try:
        generated_sql = llm_client.generate_sql(question=question, schema_context=prompt_context)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM generation failed: {exc}") from exc

    try:
        if filter_mode:
            return validate_orders_filter_sql(generated_sql, allowed_objects=ALLOWED_QUERY_OBJECTS)
        return validate_read_only_sql(generated_sql, allowed_objects=ALLOWED_QUERY_OBJECTS)
    except SQLValidationError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid SQL generated by LLM: {exc}") from exc


@app.get("/orders", response_class=HTMLResponse)
def orders(page: int = Query(default=1, ge=1), filter_id: str = Query(default="")) -> HTMLResponse:
    active_filter_id = ""
    active_filter_question = ""
    filter_sql = ""
    filter_error = ""

    if filter_id:
        entry = filter_store.get(filter_id)
        if entry is None:
            filter_error = "El filtro ya no existe o expiro. Vuelve a preguntar en el chat."
        else:
            active_filter_id = entry.filter_id
            active_filter_question = entry.question
            filter_sql = entry.sql

    try:
        connection = duckdb.connect(settings.duckdb_path, read_only=True)
        try:
            if filter_sql:
                total_rows = connection.execute(
                    f"SELECT COUNT(*) FROM orders o WHERE o.id IN ({filter_sql})"
                ).fetchone()[0]
            else:
                total_rows = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

            total_pages = max(1, ceil(total_rows / PAGE_SIZE))
            current_page = min(page, total_pages)
            offset = (current_page - 1) * PAGE_SIZE

            if filter_sql:
                results = connection.execute(
                    f"""
                    SELECT o.id, o.fecha, o.cliente, o.pais, o.producto, o.importe, o.estado
                    FROM orders o
                    WHERE o.id IN ({filter_sql})
                    ORDER BY o.fecha DESC, o.id DESC
                    LIMIT ? OFFSET ?
                    """,
                    [PAGE_SIZE, offset],
                ).fetchall()
            else:
                results = connection.execute(
                    """
                    SELECT id, fecha, cliente, pais, producto, importe, estado
                    FROM orders
                    ORDER BY fecha DESC, id DESC
                    LIMIT ? OFFSET ?
                    """,
                    [PAGE_SIZE, offset],
                ).fetchall()
            rows = [
                {
                    "id": row[0],
                    "fecha": row[1],
                    "cliente": row[2],
                    "pais": row[3],
                    "producto": row[4],
                    "importe": row[5],
                    "estado": row[6],
                }
                for row in results
            ]
        finally:
            connection.close()
    except Exception as exc:
        return HTMLResponse(content=_render_error_html(str(exc)), status_code=500)

    html = _render_orders_html(
        rows=rows,
        page=current_page,
        total_rows=total_rows,
        total_pages=total_pages,
        active_filter_id=active_filter_id,
        active_filter_question=active_filter_question,
        filter_error=filter_error,
    )
    return HTMLResponse(content=html)


@app.post("/ask", response_model=AskResponse)
def ask_question(payload: AskRequest, llm_client: LLMClient = Depends(get_llm_client)) -> AskResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty")

    validated_sql = _generate_sql_from_llm(question, llm_client, filter_mode=False)

    try:
        connection = duckdb.connect(settings.duckdb_path, read_only=True)
        try:
            cursor = connection.execute(validated_sql)
            columns = [column[0] for column in cursor.description]
            rows = [dict(zip(columns, row)) for row in cursor.fetchall()]
        finally:
            connection.close()
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"SQL execution failed: {exc}") from exc

    return AskResponse(sql=validated_sql, rows=rows)


@app.post("/filters", response_model=FilterResponse)
def create_filter(payload: FilterRequest, llm_client: LLMClient = Depends(get_llm_client)) -> FilterResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty")

    validated_sql = _generate_sql_from_llm(question, llm_client, filter_mode=True)
    entry = filter_store.create(question=question, sql=validated_sql)
    return FilterResponse(filter_id=entry.filter_id, sql=entry.sql)
