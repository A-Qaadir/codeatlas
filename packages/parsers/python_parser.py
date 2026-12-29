"""Python symbol extraction using the standard-library ``ast`` module.

Reliable and dependency-free. Extracts classes (with base classes), functions,
methods, module/class-level variables, and import statements with source lines.
"""

from __future__ import annotations

import ast

from schemas.symbols import ParsedImport, ParseResult, ParsedSymbol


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
