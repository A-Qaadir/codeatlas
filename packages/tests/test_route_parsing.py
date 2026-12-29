"""Tests for route/API detection in the parsers."""

from __future__ import annotations

from parsers.javascript_parser import parse_js_ts
from parsers.python_parser import parse_python


def test_fastapi_and_flask_routes() -> None:
    src = (
        "@router.get('/users')\n"
        "async def list_users():\n"
        "    return []\n\n"
        "@app.route('/legacy', methods=['GET', 'POST'])\n"
        "def legacy():\n"
        "    return 1\n"
    )
    routes = parse_python(src, "api").routes
    got = {(r.method, r.path, r.framework) for r in routes}
    assert ("GET", "/users", "fastapi") in got
    assert ("GET", "/legacy", "flask") in got
    assert ("POST", "/legacy", "flask") in got
    assert next(r for r in routes if r.path == "/users").handler == "list_users"


def test_decorator_without_string_path_is_ignored() -> None:
    # @property / @staticmethod and bare decorators must not become routes.
    src = "class A:\n    @property\n    def x(self):\n        return 1\n"
    assert parse_python(src, "m").routes == []


def test_express_routes_and_false_positives() -> None:
    src = (
        "router.get('/items', (req, res) => res.json([]))\n"
        "app.post('/items', handler)\n"
        "userRouter.delete('/u/:id', h)\n"  # *Router suffix counts as a router
        "cache.get('key')\n"  # not a route: path has no leading slash
        "app.use(mw)\n"  # middleware, not a verb route
        "httpClient.get('/users')\n"  # HTTP client call, not a route
        "axios.post('/login', body)\n"  # HTTP client call, not a route
    )
    routes = parse_js_ts(src, "srv", "javascript").routes
    got = {(r.method, r.path) for r in routes}
    assert got == {("GET", "/items"), ("POST", "/items"), ("DELETE", "/u/:id")}
    assert all(r.framework == "express" for r in routes)


def test_express_router_from_call_expression() -> None:
    src = "const r = express.Router()\nexpress().get('/ping', h)\n"
    got = {(x.method, x.path) for x in parse_js_ts(src, "srv", "javascript").routes}
    assert got == {("GET", "/ping")}
