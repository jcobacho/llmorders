import re


class SQLValidationError(ValueError):
    pass


READ_ONLY_START_RE = re.compile(r"^\s*(select|with)\b", re.IGNORECASE | re.DOTALL)
FORBIDDEN_KEYWORDS_RE = re.compile(
    r"\b(insert|update|delete|drop|alter|create|replace|truncate|attach|detach|copy|call|merge|grant|revoke|pragma|vacuum)\b",
    re.IGNORECASE,
)
FROM_JOIN_OBJECT_RE = re.compile(r"\b(?:from|join)\s+([a-zA-Z_][\w\.]*)", re.IGNORECASE)


def _normalize_identifier(identifier: str) -> str:
    identifier = identifier.strip().strip('"').strip("`")
    if "." in identifier:
        identifier = identifier.split(".")[-1]
    return identifier.lower()


def validate_read_only_sql(sql: str, allowed_objects: set[str]) -> str:
    candidate = (sql or "").strip()
    if not candidate:
        raise SQLValidationError("SQL is empty")

    if "--" in candidate or "/*" in candidate:
        raise SQLValidationError("SQL comments are not allowed")

    if candidate.endswith(";"):
        candidate = candidate[:-1].strip()
    if ";" in candidate:
        raise SQLValidationError("Only one SQL statement is allowed")

    if not READ_ONLY_START_RE.match(candidate):
        raise SQLValidationError("Only SELECT statements are allowed")

    forbidden_match = FORBIDDEN_KEYWORDS_RE.search(candidate)
    if forbidden_match:
        raise SQLValidationError(f"Keyword '{forbidden_match.group(1).upper()}' is not allowed")

    referenced_objects = {
        _normalize_identifier(match.group(1))
        for match in FROM_JOIN_OBJECT_RE.finditer(candidate)
    }
    if not referenced_objects:
        raise SQLValidationError("Query must reference at least one allowed table or view")

    disallowed = [obj for obj in sorted(referenced_objects) if obj not in allowed_objects]
    if disallowed:
        raise SQLValidationError(f"Disallowed table/view referenced: {', '.join(disallowed)}")

    return candidate


def validate_orders_filter_sql(sql: str, allowed_objects: set[str]) -> str:
    candidate = validate_read_only_sql(sql, allowed_objects=allowed_objects)
    lowered = candidate.lower()

    if " from orders" not in lowered and " join orders" not in lowered:
        raise SQLValidationError("Filter query must read from orders")

    if "select" not in lowered or " id" not in lowered:
        raise SQLValidationError("Filter query must return order id")

    return candidate
