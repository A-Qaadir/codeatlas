"""Tests for safe ZIP extraction and Git URL validation (SSRF guard)."""

from __future__ import annotations

import socket
import zipfile
from pathlib import Path

import pytest

from analyzer.intake import (
    IntakeError,
    ZipLimits,
    safe_extract_zip,
    validate_git_url,
)


# --- ZIP extraction --------------------------------------------------------

def _make_zip(path: Path, entries: dict[str, str]) -> None:
    with zipfile.ZipFile(path, "w") as zf:
        for name, content in entries.items():
            zf.writestr(name, content)


def test_safe_extract_normal_archive(tmp_path: Path) -> None:
    zip_path = tmp_path / "repo.zip"
    _make_zip(zip_path, {"src/a.py": "print(1)\n", "README.md": "# hi\n"})
    dest = tmp_path / "out"

    safe_extract_zip(zip_path, dest)

    assert (dest / "src" / "a.py").read_text(encoding="utf-8") == "print(1)\n"
    assert (dest / "README.md").exists()


def test_safe_extract_rejects_path_traversal(tmp_path: Path) -> None:
    zip_path = tmp_path / "evil.zip"
    _make_zip(zip_path, {"../escape.py": "pwn\n"})

    with pytest.raises(IntakeError):
        safe_extract_zip(zip_path, tmp_path / "out")


def test_safe_extract_rejects_too_many_entries(tmp_path: Path) -> None:
    zip_path = tmp_path / "many.zip"
    _make_zip(zip_path, {f"f{i}.txt": "x" for i in range(10)})

    with pytest.raises(IntakeError):
        safe_extract_zip(zip_path, tmp_path / "out", ZipLimits(max_entries=5))


def test_safe_extract_rejects_decompression_bomb(tmp_path: Path) -> None:
    zip_path = tmp_path / "bomb.zip"
    _make_zip(zip_path, {"big.txt": "A" * 10_000})

    with pytest.raises(IntakeError):
        safe_extract_zip(zip_path, tmp_path / "out", ZipLimits(max_total_bytes=1000))


def test_safe_extract_skips_symlink_entries(tmp_path: Path) -> None:
    zip_path = tmp_path / "link.zip"
    with zipfile.ZipFile(zip_path, "w") as zf:
        info = zipfile.ZipInfo("link.txt")
        info.external_attr = (0o120000 | 0o777) << 16  # symlink mode bits
        zf.writestr(info, "/etc/passwd")  # link target as content
        zf.writestr("real.txt", "ok\n")
    dest = tmp_path / "out"

    safe_extract_zip(zip_path, dest)

    assert (dest / "real.txt").exists()
    assert not (dest / "link.txt").exists()  # symlink entry skipped


def test_safe_extract_rejects_non_zip(tmp_path: Path) -> None:
    bad = tmp_path / "not.zip"
    bad.write_text("i am not a zip", encoding="utf-8")

    with pytest.raises(IntakeError):
        safe_extract_zip(bad, tmp_path / "out")


# --- Git URL validation (SSRF) --------------------------------------------

def _patch_resolve(monkeypatch: pytest.MonkeyPatch, ip: str) -> None:
    def fake_getaddrinfo(host, port, *args, **kwargs):
        return [(socket.AF_INET, socket.SOCK_STREAM, socket.IPPROTO_TCP, "", (ip, port or 443))]

    monkeypatch.setattr(socket, "getaddrinfo", fake_getaddrinfo)


def test_validate_rejects_non_https() -> None:
    with pytest.raises(IntakeError):
        validate_git_url("http://github.com/foo/bar.git")
    with pytest.raises(IntakeError):
        validate_git_url("git@github.com:foo/bar.git")


def test_validate_rejects_unusual_port(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_resolve(monkeypatch, "140.82.112.3")
    with pytest.raises(IntakeError):
        validate_git_url("https://github.com:8080/foo/bar.git")


def test_validate_rejects_private_address(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_resolve(monkeypatch, "127.0.0.1")
    with pytest.raises(IntakeError):
        validate_git_url("https://evil.internal/foo/bar.git")

    _patch_resolve(monkeypatch, "192.168.1.10")
    with pytest.raises(IntakeError):
        validate_git_url("https://evil.internal/foo/bar.git")


def test_validate_accepts_public_https(monkeypatch: pytest.MonkeyPatch) -> None:
    _patch_resolve(monkeypatch, "140.82.112.3")
    assert validate_git_url("https://github.com/foo/bar.git") == "https://github.com/foo/bar.git"
