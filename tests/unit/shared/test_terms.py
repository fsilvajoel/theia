from pathlib import Path

from tehia.shared.terms import TERMS_VERSION

TERMS = Path(__file__).parents[3] / "docs" / "legal" / "termo-de-uso.md"


def test_terms_version_matches_the_published_document() -> None:
    lines = TERMS.read_text(encoding="utf-8").strip().splitlines()
    assert lines[-1].startswith(f"Versão: {TERMS_VERSION}")
