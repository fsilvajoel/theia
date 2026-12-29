import json
from collections.abc import Callable

import httpx
import pytest
from pydantic import SecretStr

from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.ia import OpenRouterIA
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Err, Ok

CHAVE_SECRETA = "chave-secreta-de-teste"


def _resposta_com_conteudo(conteudo: str, status: int = 200) -> httpx.Response:
    return httpx.Response(
        status,
        json={"choices": [{"message": {"role": "assistant", "content": conteudo}}]},
    )


def _modelo_da_requisicao(requisicao: httpx.Request) -> str:
    decodificado: object = json.loads(requisicao.content)
    assert isinstance(decodificado, dict)
    modelo: object = decodificado.get("model")
    assert isinstance(modelo, str)
    return modelo


def _responde_sempre(conteudo: str) -> Callable[[httpx.Request], httpx.Response]:
    def manipular(requisicao: httpx.Request) -> httpx.Response:
        return _resposta_com_conteudo(conteudo)

    return manipular


def _ia_com_manipulador(
    manipular: Callable[[httpx.Request], httpx.Response],
) -> OpenRouterIA:
    cliente = OpenRouterCliente(SecretStr(CHAVE_SECRETA), transport=httpx.MockTransport(manipular))
    return OpenRouterIA(cliente)


def test_completar_devolve_dict_quando_resposta_traz_json_objeto_valido() -> None:
    modelos: list[str] = []
    formatos: list[object] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        modelos.append(_modelo_da_requisicao(requisicao))
        decodificado: object = json.loads(requisicao.content)
        assert isinstance(decodificado, dict)
        formatos.append(decodificado.get("response_format"))
        return _resposta_com_conteudo('{"nome": "Ana", "quantidade": 2}')

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("Monte a resposta.", {"nome": "texto"})

    assert isinstance(resultado, Ok)
    assert resultado.valor == {"nome": "Ana", "quantidade": 2}
    assert modelos == ["deepseek/deepseek-v4.1-flash"]
    assert formatos == [{"type": "json_object"}]


def test_completar_usa_modelo_reserva_quando_principal_retorna_429() -> None:
    modelos: list[str] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        modelo = _modelo_da_requisicao(requisicao)
        modelos.append(modelo)
        if modelo == "deepseek/deepseek-v4.1-flash":
            return httpx.Response(429, json={"erro": "limite excedido"})
        return _resposta_com_conteudo('{"ok": true}')

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("Monte a resposta.", {"ok": "booleano"})

    assert isinstance(resultado, Ok)
    assert resultado.valor == {"ok": True}
    assert modelos == [
        "deepseek/deepseek-v4.1-flash",
        "openai/gpt-6-luna",
    ]


def test_completar_usa_modelo_reserva_quando_principal_estoura_timeout() -> None:
    chamadas = 0

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        nonlocal chamadas
        chamadas += 1
        if chamadas == 1:
            raise httpx.ReadTimeout("demorou demais", request=requisicao)
        return _resposta_com_conteudo('{"ok": true}')

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("Monte a resposta.", {"ok": "booleano"})

    assert isinstance(resultado, Ok)
    assert resultado.valor == {"ok": True}
    assert chamadas == 2


def test_completar_devolve_erro_quando_a_cadeia_inteira_falha() -> None:
    modelos: list[str] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        modelos.append(_modelo_da_requisicao(requisicao))
        return httpx.Response(500, json={"erro": "falha interna"})

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("Monte a resposta.", {"ok": "booleano"})

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroIA)
    assert modelos == [
        "deepseek/deepseek-v4.1-flash",
        "openai/gpt-6-luna",
        "z-ai/glm-5.3:free",
    ]


def test_completar_devolve_erro_quando_conteudo_nao_e_json_objeto() -> None:
    chamadas = 0

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        nonlocal chamadas
        chamadas += 1
        return _resposta_com_conteudo("isto não é um objeto JSON")

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("Monte a resposta.", {"ok": "booleano"})

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroIA)
    assert chamadas == 1


def test_completar_devolve_erro_quando_conteudo_e_json_mas_nao_objeto() -> None:
    def manipular(requisicao: httpx.Request) -> httpx.Response:
        return _resposta_com_conteudo('["um", "dois"]')

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("Monte a resposta.", {"ok": "booleano"})

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroIA)


def test_classificar_intencao_devolve_nome_quando_esta_exatamente_na_lista() -> None:
    conteudos_recebidos: list[str] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        decodificado: object = json.loads(requisicao.content)
        assert isinstance(decodificado, dict)
        mensagens: object = decodificado.get("messages")
        assert isinstance(mensagens, list)
        for mensagem in mensagens:
            assert isinstance(mensagem, dict)
            conteudo_msg: object = mensagem.get("content")
            assert isinstance(conteudo_msg, str)
            conteudos_recebidos.append(conteudo_msg)
        return _resposta_com_conteudo("criar_lembrete")

    ia = _ia_com_manipulador(manipular)
    resultado = ia.classificar_intencao(
        "me lembre de ligar amanhã",
        ["criar_lembrete", "cancelar_lembrete"],
    )

    assert isinstance(resultado, Ok)
    assert resultado.valor == "criar_lembrete"
    assert any("me lembre de ligar amanhã" in texto for texto in conteudos_recebidos)
    assert any("criar_lembrete" in texto for texto in conteudos_recebidos)


def test_classificar_intencao_aceita_nome_com_espacos_e_caixa_diferentes() -> None:
    ia = _ia_com_manipulador(lambda _r: _resposta_com_conteudo("  Criar_Lembrete\n"))
    resultado = ia.classificar_intencao("oi", ["criar_lembrete", "cancelar_lembrete"])

    assert isinstance(resultado, Ok)
    assert resultado.valor == "criar_lembrete"


def test_classificar_intencao_rejeita_resposta_em_json() -> None:
    for conteudo in (
        '{"intencao": "adiar_lembrete"}',
        '{"nome": "adiar_lembrete"}',
        '{"resposta": "adiar_lembrete"}',
        '"adiar_lembrete"',
    ):
        ia = _ia_com_manipulador(_responde_sempre(conteudo))
        resultado = ia.classificar_intencao(
            "daqui a pouco eu faço", ["adiar_lembrete", "criar_lembrete"]
        )

        assert isinstance(resultado, Err)
        assert isinstance(resultado.erro, ErroIA)


def test_classificar_intencao_rejeita_nome_dentro_de_frase() -> None:
    ia = _ia_com_manipulador(lambda _r: _resposta_com_conteudo("A intenção é criar_lembrete"))
    resultado = ia.classificar_intencao("oi", ["criar_lembrete", "cancelar_lembrete"])

    assert isinstance(resultado, Err)


def test_classificar_intencao_devolve_erro_quando_resposta_fora_da_lista() -> None:
    ia = _ia_com_manipulador(lambda _r: _resposta_com_conteudo("outra_coisa"))
    resultado = ia.classificar_intencao("qualquer texto", ["criar_lembrete", "cancelar_lembrete"])

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroIA)


def test_classificar_intencao_devolve_erro_quando_os_modelos_falham() -> None:
    def manipular(requisicao: httpx.Request) -> httpx.Response:
        return httpx.Response(429, json={"erro": "limite excedido"})

    ia = _ia_com_manipulador(manipular)
    resultado = ia.classificar_intencao("qualquer texto", ["criar_lembrete", "cancelar_lembrete"])

    assert isinstance(resultado, Err)
    assert isinstance(resultado.erro, ErroIA)


def test_classificar_intencao_devolve_erro_com_texto_ou_lista_vazios() -> None:
    ia = _ia_com_manipulador(lambda _r: _resposta_com_conteudo("criar_lembrete"))

    vazio_texto = ia.classificar_intencao("  ", ["criar_lembrete"])
    vazia_lista = ia.classificar_intencao("oi", [])

    assert isinstance(vazio_texto, Err)
    assert isinstance(vazia_lista, Err)


def test_chave_nao_aparece_no_repr_do_cliente_nem_no_da_ia() -> None:
    def manipular(requisicao: httpx.Request) -> httpx.Response:
        return _resposta_com_conteudo('{"ok": true}')

    cliente = OpenRouterCliente(SecretStr(CHAVE_SECRETA), transport=httpx.MockTransport(manipular))
    ia = OpenRouterIA(cliente)

    assert CHAVE_SECRETA not in repr(cliente)
    assert CHAVE_SECRETA not in str(cliente)
    assert CHAVE_SECRETA not in repr(ia)
    assert CHAVE_SECRETA not in str(ia)


PROVIDER_ESPERADO = {"zdr": True, "data_collection": "deny", "require_parameters": True}


def _provider_da_requisicao(requisicao: httpx.Request) -> object:
    decodificado: object = json.loads(requisicao.content)
    assert isinstance(decodificado, dict)
    provedor: object = decodificado.get("provider")
    return provedor


@pytest.mark.parametrize(
    "usar_reserva",
    [pytest.param(False, id="modelo_principal"), pytest.param(True, id="modelo_reserva")],
)
def test_completar_envia_provedor_zdr_no_modelo_principal_e_reserva(
    usar_reserva: bool,
) -> None:
    provedores: list[object] = []
    modelos: list[str] = []

    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        provedores.append(_provider_da_requisicao(requisicao))
        modelo = _modelo_da_requisicao(requisicao)
        modelos.append(modelo)
        if usar_reserva and modelo == "deepseek/deepseek-v4.1-flash":
            return httpx.Response(429, json={"erro": "limite excedido"})
        return _resposta_com_conteudo('{"ok": true}')

    ia = _ia_com_manipulador(manipulador)
    resultado = ia.completar("Monte a resposta.", {"ok": "booleano"})

    assert isinstance(resultado, Ok)
    assert provedores == [PROVIDER_ESPERADO] * len(modelos)
    assert modelos == (
        ["deepseek/deepseek-v4.1-flash", "openai/gpt-6-luna"]
        if usar_reserva
        else ["deepseek/deepseek-v4.1-flash"]
    )


@pytest.mark.parametrize(
    "usar_reserva",
    [pytest.param(False, id="modelo_principal"), pytest.param(True, id="modelo_reserva")],
)
def test_classificar_intencao_envia_provedor_zdr_no_modelo_principal_e_reserva(
    usar_reserva: bool,
) -> None:
    provedores: list[object] = []
    modelos: list[str] = []

    def manipulador(requisicao: httpx.Request) -> httpx.Response:
        provedores.append(_provider_da_requisicao(requisicao))
        modelo = _modelo_da_requisicao(requisicao)
        modelos.append(modelo)
        if usar_reserva and modelo == "deepseek/deepseek-v4.1-flash":
            return httpx.Response(429, json={"erro": "limite excedido"})
        return _resposta_com_conteudo("criar_lembrete")

    ia = _ia_com_manipulador(manipulador)
    resultado = ia.classificar_intencao(
        "me lembre de ligar amanhã", ["criar_lembrete", "cancelar_lembrete"]
    )

    assert isinstance(resultado, Ok)
    assert provedores == [PROVIDER_ESPERADO] * len(modelos)
    assert modelos == (
        ["deepseek/deepseek-v4.1-flash", "openai/gpt-6-luna"]
        if usar_reserva
        else ["deepseek/deepseek-v4.1-flash"]
    )


@pytest.mark.parametrize("status", [402, 404, 429, 503])
def test_avanca_para_o_proximo_modelo_nos_codigos_elegiveis(status: int) -> None:
    modelos: list[str] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        modelo = _modelo_da_requisicao(requisicao)
        modelos.append(modelo)
        if modelo == "a/um":
            return httpx.Response(status, json={"erro": "x"})
        return _resposta_com_conteudo('{"ok": true}')

    cliente = OpenRouterCliente(SecretStr(CHAVE_SECRETA), transport=httpx.MockTransport(manipular))
    ia = OpenRouterIA(cliente, cadeia=lambda: ["a/um", "b/dois", "c/tres"])
    resultado = ia.completar("p", {"ok": "booleano"})

    assert isinstance(resultado, Ok)
    assert modelos == ["a/um", "b/dois"]


@pytest.mark.parametrize("status", [401, 403])
def test_chave_invalida_nao_avanca(status: int) -> None:
    modelos: list[str] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        modelos.append(_modelo_da_requisicao(requisicao))
        return httpx.Response(status, json={"erro": "x"})

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("p", {})

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == f"http_{status}"
    assert len(modelos) == 1


def test_resposta_invalida_nao_avanca() -> None:
    modelos: list[str] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        modelos.append(_modelo_da_requisicao(requisicao))
        return httpx.Response(200, text="isto não é json")

    ia = _ia_com_manipulador(manipular)
    resultado = ia.completar("p", {})

    assert isinstance(resultado, Err)
    assert resultado.erro.codigo == "resposta_invalida"
    assert len(modelos) == 1


def test_cadeia_e_lida_a_cada_chamada_e_provider_zdr_em_todos_os_passos() -> None:
    modelos: list[str] = []
    provedores: list[object] = []
    cadeia = ["a/um", "b/dois"]

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        modelos.append(_modelo_da_requisicao(requisicao))
        provedores.append(_provider_da_requisicao(requisicao))
        return httpx.Response(402, json={"erro": "x"})

    cliente = OpenRouterCliente(SecretStr(CHAVE_SECRETA), transport=httpx.MockTransport(manipular))
    ia = OpenRouterIA(cliente, cadeia=lambda: cadeia)
    ia.completar("p", {})
    cadeia[:] = ["c/tres"]
    ia.completar("p", {})

    assert modelos == ["a/um", "b/dois", "c/tres"]
    assert provedores == [PROVIDER_ESPERADO] * 3


def test_registra_estado_por_modelo() -> None:
    from tehia.adaptadores.openrouter.estado import EstadoModelo, RegistroEstadoModelos

    eventos: list[tuple[str, str]] = []

    class Arm:
        def registrar_sucesso(self, modelo: str, em: object) -> None:
            eventos.append(("ok", modelo))

        def registrar_erro(self, modelo: str, codigo: str, em: object) -> None:
            eventos.append((codigo, modelo))

        def listar(self) -> list[EstadoModelo]:
            return []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        if _modelo_da_requisicao(requisicao) == "a/um":
            return httpx.Response(402, json={})
        return _resposta_com_conteudo("{}")

    cliente = OpenRouterCliente(SecretStr(CHAVE_SECRETA), transport=httpx.MockTransport(manipular))
    ia = OpenRouterIA(
        cliente,
        cadeia=lambda: ["a/um", "b/dois"],
        estado=RegistroEstadoModelos(Arm()),
    )
    ia.completar("p", {})

    assert eventos == [("http_402", "a/um"), ("ok", "b/dois")]


@pytest.mark.parametrize(
    ("modelo", "max_tokens", "raciocinio"),
    [
        ("deepseek/deepseek-v4.1-flash", 1200, {"effort": "none"}),
        ("openai/gpt-6-luna", 1200, {"effort": "none"}),
        # Raciocínio obrigatório neste modelo: só dá para reduzir.
        ("z-ai/glm-5.3:free", 4000, {"effort": "low"}),
        # Modelo sem suporte conferido: nada a mais, para não derrubar o roteamento.
        ("outro/modelo", None, None),
    ],
)
def test_pedido_leva_os_limites_conferidos_de_cada_modelo(
    modelo: str, max_tokens: int | None, raciocinio: dict[str, str] | None
) -> None:
    corpos: list[dict[str, object]] = []

    def manipular(requisicao: httpx.Request) -> httpx.Response:
        corpo: object = json.loads(requisicao.content)
        assert isinstance(corpo, dict)
        corpos.append(corpo)
        return _resposta_com_conteudo('{"ok": true}')

    cliente = OpenRouterCliente(SecretStr(CHAVE_SECRETA), transport=httpx.MockTransport(manipular))
    OpenRouterIA(cliente, cadeia=lambda: [modelo]).completar("oi", {"ok": "booleano"})

    (corpo,) = corpos
    assert corpo.get("max_tokens") == max_tokens
    assert corpo.get("reasoning") == raciocinio
    assert ("max_tokens" in corpo) is (max_tokens is not None)
    assert ("reasoning" in corpo) is (raciocinio is not None)
