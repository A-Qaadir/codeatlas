"""Safe repository intake: ZIP extraction and Git cloning.

Both treat the repository as untrusted. Nothing here executes repository code.

ZIP extraction defends against path traversal and decompression bombs.
Git cloning defends against SSRF (HTTPS only, private/loopback ranges rejected
after DNS resolution, unusual ports blocked), runs non-interactively with a
timeout, disables hooks and symlink checkout, and never persists credentials.
"""

from __future__ import annotations

import ipaddress
import os
import socket
import subprocess
import zipfile
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse


class IntakeError(Exception):
    """Raised when intake input is invalid or unsafe."""


# ---------------------------------------------------------------------------
# ZIP extraction
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class ZipLimits:
    max_entries: int = 50_000
    max_total_bytes: int = 500_000_000  # total uncompressed (zip-bomb guard)
    max_file_bytes: int = 50_000_000    # per-entry uncompressed cap


_EXTRACT_CHUNK = 65536


def safe_extract_zip(zip_path: str | os.PathLike[str], dest: str | os.PathLike[str],
                     limits: ZipLimits | None = None) -> None:
    """Extract ``zip_path`` into ``dest`` with traversal and bomb defenses."""
    limits = limits or ZipLimits()
    dest_root = Path(dest).resolve()
    dest_root.mkdir(parents=True, exist_ok=True)

    try:
        zf = zipfile.ZipFile(zip_path)
    except zipfile.BadZipFile as exc:
        raise IntakeError("uploaded file is not a valid ZIP archive") from exc

    with zf:
        infos = zf.infolist()
        if len(infos) > limits.max_entries:
            raise IntakeError(
                f"archive has too many entries (> {limits.max_entries})"
            )

        total = 0
        for info in infos:
            name = info.filename

            # Reject absolute paths and parent-directory traversal.
            if name.startswith(("/", "\\")) or ".." in Path(name.replace("\\", "/")).parts:
                raise IntakeError(f"unsafe path in archive: {name!r}")

            target = (dest_root / name).resolve()
            if target != dest_root and dest_root not in target.parents:
                raise IntakeError(f"archive entry escapes destination: {name!r}")

            if info.is_dir():
                target.mkdir(parents=True, exist_ok=True)
                continue

            # Skip symlink entries (mode bits in the high word of external_attr).
            mode = info.external_attr >> 16
            if mode and (mode & 0o170000) == 0o120000:
                continue

            if info.file_size > limits.max_file_bytes:
                raise IntakeError(f"archive entry too large: {name!r}")

            target.parent.mkdir(parents=True, exist_ok=True)

            written = 0
            with zf.open(info) as src, target.open("wb") as out:
                while chunk := src.read(_EXTRACT_CHUNK):
                    written += len(chunk)
                    total += len(chunk)
                    # Guard against entries that lie about their size.
                    if written > limits.max_file_bytes:
                        raise IntakeError(f"archive entry too large: {name!r}")
                    if total > limits.max_total_bytes:
                        raise IntakeError("archive uncompressed size exceeds limit")
                    out.write(chunk)


# ---------------------------------------------------------------------------
# Git cloning
# ---------------------------------------------------------------------------

def _is_blocked_ip(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    )


def validate_git_url(url: str) -> str:
    """Validate a Git URL for safe cloning; return it normalised, or raise.

    Enforces HTTPS, a resolvable public host, and standard ports only.
    """
    parsed = urlparse(url.strip())

    if parsed.scheme != "https":
        raise IntakeError("only https:// Git URLs are allowed")

    host = parsed.hostname
    if not host:
        raise IntakeError("Git URL has no host")

    if parsed.port is not None and parsed.port != 443:
        raise IntakeError("only the standard HTTPS port (443) is allowed")

    try:
        addrinfos = socket.getaddrinfo(host, parsed.port or 443, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise IntakeError(f"could not resolve host: {host}") from exc

    for family, _type, _proto, _canon, sockaddr in addrinfos:
        ip = ipaddress.ip_address(sockaddr[0])
        if _is_blocked_ip(ip):
            raise IntakeError("Git URL resolves to a private or reserved address")

    return url.strip()


def clone_repository(url: str, dest: str | os.PathLike[str], timeout: int = 300) -> None:
    """Clone a validated public HTTPS repository without executing its code.

    Call :func:`validate_git_url` first (this function re-validates defensively).
    """
    safe_url = validate_git_url(url)
    dest_path = Path(dest)
    dest_path.mkdir(parents=True, exist_ok=True)

    env = {
        **os.environ,
        "GIT_TERMINAL_PROMPT": "0",   # never prompt for credentials
        "GIT_ASKPASS": "echo",
        "GCM_INTERACTIVE": "never",
        "GIT_CONFIG_NOSYSTEM": "1",
    }

    cmd = [
        "git",
        "-c", "core.hooksPath=/dev/null",   # do not run any hooks
        "-c", "core.symlinks=false",        # do not materialise symlinks
        "-c", "http.followRedirects=false",  # avoid redirect-based SSRF
        "clone",
        "--depth", "1",
        "--single-branch",
        "--no-tags",
        safe_url,
        str(dest_path),
    ]

    try:
        proc = subprocess.run(
            cmd,
            env=env,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
    except FileNotFoundError as exc:
        raise IntakeError("git is not installed on the server") from exc
    except subprocess.TimeoutExpired as exc:
        raise IntakeError("git clone timed out") from exc

    if proc.returncode != 0:
        detail = (proc.stderr or proc.stdout or "").strip().splitlines()
        msg = detail[-1] if detail else f"exit code {proc.returncode}"
        raise IntakeError(f"git clone failed: {msg}")
