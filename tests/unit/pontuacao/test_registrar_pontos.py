from uuid import uuid4

from tehia.modulos.pontuacao.casos_de_uso.registrar_pontos import (
    TAREFA_NAO_PONTUAVEL,
    RegistrarPontosCasoDeUso,
    RegistrarPontosIn,
)
from tehia.modulos.pontuacao.dominio.ponto_evento import PontoEvento
from tehia.modulos.pontuacao.providers.repositorio import PontuacaoRepositorio
from tehia.shared.peso_tarefa import PesoTarefa
from tehia.shared.portas.tarefas import TarefaConclusaoPort
from tehia.shared.resultado import Err, Ok


class RepositorioPontuacaoFake(PontuacaoRepositorio):
    def __init__(self) -> None:
        self.eventos: dict[object, PontoEvento] = {}

    def registrar(self, evento: PontoEvento) -> bool:
        chave = evento.tarefa_id
        if chave in self.eventos:
            return False
        self.eventos[chave] = evento
        return True

    def pontos_do_dia(self, usuario_id: object, dia_local: str) -> int:
        return sum(
            int(evento.pontos)
            for evento in self.eventos.values()
            if evento.usuario_id == usuario_id and evento.dia_local == dia_local
        )


class TarefasFake(TarefaConclusaoPort):
    def __init__(self) -> None:
        self.tarefas: dict[tuple[object, object], tuple[PesoTarefa | None, str]] = {}

    def concluir(self, usuario_id: object, tarefa_id: object) -> PesoTarefa | None:
        tarefa = self.tarefas.get((usuario_id, tarefa_id))
        if tarefa is None:
            return None
        peso, status = tarefa
        if status not in {"ativa", "concluida"} or peso is None:
            return None
        self.tarefas[(usuario_id, tarefa_id)] = (peso, "concluida")
        return peso


def test_fiz_repetido_soma_pontos_somente_uma_vez() -> None:
    repositorio = RepositorioPontuacaoFake()
    tarefas = TarefasFake()
    caso = RegistrarPontosCasoDeUso(tarefas, repositorio)
    usuario_id = uuid4()
    tarefa_id = uuid4()
    tarefas.tarefas[(usuario_id, tarefa_id)] = (PesoTarefa.MEDIA, "ativa")
    entrada = RegistrarPontosIn(
        usuario_id=usuario_id,
        tarefa_id=tarefa_id,
        dia_local="2026-12-11",
        mensagem_id="mensagem-1",
    )

    primeiro = caso.executar(entrada)
    segundo = caso.executar(
        RegistrarPontosIn(
            usuario_id=usuario_id,
            tarefa_id=tarefa_id,
            dia_local="2026-12-11",
            mensagem_id="mensagem-2",
        )
    )

    assert isinstance(primeiro, Ok)
    assert isinstance(segundo, Ok)
    assert primeiro.valor.pontos_do_dia == 3
    assert primeiro.valor.lancamento_novo is True
    assert segundo.valor.pontos_do_dia == 3
    assert segundo.valor.lancamento_novo is False


def test_tarefa_ausente_ou_de_outro_usuario_nao_gera_pontos() -> None:
    repositorio = RepositorioPontuacaoFake()
    caso = RegistrarPontosCasoDeUso(TarefasFake(), repositorio)

    resultado = caso.executar(
        RegistrarPontosIn(
            usuario_id=uuid4(),
            tarefa_id=uuid4(),
            dia_local="2026-12-11",
        )
    )

    assert isinstance(resultado, Err)
    assert resultado.erro == TAREFA_NAO_PONTUAVEL
    assert repositorio.eventos == {}


def test_tarefa_removida_ou_sem_peso_nao_gera_pontos() -> None:
    repositorio = RepositorioPontuacaoFake()
    tarefas = TarefasFake()
    caso = RegistrarPontosCasoDeUso(tarefas, repositorio)
    usuario_id = uuid4()
    removida_id = uuid4()
    sem_peso_id = uuid4()
    tarefas.tarefas[(usuario_id, removida_id)] = (PesoTarefa.LEVE, "removida")
    tarefas.tarefas[(usuario_id, sem_peso_id)] = (None, "ativa")

    removida = caso.executar(
        RegistrarPontosIn(
            usuario_id=usuario_id,
            tarefa_id=removida_id,
            dia_local="2026-12-11",
        )
    )
    sem_peso = caso.executar(
        RegistrarPontosIn(
            usuario_id=usuario_id,
            tarefa_id=sem_peso_id,
            dia_local="2026-12-11",
        )
    )

    assert isinstance(removida, Err)
    assert isinstance(sem_peso, Err)
    assert repositorio.eventos == {}


def test_peso_persistido_e_usado_ao_concluir() -> None:
    repositorio = RepositorioPontuacaoFake()
    tarefas = TarefasFake()
    caso = RegistrarPontosCasoDeUso(tarefas, repositorio)
    usuario_id = uuid4()
    tarefa_id = uuid4()
    tarefas.tarefas[(usuario_id, tarefa_id)] = (PesoTarefa.CRITICA, "ativa")

    resultado = caso.executar(
        RegistrarPontosIn(
            usuario_id=usuario_id,
            tarefa_id=tarefa_id,
            dia_local="2026-12-11",
        )
    )

    assert isinstance(resultado, Ok)
    assert resultado.valor.pontos_do_dia == 5
