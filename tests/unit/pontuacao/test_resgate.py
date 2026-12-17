"""Testes do resgate de sequência via LivroPontosComResgate com fakes."""

from datetime import date, timedelta
from uuid import UUID, uuid4

from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import RegistrarPontosCasoDeUso
from tehia.modulos.pontuacao.casos_de_uso.resgate import LivroPontosComResgate
from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.dominio.sequencia import PESO_MINIMO_RESGATE, EstadoSequencia
from tehia.modulos.pontuacao.providers.fechamento import RepositorioSequencias
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio
from tehia.shared.ids import UsuarioId
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.pontos import LancamentoPontos


class FakeSequencias(RepositorioSequencias):
    """Fake para RepositorioSequencias: guarda estado em memória."""

    def __init__(self) -> None:
        self.estados: dict[UUID, EstadoSequencia] = {}

    async def travar(self, usuario_id: UUID) -> EstadoSequencia:
        if usuario_id not in self.estados:
            self.estados[usuario_id] = EstadoSequencia()
        return self.estados[usuario_id]

    async def salvar(self, usuario_id: UUID, estado: EstadoSequencia) -> None:
        self.estados[usuario_id] = estado


class FakePontuacao(PontuacaoRepositorio):
    """Fake mínimo para PontuacaoRepositorio."""

    def __init__(self) -> None:
        self.eventos: dict[UUID, tuple[UUID, date, int]] = {}

    async def registrar(self, evento: PontoEvento) -> bool:
        if evento.tarefa_id in self.eventos:
            return False
        dia = date.fromisoformat(evento.dia_local)
        self.eventos[evento.tarefa_id] = (evento.usuario_id, dia, int(evento.pontos))
        return True

    async def pontos_do_dia(self, usuario_id: UUID, dia_local: str) -> int:
        dia = date.fromisoformat(dia_local)
        return sum(p for u, d, p in self.eventos.values() if u == usuario_id and d == dia)


def _pontos_com_resgate(sequencias: FakeSequencias) -> LivroPontosComResgate:
    return LivroPontosComResgate(RegistrarPontosCasoDeUso(FakePontuacao()), sequencias)


USUARIO_UUID = uuid4()
USUARIO = UsuarioId(USUARIO_UUID)
HOJE = date(2027, 1, 5)
ONTEM = HOJE - timedelta(days=1)
TAREFA_ID = uuid4()
MENSAGEM_ID = "msg-1"


def _lancamento(peso: int, dia: date = HOJE, tarefa_id: UUID = TAREFA_ID) -> LancamentoPontos:
    return LancamentoPontos(
        usuario_id=USUARIO,
        tarefa_id=tarefa_id,
        pontos=PesoTarefa(peso),
        dia_local=dia.isoformat(),
        mensagem_id=MENSAGEM_ID,
    )


async def test_sequencia_quebrada_ontem_mais_tarefa_peso_3_restaura() -> None:
    """Sequência quebrada ontem + tarefa de peso 3 hoje → sequencia_restaurada=True."""
    sequencias = FakeSequencias()
    # Estado: sequência quebrada ontem, antes_da_quebra=4
    await sequencias.salvar(
        USUARIO_UUID,
        EstadoSequencia(
            atual=0,
            maior=4,
            quebrada_em=ONTEM,
            antes_da_quebra=4,
            ultimo_dia=ONTEM,
        ),
    )
    livro = _pontos_com_resgate(sequencias)

    saldo = await livro.lancar(_lancamento(PESO_MINIMO_RESGATE))

    assert saldo.lancamento_novo is True
    assert saldo.sequencia_restaurada is True
    assert saldo.pontos_do_dia == PESO_MINIMO_RESGATE
    # Estado salvo deve ter sequência restaurada
    estado = await sequencias.travar(USUARIO_UUID)
    assert estado.atual == 4
    assert estado.resgate_usado_em == HOJE
    assert estado.quebrada_em is None


async def test_resgate_usado_ha_menos_de_7_dias_nao_restaura() -> None:
    """Resgate usado há menos de 7 dias → sequência NÃO restaurada."""
    sequencias = FakeSequencias()
    # Resgate usado há 3 dias
    await sequencias.salvar(
        USUARIO_UUID,
        EstadoSequencia(
            atual=0,
            maior=4,
            quebrada_em=ONTEM,
            antes_da_quebra=4,
            resgate_usado_em=HOJE - timedelta(days=3),
            ultimo_dia=ONTEM,
        ),
    )
    livro = _pontos_com_resgate(sequencias)

    saldo = await livro.lancar(_lancamento(PESO_MINIMO_RESGATE))

    assert saldo.lancamento_novo is True
    assert saldo.sequencia_restaurada is False
    # Estado não muda
    estado = await sequencias.travar(USUARIO_UUID)
    assert estado.resgate_usado_em == HOJE - timedelta(days=3)
    assert estado.quebrada_em == ONTEM


async def test_tarefa_peso_1_nao_restaura() -> None:
    """Tarefa de peso 1 → NÃO restaura a sequência."""
    sequencias = FakeSequencias()
    await sequencias.salvar(
        USUARIO_UUID,
        EstadoSequencia(
            atual=0,
            maior=4,
            quebrada_em=ONTEM,
            antes_da_quebra=4,
            ultimo_dia=ONTEM,
        ),
    )
    livro = _pontos_com_resgate(sequencias)

    saldo = await livro.lancar(_lancamento(1))

    assert saldo.lancamento_novo is True
    assert saldo.sequencia_restaurada is False
    estado = await sequencias.travar(USUARIO_UUID)
    assert estado.quebrada_em == ONTEM


async def test_lancamento_repetido_nao_restaura() -> None:
    """Lançamento repetido (mesma tarefa) → NÃO restaura a sequência."""
    sequencias = FakeSequencias()
    await sequencias.salvar(
        USUARIO_UUID,
        EstadoSequencia(
            atual=0,
            maior=4,
            quebrada_em=ONTEM,
            antes_da_quebra=4,
            ultimo_dia=ONTEM,
        ),
    )
    livro = _pontos_com_resgate(sequencias)

    primeiro = await livro.lancar(_lancamento(PESO_MINIMO_RESGATE))
    segundo = await livro.lancar(_lancamento(PESO_MINIMO_RESGATE))

    assert primeiro.lancamento_novo is True
    assert primeiro.sequencia_restaurada is True
    assert segundo.lancamento_novo is False
    assert segundo.sequencia_restaurada is False
