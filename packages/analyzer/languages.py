"""Language detection and binary heuristics by file name / extension."""

from __future__ import annotations

from pathlib import PurePosixPath

# Extension -> language label. Intentionally broad: discovery lists any text
# source file, while the parser (phase 3) only acts on supported languages.
EXTENSION_LANGUAGE: dict[str, str] = {
    ".py": "python",
    ".pyi": "python",
    ".js": "javascript",
    ".jsx": "javascript",
    ".mjs": "javascript",
    ".cjs": "javascript",
    ".ts": "typescript",
    ".tsx": "typescript",
    ".mts": "typescript",
    ".cts": "typescript",
    ".java": "java",
    ".go": "go",
    ".rb": "ruby",
    ".rs": "rust",
    ".php": "php",
    ".c": "c",
    ".h": "c",
    ".cpp": "cpp",
    ".cc": "cpp",
    ".cxx": "cpp",
    ".hpp": "cpp",
    ".cs": "csharp",
    ".kt": "kotlin",
    ".kts": "kotlin",
    ".swift": "swift",
    ".scala": "scala",
    ".m": "objective-c",
    ".sh": "shell",
    ".bash": "shell",
    ".sql": "sql",
    ".html": "html",
    ".htm": "html",
    ".css": "css",
    ".scss": "scss",
    ".sass": "sass",
    ".less": "less",
    ".vue": "vue",
    ".svelte": "svelte",
    ".json": "json",
    ".yaml": "yaml",
    ".yml": "yaml",
    ".toml": "toml",
    ".xml": "xml",
    ".md": "markdown",
    ".rst": "restructuredtext",
}

# Special filenames with no (or misleading) extension.
FILENAME_LANGUAGE: dict[str, str] = {
    "Dockerfile": "dockerfile",
    "Makefile": "makefile",
    "CMakeLists.txt": "cmake",
}

# Extensions that are binary / non-source and should never be indexed.
BINARY_EXTENSIONS: frozenset[str] = frozenset(
    {
        # images
        ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".ico", ".webp", ".tif", ".tiff",
        ".svgz",
        # fonts
        ".woff", ".woff2", ".ttf", ".otf", ".eot",
        # media
        ".mp3", ".mp4", ".wav", ".avi", ".mov", ".mkv", ".flac", ".ogg", ".webm",
        # archives
        ".zip", ".tar", ".gz", ".tgz", ".bz2", ".xz", ".7z", ".rar", ".jar", ".war",
        # compiled / binary
        ".exe", ".dll", ".so", ".dylib", ".class", ".o", ".a", ".lib", ".pyc",
        ".pyd", ".wasm", ".bin", ".dat",
        # documents / misc binary
        ".pdf", ".doc", ".docx", ".xls", ".xlsx", ".ppt", ".pptx",
        ".db", ".sqlite", ".sqlite3",
    }
)


def _ext(name: str) -> str:
    return PurePosixPath(name).suffix.lower()


def detect_language(name: str) -> str | None:
    """Best-effort language label for a file name, or None if unknown."""
    base = PurePosixPath(name).name
    if base in FILENAME_LANGUAGE:
        return FILENAME_LANGUAGE[base]
    return EXTENSION_LANGUAGE.get(_ext(base))


def has_binary_extension(name: str) -> bool:
    return _ext(name) in BINARY_EXTENSIONS
