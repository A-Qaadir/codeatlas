"""Placeholder so the analysis-core test path collects cleanly until phase 3."""


def test_packages_importable() -> None:
    import analyzer, graph, parsers, schemas  # noqa: F401
