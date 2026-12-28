from tehia.modulos.muse.dominio.credentials import (
    LINK_CODE_ALPHABET,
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
