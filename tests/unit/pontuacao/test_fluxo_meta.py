"""Testes do fluxo META (pontuação)."""

from datetime import UTC, date, datetime
from uuid import uuid4

from tests.fakes.fechamento import FakeDias

from tehia.modulos.pontuacao.casos_de_uso.meta import DefinirMetaCasoDeUso, SugerirMetaCasoDeUso
from tehia.modulos.pontuacao.dominio.dia import Dia
from tehia.modulos.pontuacao.fluxos.meta import FluxoMeta
from tehia.shared.conversa.acoes import Acao, EnviarTexto, LimparEstado, SalvarEstado
from tehia.shared.conversa.contexto import Contexto, UsuarioContexto
from tehia.shared.conversa.estado import ESPERA_NUMERO
from tehia.shared.ids import UsuarioId
from tehia.shared.portas.canal import MensagemRecebida, RespostaOpcao
from tehia.shared.resultado import Ok

AGORA = datetime(2026, 12, 17, 12, 0, tzinfo=UTC)
HOJE = date(2026, 12, 17)
USUARIO = UsuarioId(uuid4())


def _cenario() -> tuple[FakeDias, FluxoMeta]:
    repositorio = FakeDias()
    sugerir = SugerirMetaCasoDeUso(repositorio)
    definir = DefinirMetaCasoDeUso(repositorio)
    return repositorio, FluxoMeta(sugerir, definir, repositorio)


def _contexto() -> Contexto:
    usuario = UsuarioContexto(USUARIO, "ativo", "America/Sao_Paulo", "x")
    return Contexto(usuario=usuario, agora=AGORA, id_entrada="m1", flags={})


def _msg(texto: str) -> MensagemRecebida:
    return MensagemRecebida(
        canal="evolution",
        id_externo="m1",
        remetente="5511988887777@s.whatsapp.net",
        tipo="texto",
        texto=texto,
        encaminhada=False,
        recebida_em=AGORA.isoformat(),
    )


def _voto(opcao_id: str) -> RespostaOpcao:
    return RespostaOpcao(opcao_id=opcao_id, texto=opcao_id)


def _chaves_enviar(acoes: list[Acao]) -> list[str]:
    return [a.chave for a in acoes if isinstance(a, EnviarTexto)]


def _tem_limpar(acoes: list[Acao]) -> bool:
    return any(isinstance(a, LimparEstado) for a in acoes)


async def test_sem_historico_pergunta_direto() -> None:
    """Sem histórico de pontos fechados, o fluxo envia a pergunta direta."""
    _, fluxo = _cenario()
    resultado = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.pergunta"]
    assert _tem_limpar(resultado.valor) is False
    # Estado salvo no passo "pergunta"
    [salvar] = [a for a in resultado.valor if isinstance(a, SalvarEstado)]
    assert salvar.passo == "pergunta"
    assert salvar.dados.get(ESPERA_NUMERO) is True


async def test_com_historico_oferece_sugestao() -> None:
    """Com histórico, o fluxo oferece a sugestao_historico e espera sim/não."""
    repositorio, fluxo = _cenario()
    # Cria histórico: 3 dias fechados com 8 pontos cada (média 8, diferente do padrão 10)
    repositorio.dias[(USUARIO, date(2026, 12, 14))] = Dia(
        USUARIO, date(2026, 12, 14), 8, pontos=8, fechado_em=AGORA
    )
    repositorio.dias[(USUARIO, date(2026, 12, 15))] = Dia(
        USUARIO, date(2026, 12, 15), 8, pontos=8, fechado_em=AGORA
    )
    repositorio.dias[(USUARIO, date(2026, 12, 16))] = Dia(
        USUARIO, date(2026, 12, 16), 8, pontos=8, fechado_em=AGORA
    )

    resultado = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.sugestao_historico"]
    [salvar] = [a for a in resultado.valor if isinstance(a, SalvarEstado)]
    assert salvar.passo == "minimo"
    assert "sugestao" in salvar.dados


async def test_com_historico_media_10_oferece_sugestao() -> None:
    """Com histórico cuja média arredonda 10 (padrão), ainda oferece sugestao_historico."""
    repositorio, fluxo = _cenario()
    # 3 dias fechados com 10 pontos cada -> media 10 == META_PADRAO, mas existe historico
    for d in (date(2026, 12, 14), date(2026, 12, 15), date(2026, 12, 16)):
        repositorio.dias[(USUARIO, d)] = Dia(USUARIO, d, 10, pontos=10, fechado_em=AGORA)

    resultado = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.sugestao_historico"]
    [salvar] = [a for a in resultado.valor if isinstance(a, SalvarEstado)]
    assert salvar.passo == "minimo"
    assert "sugestao" in salvar.dados


async def test_numero_5_grava_meta_5_e_confirma() -> None:
    """Número >= 3 grava a meta e responde confirmacao."""
    repositorio, fluxo = _cenario()
    # Inicia sem histórico -> pergunta
    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]

    # Responde com 5
    estado_salvo = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()
    # O fluxo usa tratar, então vamos simular
    resultado = await fluxo.tratar(_msg("5"), estado_salvo, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.confirmacao"]
    assert _tem_limpar(resultado.valor)
    # Verifica que a meta foi gravada
    assert len(repositorio.dias) == 1
    dia = list(repositorio.dias.values())[0]
    assert dia.meta == 5
    assert dia.fechado_em is None


async def test_numero_2_responde_minimo_e_sim_grava_3() -> None:
    """Número < 3 responde minimo; sim grava 3."""
    repositorio, fluxo = _cenario()
    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]
    estado = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()

    # Responde 2 -> minimo
    resultado = await fluxo.tratar(_msg("2"), estado, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.minimo"]
    [salvar2] = [a for a in resultado.valor if isinstance(a, SalvarEstado)]
    estado2 = type(
        "Estado",
        (),
        {"passo": salvar2.passo, "dados": salvar2.dados, "expirado": lambda self, agora: False},
    )()

    # Responde sim -> grava 3
    resultado2 = await fluxo.tratar(_msg("sim"), estado2, _contexto())
    assert isinstance(resultado2, Ok)
    assert _chaves_enviar(resultado2.valor) == ["checkin.meta.confirmacao"]
    assert _tem_limpar(resultado2.valor)
    dia = list(repositorio.dias.values())[0]
    assert dia.meta == 3


async def test_numero_2_responde_minimo_e_nao_pula() -> None:
    """Número < 3 responde minimo; não responde pulou sem gravar."""
    repositorio, fluxo = _cenario()
    # Simula estado no passo "minimo" com tentativa 2
    estado_minimo = type(
        "Estado",
        (),
        {
            "passo": "minimo",
            "dados": {"expira_em": (AGORA).isoformat(), "tentativa": 2, ESPERA_NUMERO: False},
            "expirado": lambda self, agora: False,
        },
    )()
    resultado = await fluxo.tratar(_msg("não"), estado_minimo, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.pulou"]
    assert _tem_limpar(resultado.valor)
    assert len(repositorio.dias) == 0


async def test_texto_nao_numero_responde_invalida_mantem_estado() -> None:
    """Texto livre responde invalida e mantém o estado esperando número."""
    _, fluxo = _cenario()
    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]
    estado = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()

    resultado = await fluxo.tratar(_msg("abc"), estado, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.invalida"]
    # Não tem LimparEstado, nem SalvarEstado novo (o estado se mantém)
    assert not _tem_limpar(resultado.valor)
    assert not any(isinstance(a, SalvarEstado) for a in resultado.valor)


async def test_palavra_pular_encerra_sem_gravar() -> None:
    """A palavra 'pular' responde pulou sem gravar."""
    repositorio, fluxo = _cenario()
    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]
    estado = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()

    resultado = await fluxo.tratar(_msg("pular"), estado, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.pulou"]
    assert _tem_limpar(resultado.valor)
    assert len(repositorio.dias) == 0


async def test_sugestao_historico_sim_grava_sugestao() -> None:
    """Com histórico, resposta 'sim' à sugestão grava a sugestão."""
    repositorio, fluxo = _cenario()
    repositorio.dias[(USUARIO, date(2026, 12, 14))] = Dia(
        USUARIO, date(2026, 12, 14), 8, pontos=8, fechado_em=AGORA
    )
    repositorio.dias[(USUARIO, date(2026, 12, 15))] = Dia(
        USUARIO, date(2026, 12, 15), 8, pontos=8, fechado_em=AGORA
    )
    repositorio.dias[(USUARIO, date(2026, 12, 16))] = Dia(
        USUARIO, date(2026, 12, 16), 8, pontos=8, fechado_em=AGORA
    )

    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]
    estado = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()

    # Responde sim
    resultado = await fluxo.tratar(_msg("sim"), estado, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.confirmacao"]
    assert _tem_limpar(resultado.valor)
    dia = list(repositorio.dias.values())[0]
    assert dia.meta == 8  # média 8


async def test_sugestao_historico_nao_cai_na_pergunta() -> None:
    """Com histórico, resposta 'não' à sugestão cai na pergunta normal."""
    repositorio, fluxo = _cenario()
    repositorio.dias[(USUARIO, date(2026, 12, 14))] = Dia(
        USUARIO, date(2026, 12, 14), 8, pontos=8, fechado_em=AGORA
    )
    repositorio.dias[(USUARIO, date(2026, 12, 15))] = Dia(
        USUARIO, date(2026, 12, 15), 8, pontos=8, fechado_em=AGORA
    )
    repositorio.dias[(USUARIO, date(2026, 12, 16))] = Dia(
        USUARIO, date(2026, 12, 16), 8, pontos=8, fechado_em=AGORA
    )

    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]
    estado = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()

    resultado = await fluxo.tratar(_msg("não"), estado, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.pergunta"]
    [salvar2] = [a for a in resultado.valor if isinstance(a, SalvarEstado)]
    assert salvar2.passo == "pergunta"
    assert salvar2.dados.get(ESPERA_NUMERO) is True


async def test_dia_ja_fechado_responde_pulou() -> None:
    """Se o dia já fechou (caso de uso devolve None), responde pulou."""
    repositorio, fluxo = _cenario()
    # Dia já fechado
    repositorio.dias[(USUARIO, HOJE)] = Dia(USUARIO, HOJE, 10, pontos=10, fechado_em=AGORA)

    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]
    estado = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()

    resultado = await fluxo.tratar(_msg("5"), estado, _contexto())
    assert isinstance(resultado, Ok)
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.pulou"]
    assert _tem_limpar(resultado.valor)


async def test_voto_em_enquete_nao_e_tratado_como_texto() -> None:
    """RespostaOpcao (voto de enquete) é ignorada no fluxo (entrada não é MensagemRecebida)."""
    repositorio, fluxo = _cenario()
    inicio = await fluxo.iniciar(_msg("meta"), _contexto())
    assert isinstance(inicio, Ok)
    [salvar] = [a for a in inicio.valor if isinstance(a, SalvarEstado)]
    estado = type(
        "Estado",
        (),
        {"passo": salvar.passo, "dados": salvar.dados, "expirado": lambda self, agora: False},
    )()

    # RespostaOpcao não é processada como número (o _texto retorna "")
    resultado = await fluxo.tratar(_voto("1"), estado, _contexto())
    assert isinstance(resultado, Ok)
    # Texto vazio -> invalida
    assert _chaves_enviar(resultado.valor) == ["checkin.meta.invalida"]
