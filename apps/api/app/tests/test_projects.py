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
