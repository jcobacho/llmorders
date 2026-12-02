from html import escape
from math import ceil

import duckdb
from fastapi import Depends, FastAPI, Query
from fastapi.exceptions import HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from src.dependencies import get_llm_client
from src.llm import LLMClient
from src.settings import settings
from src.sql_guard import SQLValidationError, validate_read_only_sql

app = FastAPI(title=settings.app_name)

PAGE_SIZE = 100
ALLOWED_QUERY_OBJECTS = {"orders", "vw_sales_by_month_country", "vw_top_10_customers"}
SCHEMA_CONTEXT = """
Allowed objects:
- orders(id, fecha, cliente, pais, producto, importe, estado)
- vw_sales_by_month_country(month, pais, total_orders, total_sales)
- vw_top_10_customers(cliente, total_orders, total_spent)

Rules:
- Generate a single read-only SELECT query.
- Use only the allowed objects.
""".strip()


class AskRequest(BaseModel):
    question: str


class AskResponse(BaseModel):
    sql: str
    rows: list[dict]


def _render_orders_html(rows: list[dict], page: int, total_rows: int, total_pages: int) -> str:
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
        f"<li class='page-item {prev_disabled}'><a class='page-link' href='/orders?page={prev_page}'>Previous</a></li>"
    )

    start = max(1, page - 2)
    end = min(total_pages, page + 2)
    for page_num in range(start, end + 1):
        active = "active" if page_num == page else ""
        nav_links.append(
            f"<li class='page-item {active}'><a class='page-link' href='/orders?page={page_num}'>{page_num}</a></li>"
        )

    nav_links.append(
        f"<li class='page-item {next_disabled}'><a class='page-link' href='/orders?page={next_page}'>Next</a></li>"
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
    </div>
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


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/orders", response_class=HTMLResponse)
def orders(page: int = Query(default=1, ge=1)) -> HTMLResponse:
    try:
        connection = duckdb.connect(settings.duckdb_path, read_only=True)
        try:
            total_rows = connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0]

            total_pages = max(1, ceil(total_rows / PAGE_SIZE))
            current_page = min(page, total_pages)
            offset = (current_page - 1) * PAGE_SIZE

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

    html = _render_orders_html(rows=rows, page=current_page, total_rows=total_rows, total_pages=total_pages)
    return HTMLResponse(content=html)


@app.post("/ask", response_model=AskResponse)
def ask_question(payload: AskRequest, llm_client: LLMClient = Depends(get_llm_client)) -> AskResponse:
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question must not be empty")

    try:
        generated_sql = llm_client.generate_sql(question=question, schema_context=SCHEMA_CONTEXT)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"LLM generation failed: {exc}") from exc

    try:
        validated_sql = validate_read_only_sql(generated_sql, allowed_objects=ALLOWED_QUERY_OBJECTS)
    except SQLValidationError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid SQL generated by LLM: {exc}") from exc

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
