"""End-to-end tests for project CRUD and repository intake (ZIP path)."""

from __future__ import annotations

import io
import zipfile

from fastapi.testclient import TestClient

from app.main import app


def _zip_bytes(entries: dict[str, str]) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        for name, content in entries.items():
            zf.writestr(name, content)
    return buf.getvalue()


def test_zip_import_runs_discovery_end_to_end() -> None:
    archive = _zip_bytes(
        {
            "src/main.py": (
                "import os\n\n"
                "class App:\n"
                "    def run(self):\n"
                "        return 1\n\n"
                "def main():\n"
                "    return App()\n"
            ),
            "web/app.ts": "export class Widget {}\nexport const x = 1;\n",
            "README.md": "# demo\n",
            "node_modules/left-pad/index.js": "module.exports = 1;\n",
            "package-lock.json": "{}\n",
            ".env": "SECRET=supersecret\n",
        }
    )

    with TestClient(app) as client:
        resp = client.post(
            "/api/projects/zip",
            files={"file": ("demo.zip", archive, "application/zip")},
            data={"name": "demo"},
        )
        assert resp.status_code == 201, resp.text
        project_id = resp.json()["id"]

        # TestClient waits for background tasks, so analysis is done here.
        status = client.get(f"/api/projects/{project_id}/status").json()
        assert status["status"] == "completed", status
        assert status["finding_count"] >= 1  # the skipped .env secret
        # Phase 3: symbols and relationships were extracted.
        assert status["symbol_count"] >= 3  # class App, method run, function main, ...
        assert status["edge_count"] >= 1  # IMPORTS os (+ INHERITS where present)

        files = client.get(f"/api/projects/{project_id}/files").json()
        paths = {f["path"] for f in files}

        assert {"src/main.py", "web/app.ts", "README.md"} <= paths
        assert not any("node_modules" in p for p in paths)
        assert "package-lock.json" not in paths
        assert ".env" not in paths


def test_circular_dependency_and_graph_queries() -> None:
    archive = _zip_bytes({"a.py": "import b\n", "b.py": "import a\n"})

    with TestClient(app) as client:
        pid = client.post(
            "/api/projects/zip",
            files={"file": ("cyc.zip", archive, "application/zip")},
        ).json()["id"]

        findings = client.get(f"/api/projects/{pid}/findings").json()
        assert "circular_dependency" in {f["category"] for f in findings}

        graph = client.get(f"/api/projects/{pid}/graph").json()
        assert len(graph["nodes"]) == 2
        assert len(graph["edges"]) == 2  # a -> b and b -> a (both resolved)

        a_id = next(n["id"] for n in graph["nodes"] if n["path"] == "a.py")
        deps = client.get(
            f"/api/projects/{pid}/files/{a_id}/dependencies"
        ).json()
        assert any(d["path"] == "b.py" for d in deps["dependencies"])
        assert any(d["path"] == "b.py" for d in deps["dependents"])


def test_dependencies_are_deduped() -> None:
    # __init__ imports the same submodule two different ways -> two resolved edges
    # to pkg/utils.py; the dependencies list must collapse them to one entry.
    archive = _zip_bytes(
        {
            "pkg/__init__.py": "import pkg.utils\nfrom . import utils\n",
            "pkg/utils.py": "x = 1\n",
        }
    )

    with TestClient(app) as client:
        pid = client.post(
            "/api/projects/zip",
            files={"file": ("dup.zip", archive, "application/zip")},
        ).json()["id"]

        graph = client.get(f"/api/projects/{pid}/graph").json()
        init_id = next(
            n["id"] for n in graph["nodes"] if n["path"] == "pkg/__init__.py"
        )
        util_id = next(n["id"] for n in graph["nodes"] if n["path"] == "pkg/utils.py")
        # Two distinct resolved edges exist at the graph level (not deduped there).
        raw = [
            e for e in graph["edges"]
            if e["source"] == init_id and e["target"] == util_id
        ]
        assert len(raw) == 2

        deps = client.get(
            f"/api/projects/{pid}/files/{init_id}/dependencies"
        ).json()
        util_deps = [d for d in deps["dependencies"] if d["path"] == "pkg/utils.py"]
        assert len(util_deps) == 1


def test_content_symbols_and_search() -> None:
    src = (
        "class Widget:\n"
        "    def render(self):\n"
        "        return 1\n"
        "\n"
        "def helper():\n"
        "    return Widget()\n"
    )
    archive = _zip_bytes({"app/widget.py": src})

    with TestClient(app) as client:
        pid = client.post(
            "/api/projects/zip",
            files={"file": ("w.zip", archive, "application/zip")},
        ).json()["id"]
        files = client.get(f"/api/projects/{pid}/files").json()
        fid = next(f["id"] for f in files if f["path"] == "app/widget.py")

        content = client.get(f"/api/projects/{pid}/files/{fid}/content").json()
        assert content["content"] == src
        assert content["language"] == "python"
        assert content["truncated"] is False

        syms = client.get(f"/api/projects/{pid}/symbols", params={"file_id": fid}).json()
        assert {"Widget", "render", "helper"} <= {s["name"] for s in syms}
        assert all(s["path"] == "app/widget.py" for s in syms)

        res = client.get(f"/api/projects/{pid}/search", params={"q": "widget"}).json()
        assert any(f["path"] == "app/widget.py" for f in res["files"])
        assert any(s["name"] == "Widget" for s in res["symbols"])

        missing = client.get(f"/api/projects/{pid}/files/999999/content")
        assert missing.status_code == 404


def test_routes_metrics_and_report() -> None:
    archive = _zip_bytes(
        {
            "api/main.py": (
                "from fastapi import APIRouter\n"
                "router = APIRouter()\n\n"
                '@router.get("/health")\n'
                "def health():\n"
                "    return {}\n\n"
                '@router.post("/items")\n'
                "def create():\n"
                "    return {}\n"
            ),
            "server/routes.js": (
                "const router = express.Router()\n"
                "router.get('/ping', (req, res) => res.send('ok'))\n"
            ),
        }
    )

    with TestClient(app) as client:
        pid = client.post(
            "/api/projects/zip",
            files={"file": ("r.zip", archive, "application/zip")},
        ).json()["id"]

        routes = client.get(f"/api/projects/{pid}/routes").json()
        pairs = {(r["method"], r["path"]) for r in routes}
        assert {("GET", "/health"), ("POST", "/items"), ("GET", "/ping")} <= pairs

        health = next(r for r in routes if r["path"] == "/health")
        assert health["handler"] == "health"
        assert health["framework"] == "fastapi"
        assert next(r for r in routes if r["path"] == "/ping")["framework"] == "express"

        metrics = client.get(f"/api/projects/{pid}/metrics").json()
        assert metrics["routes"]["total"] >= 3
        assert metrics["files"]["total"] >= 2
        assert "function" in metrics["symbols"]["by_kind"]

        assert client.get(f"/api/projects/{pid}/status").json()["route_count"] >= 3

        report = client.get(f"/api/projects/{pid}/report").json()
        assert report["project"]["name"]
        assert len(report["routes"]) >= 3

        md = client.get(f"/api/projects/{pid}/report", params={"format": "md"})
        assert md.headers["content-type"].startswith("text/markdown")
        assert "# CodeAtlas report" in md.text
        assert "/health" in md.text


def test_git_import_rejects_non_https() -> None:
    with TestClient(app) as client:
        resp = client.post(
            "/api/projects/git", json={"url": "http://github.com/foo/bar.git"}
        )
        assert resp.status_code == 400


def test_zip_import_rejects_non_zip() -> None:
    with TestClient(app) as client:
        resp = client.post(
            "/api/projects/zip",
            files={"file": ("notes.txt", b"hello", "text/plain")},
        )
        assert resp.status_code == 400


def test_list_and_delete_project() -> None:
    archive = _zip_bytes({"a.py": "x = 1\n"})
    with TestClient(app) as client:
        created = client.post(
            "/api/projects/zip",
            files={"file": ("x.zip", archive, "application/zip")},
        ).json()
        pid = created["id"]

        listing = client.get("/api/projects").json()
        assert any(p["id"] == pid for p in listing)

        assert client.delete(f"/api/projects/{pid}").status_code == 204
        assert client.get(f"/api/projects/{pid}").status_code == 404
