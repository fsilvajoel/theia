import pytest

from tehia.modulos.muse.dominio.credentials import (
    CONSENT_VERSION,
    CONSENT_VERSION_CHALLENGES,
    LINK_CODE_ALPHABET,
    covers_challenges,
    covers_task_changes,
    covers_task_creation,
    digest,
    generate_link_code,
    normalize_link_code,
)


def test_link_code_has_no_ambiguous_characters() -> None:
    assert not set("01OIL") & set(LINK_CODE_ALPHABET)
    code = generate_link_code()
    assert normalize_link_code(code) == code


def test_typed_code_is_normalized_or_refused() -> None:
    assert normalize_link_code(" abcd-2345 ") == "ABCD2345"
    for bad in ("", "ABCD234", "ABCD23456", "ABCD2340", "ÁBCD2345"):
        assert normalize_link_code(bad) is None


def test_digest_depends_on_secret_and_hides_value() -> None:
    assert digest("a", "token") == digest("a", "token")
    assert digest("a", "token") != digest("b", "token")
    assert "token" not in digest("a", "token")


@pytest.mark.parametrize(
    ("version", "challenges", "creation", "changes"),
    [
        ("2026-12-27", False, False, False),
        ("2026-12-28", True, False, False),
        ("2026-12-29", False, True, False),
        ("2026-12-29-desafios", True, True, False),
        (CONSENT_VERSION, False, True, True),
        (CONSENT_VERSION_CHALLENGES, True, True, True),
        # Versão desconhecida não libera nada.
        ("2027-01-01", False, False, False),
    ],
)
def test_each_consent_version_covers_only_what_its_text_said(
    version: str, challenges: bool, creation: bool, changes: bool
) -> None:
    assert covers_challenges(version) is challenges
    assert covers_task_creation(version) is creation
    assert covers_task_changes(version) is changes
