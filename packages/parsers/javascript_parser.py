"""JavaScript / TypeScript symbol extraction using Tree-sitter.

Extracts classes (with extends targets), methods, function declarations,
arrow/function consts, import statements and exports. Tree-sitter is tolerant of
errors, so partial files still yield useful symbols.
"""

from __future__ import annotations

from functools import lru_cache

from tree_sitter import Language, Node, Parser

from schemas.symbols import ParsedImport, ParsedRoute, ParseResult, ParsedSymbol

_EXPRESS_VERBS = {"get", "post", "put", "delete", "patch", "head", "options", "all"}
# Object names that denote an HTTP router/app, to avoid matching client calls
# like httpClient.get("/users") or axios.post("/x").
_ROUTER_NAMES = {"app", "router", "api", "server", "route", "routes"}


def _is_router_object(obj: "Node | None") -> bool:
    if obj is None:
        return False
    if obj.type == "identifier":
        name = _text(obj).lower()
        return name in _ROUTER_NAMES or name.endswith("router") or name.endswith("app")
    if obj.type == "member_expression":  # e.g. this.router, self.app
        prop = obj.child_by_field_name("property")
        if prop is not None:
            name = _text(prop).lower()
            return name in _ROUTER_NAMES or name.endswith("router") or name.endswith("app")
        return False
    if obj.type == "call_expression":  # express(), express.Router(), Router()
        txt = _text(obj).lower()
        return "express(" in txt or "router(" in txt
    return False

_DECL_TYPES = {
    "class_declaration",
    "abstract_class_declaration",
    "function_declaration",
    "generator_function_declaration",
    "lexical_declaration",
    "variable_declaration",
}
_FUNC_VALUE_TYPES = {"arrow_function", "function", "function_expression"}


@lru_cache(maxsize=None)
def _language(variant: str) -> Language:
    import tree_sitter_javascript as tsjs
    import tree_sitter_typescript as tsts

    if variant == "javascript":
        return Language(tsjs.language())
    if variant == "tsx":
        return Language(tsts.language_tsx())
    return Language(tsts.language_typescript())


def _text(node: Node) -> str:
    return node.text.decode("utf-8", "replace")


def _strip_quotes(s: str) -> str:
    if len(s) >= 2 and s[0] in "\"'`":
        return s[1:-1]
    return s


def _name_of(node: Node) -> str | None:
    field = node.child_by_field_name("name")
    if field is not None:
        return _text(field)
    for child in node.named_children:
        if child.type in {"identifier", "type_identifier", "property_identifier"}:
            return _text(child)
    return None


def parse_js_ts(source: str, module: str, language: str, *, tsx: bool = False) -> ParseResult:
    result = ParseResult(language=language)
    variant = "javascript" if language == "javascript" else ("tsx" if tsx else "typescript")

    parser = Parser(_language(variant))
    tree = parser.parse(source.encode("utf-8"))
    root = tree.root_node

    def qualify(name: str) -> str:
        return f"{module}.{name}" if module else name

    def add(kind: str, name: str, start: int, end: int, bases: tuple[str, ...] = ()) -> None:
        result.symbols.append(
            ParsedSymbol(
                kind=kind,
                name=name,
                qualified_name=qualify(name),
                start_line=start,
                end_line=end,
                bases=bases,
            )
        )

    def handle_class(node: Node) -> str | None:
        name = _name_of(node)
        if name is None:
            return None
        bases: list[str] = []
        _base_types = {"identifier", "member_expression", "type_identifier", "generic_type"}
        for child in node.named_children:
            if child.type != "class_heritage":
                continue
            for h in child.named_children:
                if h.type == "extends_clause":
                    # TypeScript: extends_clause wraps the superclass expression.
                    for e in h.named_children:
                        if e.type in _base_types:
                            bases.append(_text(e))
                elif h.type in _base_types:
                    # JavaScript: the superclass sits directly under class_heritage.
                    bases.append(_text(h))
                # implements_clause (TS interfaces) is intentionally ignored.
        add("class", name, node.start_point[0] + 1, node.end_point[0] + 1, tuple(bases))

        body = node.child_by_field_name("body")
        if body is not None:
            qn = qualify(name)
            for member in body.named_children:
                if member.type == "method_definition":
                    mname = _name_of(member)
                    if mname:
                        result.symbols.append(
                            ParsedSymbol(
                                kind="method",
                                name=mname,
                                qualified_name=f"{qn}.{mname}",
                                start_line=member.start_point[0] + 1,
                                end_line=member.end_point[0] + 1,
                            )
                        )
        return name

    def handle_function(node: Node) -> str | None:
        name = _name_of(node)
        if name is None:
            return None
        add("function", name, node.start_point[0] + 1, node.end_point[0] + 1)
        return name

    def handle_var(node: Node) -> list[str]:
        names: list[str] = []
        for d in node.named_children:
            if d.type != "variable_declarator":
                continue
            name = _name_of(d)
            if not name:
                continue
            value = d.child_by_field_name("value")
            kind = "function" if value is not None and value.type in _FUNC_VALUE_TYPES else "variable"
            add(kind, name, d.start_point[0] + 1, d.end_point[0] + 1)
            names.append(name)
        return names

    def dispatch(node: Node) -> list[str]:
        if node.type in {"class_declaration", "abstract_class_declaration"}:
            name = handle_class(node)
            return [name] if name else []
        if node.type in {"function_declaration", "generator_function_declaration"}:
            name = handle_function(node)
            return [name] if name else []
        if node.type in {"lexical_declaration", "variable_declaration"}:
            return handle_var(node)
        return []

    def handle_import(node: Node) -> None:
        source_node = node.child_by_field_name("source")
        if source_node is None:
            return
        module_name = _strip_quotes(_text(source_node))
        names: list[str] = []
        for child in node.named_children:
            if child.type != "import_clause":
                continue
            for c in child.named_children:
                if c.type == "identifier":
                    names.append(_text(c))
                elif c.type == "namespace_import":
                    idn = _name_of(c)
                    if idn:
                        names.append(f"* as {idn}")
                elif c.type == "named_imports":
                    for spec in c.named_children:
                        if spec.type == "import_specifier":
                            nm = _name_of(spec)
                            if nm:
                                names.append(nm)
        result.imports.append(
            ParsedImport(
                module=module_name,
                names=tuple(names),
                is_relative=module_name.startswith("."),
                start_line=node.start_point[0] + 1,
                raw=_text(node),
            )
        )

    def handle_export(node: Node) -> None:
        line = node.start_point[0] + 1
        decl = next((c for c in node.named_children if c.type in _DECL_TYPES), None)
        if decl is not None:
            for name in dispatch(decl):
                add("export", name, line, line)
            return
        clause = next((c for c in node.named_children if c.type == "export_clause"), None)
        if clause is not None:
            for spec in clause.named_children:
                if spec.type == "export_specifier":
                    nm = _name_of(spec)
                    if nm:
                        add("export", nm, line, line)
        elif any(c.type == "default" or _text(c) == "default" for c in node.children):
            add("export", "default", line, line)

    def first_string_arg(args: Node) -> str | None:
        for c in args.named_children:
            if c.type == "string":
                return _strip_quotes(_text(c))
        return None

    def visit_routes(node: Node) -> None:
        # Express-style: app.get("/x", ...), router.post("/y", handler)
        if node.type == "call_expression":
            fn = node.child_by_field_name("function")
            if fn is not None and fn.type == "member_expression":
                prop = fn.child_by_field_name("property")
                if prop is not None and prop.type == "property_identifier":
                    verb = _text(prop).lower()
                    if verb in _EXPRESS_VERBS and _is_router_object(
                        fn.child_by_field_name("object")
                    ):
                        args = node.child_by_field_name("arguments")
                        path = first_string_arg(args) if args is not None else None
                        if path and path.startswith("/"):
                            result.routes.append(
                                ParsedRoute(
                                    method="*" if verb == "all" else verb.upper(),
                                    path=path,
                                    framework="express",
                                    line=node.start_point[0] + 1,
                                )
                            )
        for c in node.named_children:
            visit_routes(c)

    for child in root.named_children:
        if child.type == "import_statement":
            handle_import(child)
        elif child.type == "export_statement":
            handle_export(child)
        elif child.type in _DECL_TYPES:
            dispatch(child)

    visit_routes(root)
    return result
