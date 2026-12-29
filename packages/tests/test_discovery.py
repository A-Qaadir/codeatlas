"""Tests for the repository discovery walker."""

from __future__ import annotations

from pathlib import Path

from analyzer.discovery import DiscoveryLimits, discover


def _write(root: Path, rel: str, content: bytes | str = "x") -> None:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(content, str):
        p.write_text(content, encoding="utf-8")
    else:
        p.write_bytes(content)


def test_discovery_includes_source_and_applies_exclusions(tmp_path: Path) -> None:
    _write(tmp_path, "app/main.py", "print('hi')\n")
    _write(tmp_path, "web/index.ts", "export const a = 1;\n")
    _write(tmp_path, "README.md", "# docs\n")
    # Excluded directory and lockfile:
    _write(tmp_path, "node_modules/left-pad/index.js", "module.exports = 1;\n")
    _write(tmp_path, "package-lock.json", "{}\n")
    # Minified asset:
    _write(tmp_path, "web/vendor.min.js", "a=1\n")
    # Binary file (null byte):
    _write(tmp_path, "assets/logo.bin", b"\x00\x01\x02")

    result = discover(tmp_path)
    paths = {f.path for f in result.files}

    assert "app/main.py" in paths
    assert "web/index.ts" in paths
    assert "README.md" in paths
    assert not any("node_modules" in p for p in paths)
    assert "package-lock.json" not in paths
    assert "web/vendor.min.js" not in paths
    assert "assets/logo.bin" not in paths

    langs = {f.path: f.language for f in result.files}
    assert langs["app/main.py"] == "python"
    assert langs["web/index.ts"] == "typescript"

    for f in result.files:
        assert len(f.sha256) == 64  # sha-256 hex


def test_discovery_skips_secrets_without_reading(tmp_path: Path) -> None:
    _write(tmp_path, "app/main.py", "print(1)\n")
    _write(tmp_path, ".env", "SECRET=supersecret\n")
    _write(tmp_path, ".env.example", "SECRET=\n")  # template is safe

    result = discover(tmp_path)
    paths = {f.path for f in result.files}

    assert ".env" not in paths
    assert ".env" in result.skipped_secrets
    assert ".env.example" in paths  # not treated as a secret


def test_discovery_respects_file_count_limit(tmp_path: Path) -> None:
    for i in range(5):
        _write(tmp_path, f"f{i}.py", "x = 1\n")

    result = discover(tmp_path, DiscoveryLimits(max_file_count=3))

    assert result.truncated is True
    assert len(result.files) == 3
