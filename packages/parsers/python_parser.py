"""Python symbol extraction using the standard-library ``ast`` module.

Reliable and dependency-free. Extracts classes (with base classes), functions,
methods, module/class-level variables, and import statements with source lines.
"""

from __future__ import annotations

import ast

from schemas.symbols import ParsedImport, ParsedRoute, ParseResult, ParsedSymbol

_HTTP_METHODS = {"get", "post", "put", "delete", "patch", "head", "options", "trace"}


def parse_python(source: str, module: str) -> ParseResult:
    result = ParseResult(language="python")

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        result.errors.append(f"syntax error: {exc.msg} (line {exc.lineno})")
        return result

    def qualify(prefix: str, name: str) -> str:
        return f"{prefix}.{name}" if prefix else name

    def end_line(node: ast.AST, default: int) -> int:
        return getattr(node, "end_lineno", None) or default

    def walk(body: list[ast.stmt], prefix: str, container: str) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                kind = "method" if container == "class" else "function"
                qn = qualify(prefix, node.name)
                result.symbols.append(
                    ParsedSymbol(
                        kind=kind,
                        name=node.name,
                        qualified_name=qn,
                        start_line=node.lineno,
                        end_line=end_line(node, node.lineno),
                    )
                )
                result.routes.extend(_routes_from_decorators(node))
                walk(node.body, qn, "function")

            elif isinstance(node, ast.ClassDef):
                qn = qualify(prefix, node.name)
                bases = tuple(_unparse(b) for b in node.bases)
                result.symbols.append(
                    ParsedSymbol(
                        kind="class",
                        name=node.name,
                        qualified_name=qn,
                        start_line=node.lineno,
                        end_line=end_line(node, node.lineno),
                        bases=bases,
                    )
                )
                walk(node.body, qn, "class")

            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                _handle_import(node, result)

            elif isinstance(node, (ast.Assign, ast.AnnAssign)) and container in {
                "module",
                "class",
            }:
                for name in _assignment_names(node):
                    result.symbols.append(
                        ParsedSymbol(
                            kind="variable",
                            name=name,
                            qualified_name=qualify(prefix, name),
                            start_line=node.lineno,
                            end_line=end_line(node, node.lineno),
                        )
                    )

    walk(tree.body, module, "module")
    return result


def _string_arg(call: ast.Call) -> str | None:
    for arg in call.args:
        if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
            return arg.value
    return None


def _methods_kwarg(call: ast.Call) -> list[str] | None:
    for kw in call.keywords:
        if kw.arg == "methods" and isinstance(kw.value, (ast.List, ast.Tuple)):
            vals = [
                e.value.upper()
                for e in kw.value.elts
                if isinstance(e, ast.Constant) and isinstance(e.value, str)
            ]
            return vals or None
    return None


def _routes_from_decorators(node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[ParsedRoute]:
    """Detect FastAPI/Starlette (``@router.get("/x")``) and Flask (``@app.route``) routes."""
    routes: list[ParsedRoute] = []
    for dec in node.decorator_list:
        if not isinstance(dec, ast.Call) or not isinstance(dec.func, ast.Attribute):
            continue
        attr = dec.func.attr.lower()
        path = _string_arg(dec)
        if path is None:
            continue
        line = getattr(dec, "lineno", node.lineno)
        if attr in _HTTP_METHODS:
            routes.append(
                ParsedRoute(method=attr.upper(), path=path, handler=node.name, framework="fastapi", line=line)
            )
        elif attr == "websocket":
            routes.append(
                ParsedRoute(method="WS", path=path, handler=node.name, framework="fastapi", line=line)
            )
        elif attr == "api_route":
            for m in _methods_kwarg(dec) or ["GET"]:
                routes.append(
                    ParsedRoute(method=m, path=path, handler=node.name, framework="fastapi", line=line)
                )
        elif attr == "route":  # Flask
            for m in _methods_kwarg(dec) or ["GET"]:
                routes.append(
                    ParsedRoute(method=m, path=path, handler=node.name, framework="flask", line=line)
                )
    return routes


def _unparse(node: ast.AST) -> str:
    try:
        return ast.unparse(node)
    except Exception:  # pragma: no cover - defensive
        return getattr(node, "id", "?")


def _assignment_names(node: ast.Assign | ast.AnnAssign) -> list[str]:
    names: list[str] = []
    targets = node.targets if isinstance(node, ast.Assign) else [node.target]
    for target in targets:
        if isinstance(target, ast.Name):
            names.append(target.id)
    return names


def _handle_import(node: ast.Import | ast.ImportFrom, result: ParseResult) -> None:
    raw = _unparse(node)
    if isinstance(node, ast.Import):
        for alias in node.names:
            result.imports.append(
                ParsedImport(
                    module=alias.name,
                    names=(),
                    is_relative=False,
                    start_line=node.lineno,
                    raw=raw,
                )
            )
    else:  # ImportFrom
        level = node.level or 0
        module = ("." * level) + (node.module or "")
        result.imports.append(
            ParsedImport(
                module=module,
                names=tuple(a.name for a in node.names),
                is_relative=level > 0,
                start_line=node.lineno,
                raw=raw,
            )
        )
