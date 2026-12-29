"""Directory and file exclusion rules for repository discovery."""

from __future__ import annotations

from pathlib import PurePosixPath

# Directories never walked (dependencies, build output, caches, VCS, tooling).
EXCLUDED_DIRS: frozenset[str] = frozenset(
    {
        ".git", ".hg", ".svn",
        "node_modules", "bower_components", "vendor",
        "dist", "build", "out", ".next", ".nuxt", ".svelte-kit",
        ".venv", "venv", "env", "__pycache__",
        ".mypy_cache", ".pytest_cache", ".ruff_cache", ".tox",
        ".cache", ".parcel-cache", ".turbo",
        "coverage", "htmlcov",
        "target", "bin", "obj",
        ".gradle", ".idea", ".vscode",
        "elm-stuff", ".terraform",
    }
)

# Exact file names to skip (lockfiles are not useful for architecture analysis).
EXCLUDED_FILE_NAMES: frozenset[str] = frozenset(
    {
        "package-lock.json",
        "yarn.lock",
        "pnpm-lock.yaml",
        "npm-shrinkwrap.json",
        "poetry.lock",
        "Pipfile.lock",
        "composer.lock",
        "Gemfile.lock",
        "Cargo.lock",
        "go.sum",
    }
)


def is_excluded_dir(name: str) -> bool:
    return name in EXCLUDED_DIRS


def is_excluded_file(name: str) -> bool:
    base = PurePosixPath(name).name
    if base in EXCLUDED_FILE_NAMES:
        return True
    # Minified assets carry no readable structure.
    low = base.lower()
    if low.endswith((".min.js", ".min.css", ".bundle.js", ".map")):
        return True
    return False
