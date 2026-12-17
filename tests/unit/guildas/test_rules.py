"""Apelido, nome, código e comandos de guilda."""

import pytest

from tehia.modulos.guildas.dominio.guild import (
    RankingEntry,
    clean_guild_name,
    generate_guild_code,
    generate_token,
    ranking_window,
)
from tehia.modulos.guildas.dominio.nickname import first_free, is_valid_nickname, variations
from tehia.shared.conversa.guilds import GuildCommand, parse_guild_command


@pytest.mark.parametrize("nickname", ["ana", "Bia_27", "a" * 20, "123a"])
def test_valid_nickname(nickname: str) -> None:
    assert is_valid_nickname(nickname)


@pytest.mark.parametrize(
    "nickname", ["ab", "a" * 21, "ana maria", "joão", "ana-1", "11988887777", "123"]
)
def test_invalid_nickname(nickname: str) -> None:
    assert not is_valid_nickname(nickname)


def test_variations_are_valid_and_skip_taken() -> None:
    candidates = variations("a" * 20, lambda _: 0)
    assert all(is_valid_nickname(item) for item in candidates)
    assert first_free(["Ana_1", "Ana_2"], {"ana_1"}) == "Ana_2"
    assert first_free(["Ana_1"], {"ana_1"}) is None


def test_guild_name() -> None:
    assert clean_guild_name("  Firmes   2027 ") == "Firmes 2027"
    for name in ("ab", "a" * 41, "<b>oi</b>", "liga 11 98888-7777"):
        assert clean_guild_name(name) is None


def test_code_and_token() -> None:
    chars = iter("ABCDEFGHABCDEFG2")
    assert generate_guild_code(lambda _: next(chars)) == "ABCDEFG2"
    assert len(generate_token()) >= 22


def test_window_has_seven_days() -> None:
    assert ranking_window("2027-01-02") == ("2026-12-27", "2027-01-02")


def test_percent_over_seven_days() -> None:
    assert RankingEntry("ana", 7, 7.0).percent == 100
    assert RankingEntry("ana", 1, 1.0).percent == 14


@pytest.mark.parametrize(
    ("text", "command"),
    [
        ("Criar guilda Firmes 2027", GuildCommand("create", "Firmes 2027")),
        ("criar guilda", GuildCommand("create", "")),
        ("entrar abcdefg2", GuildCommand("join", "ABCDEFG2")),
        ("SAIR", GuildCommand("leave", "")),
        ("sair da guilda ABCDEFG2", GuildCommand("leave", "ABCDEFG2")),
        ("Ranking!", GuildCommand("ranking", "")),
    ],
)
def test_commands(text: str, command: GuildCommand) -> None:
    assert parse_guild_command(text) == command


@pytest.mark.parametrize(
    "text",
    [
        "ENTRAR ABC234",  # convite do desafio
        "entrar academia",
        "sair do trabalho",
        "criar guildas de compras",
        "ver o ranking do campeonato",
    ],
)
def test_other_messages_are_not_commands(text: str) -> None:
    assert parse_guild_command(text) is None
