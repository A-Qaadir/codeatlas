"""Read-side queries for source content, symbol listing and search."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.storage import project_source_dir
from app.models import File, Symbol

_SEARCH_LIMIT = 50
_SYMBOL_LIMIT = 2000


def get_file_content(
    settings: Settings, project_id: int, file: File, max_bytes: int
) -> dict | None:
    """Read a stored source file, size-capped. Returns None if unavailable.

    Defends against path traversal even though ``file.path`` comes from our own
    (already validated) discovery walk.
    """
    base = project_source_dir(settings, project_id).resolve()
    target = (base / file.path).resolve()
    if not target.is_relative_to(base) or not target.is_file():
        return None

    raw = target.read_bytes()
    truncated = len(raw) > max_bytes
    text = raw[:max_bytes].decode("utf-8", errors="replace")
    return {
        "id": file.id,
        "path": file.path,
        "language": file.language,
        "content": text,
        "truncated": truncated,
        "lines": text.count("\n") + 1 if text else 0,
    }


def _symbol_row(symbol: Symbol, path: str) -> dict:
    return {
        "id": symbol.id,
        "file_id": symbol.file_id,
        "path": path,
        "kind": symbol.kind,
        "name": symbol.name,
        "qualified_name": symbol.qualified_name,
        "start_line": symbol.start_line,
        "end_line": symbol.end_line,
    }


def list_symbols(
    db: Session,
    project_id: int,
    file_id: int | None = None,
    kind: str | None = None,
) -> list[dict]:
    stmt = (
        select(Symbol, File.path)
        .join(File, Symbol.file_id == File.id)
        .where(File.project_id == project_id)
    )
    if file_id is not None:
        stmt = stmt.where(Symbol.file_id == file_id)
    if kind:
        stmt = stmt.where(Symbol.kind == kind)
    stmt = stmt.order_by(File.path, Symbol.start_line).limit(_SYMBOL_LIMIT)
    return [_symbol_row(sym, path) for sym, path in db.execute(stmt).all()]


def search(db: Session, project_id: int, q: str) -> dict:
    term = q.strip()
    if not term:
        return {"files": [], "symbols": []}
    like = f"%{term}%"

    files = db.execute(
        select(File.id, File.path, File.language)
        .where(File.project_id == project_id, File.path.ilike(like))
        .order_by(func.length(File.path), File.path)
        .limit(_SEARCH_LIMIT)
    ).all()

    symbol_stmt = (
        select(Symbol, File.path)
        .join(File, Symbol.file_id == File.id)
        .where(File.project_id == project_id, Symbol.name.ilike(like))
        .order_by(func.length(Symbol.name), Symbol.name)
        .limit(_SEARCH_LIMIT)
    )
    symbols = [_symbol_row(sym, path) for sym, path in db.execute(symbol_stmt).all()]

    return {
        "files": [{"id": i, "path": p, "language": lang} for i, p, lang in files],
        "symbols": symbols,
    }
