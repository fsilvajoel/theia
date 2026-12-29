import json
import time
from collections.abc import Callable, Mapping, Sequence
from typing import Final

import httpx
import structlog

from tehia.adaptadores.openrouter.cadeia import CADEIA_PADRAO
from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.adaptadores.openrouter.estado import RegistroEstadoModelos
from tehia.shared.erros import Erro
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Err, Ok, Resultado

_log = structlog.get_logger()

# Códigos que avançam para o próximo modelo da cadeia. 401/403 (chave inválida) e
# resposta inválida não avançam: valem para qualquer modelo ou são falha de conteúdo.
_CODIGOS_QUE_AVANCAM = frozenset({"timeout", "transporte", "http_402", "http_404", "http_429"})

# Passado este tempo, a cadeia não tenta mais um modelo (a pessoa está esperando).
TEMPO_DA_CADEIA_SEGUNDOS = 12.0

# Proteções de dados da ADR 0011 enviadas à OpenRouter em toda chamada de chat:
# zdr = zero data retention, data_collection = nega coleta de dados,
# require_parameters = só usa provedor que aceite todos os parâmetros enviados.
PROVIDER_ZDR = {
    "zdr": True,
    "data_collection": "deny",
    "require_parameters": True,
}

# Teto de saída e raciocínio por modelo, conferidos em 29/12/2026 nos endpoints ZDR
# (GET /api/v1/endpoints/zdr) e em /api/v1/models. Com require_parameters ligado, só entra
# aqui o que foi conferido: modelo fora da tabela vai sem esses campos.
# No GLM o raciocínio é obrigatório ("none" é recusado) e gasta do mesmo teto.
LIMITES_POR_MODELO: Final[Mapping[str, Mapping[str, object]]] = {
    "deepseek/deepseek-v4.1-flash": {"max_tokens": 1200, "reasoning": {"effort": "none"}},
    "openai/gpt-6-luna": {"max_tokens": 1200, "reasoning": {"effort": "none"}},
    "z-ai/glm-5.3:free": {"max_tokens": 4000, "reasoning": {"effort": "low"}},
}


def _log_off_format(model: str, code: str) -> None:
    """Resposta que chegou, mas não serve: só o modelo e o código, nunca o conteúdo."""
    _log.warning("ia.fora_formato", provedor="openrouter", modelo=model, codigo=code)


class OpenRouterIA:
    """Adaptador da porta de IA sobre a OpenRouter.

    Recebe um ``OpenRouterCliente`` já pronto (injeção; os testes usam
    ``httpx.MockTransport`` no cliente) e um provedor da cadeia de modelos,
    consultado a cada chamada. Cada modelo é tentado na ordem se o anterior
    falhar por 402, 404, 429, 5xx, timeout ou transporte.
    """

    def __init__(
        self,
        cliente: OpenRouterCliente,
        *,
        cadeia: Callable[[], Sequence[str]] | None = None,
        estado: RegistroEstadoModelos | None = None,
    ) -> None:
        self._cliente = cliente
        self._cadeia: Callable[[], Sequence[str]] = (
            cadeia if cadeia is not None else lambda: CADEIA_PADRAO
        )
        self._estado = estado

    def completar(
        self, prompt: str, schema: dict[str, object]
    ) -> Resultado[dict[str, object], ErroIA]:
        esquema = json.dumps(schema, ensure_ascii=False, sort_keys=True)
        sistema = (
            "Responda apenas com um objeto JSON válido, sem nenhum texto antes "
            f"ou depois, seguindo exatamente este esquema: {esquema}"
        )
        resultado = self._pedir(sistema, prompt, formato_json=True)
        if isinstance(resultado, Err):
            return resultado
        modelo, conteudo = resultado.valor
        objeto = self._interpretar_objeto_json(conteudo)
        if objeto is None:
            _log_off_format(modelo, "json_invalido")
            return Err(
                ErroIA(
                    codigo="json_invalido",
                    mensagem="A resposta da OpenRouter não é um objeto JSON válido.",
                )
            )
        return Ok(objeto)

    def classificar_intencao(self, texto: str, intencoes: Sequence[str]) -> Resultado[str, ErroIA]:
        if not texto.strip() or not intencoes:
            return Err(
                ErroIA(
                    codigo="entrada_invalida",
                    mensagem="Texto e lista de intenções não podem ser vazios.",
                )
            )
        sistema = (
            "Você classifica a intenção de uma mensagem. "
            "Responda apenas com exatamente um destes nomes, "
            "em texto puro, sem JSON, sem explicação e sem aspas: " + ", ".join(intencoes) + "."
        )
        resultado = self._pedir(sistema, texto, formato_json=False)
        if isinstance(resultado, Err):
            return resultado
        modelo, conteudo = resultado.valor
        nome = self._extrair_intencao(conteudo, intencoes)
        if nome is None:
            _log_off_format(modelo, "intencao_invalida")
            return Err(
                ErroIA(
                    codigo="intencao_invalida",
                    mensagem="A resposta da OpenRouter não é o nome de uma intenção válida.",
                )
            )
        return Ok(nome)

    def __repr__(self) -> str:
        return "OpenRouterIA()"

    def _pedir(
        self, sistema: str, usuario: str, *, formato_json: bool
    ) -> Resultado[tuple[str, str], ErroIA]:
        """Devolve ``(modelo que respondeu, conteúdo)``."""
        modelos = list(self._cadeia())
        ultimo: Resultado[str, ErroIA] = Err(
            ErroIA(codigo="cadeia_vazia", mensagem="Nenhum modelo de IA configurado.")
        )
        inicio = time.monotonic()
        for posicao, modelo in enumerate(modelos):
            if posicao and time.monotonic() - inicio >= TEMPO_DA_CADEIA_SEGUNDOS:
                break
            ultimo = self._pedir_ao_modelo(modelo, sistema, usuario, formato_json=formato_json)
            if isinstance(ultimo, Ok):
                if self._estado is not None:
                    self._estado.sucesso(modelo)
                return Ok((modelo, ultimo.valor))
            if self._estado is not None:
                self._estado.erro(modelo, ultimo.erro.codigo)
            if not self._deve_avancar(ultimo.erro):
                break
            if posicao + 1 < len(modelos):
                _log.info(
                    "ia.reserva",
                    provedor="openrouter",
                    modelo=modelos[posicao + 1],
                    codigo=ultimo.erro.codigo,
                )
        assert isinstance(ultimo, Err)  # noqa: S101 (sucesso já saiu do laço)
        return ultimo

    def _pedir_ao_modelo(
        self, modelo: str, sistema: str, usuario: str, *, formato_json: bool
    ) -> Resultado[str, ErroIA]:
        inicio = time.monotonic()
        resultado = self._enviar_ao_modelo(modelo, sistema, usuario, formato_json=formato_json)
        if isinstance(resultado, Err):
            codigo = resultado.erro.codigo
            campos: dict[str, str | int] = {
                "provedor": "openrouter",
                "modelo": modelo,
                "codigo": codigo,
                "latencia_ms": int((time.monotonic() - inicio) * 1000),
            }
            if codigo.startswith("http_") and codigo[5:].isdigit():
                campos["status"] = int(codigo[5:])
            _log.warning("ia.falhou", **campos)
        else:
            _log.info(
                "ia.respondida",
                provedor="openrouter",
                modelo=modelo,
                latencia_ms=int((time.monotonic() - inicio) * 1000),
            )
        return resultado

    def _enviar_ao_modelo(
        self, modelo: str, sistema: str, usuario: str, *, formato_json: bool
    ) -> Resultado[str, ErroIA]:
        corpo: dict[str, object] = {
            "model": modelo,
            "messages": [
                {"role": "system", "content": sistema},
                {"role": "user", "content": usuario},
            ],
            "provider": PROVIDER_ZDR,
            **LIMITES_POR_MODELO.get(modelo, {}),
        }
        if formato_json:
            corpo["response_format"] = {"type": "json_object"}
        try:
            resposta = self._cliente.post_chat_completions(corpo)
        except httpx.TimeoutException:
            return Err(
                ErroIA(
                    codigo="timeout",
                    mensagem="A OpenRouter demorou demais para responder.",
                )
            )
        except httpx.HTTPError:
            return Err(
                ErroIA(
                    codigo="transporte",
                    mensagem="Não foi possível falar com a OpenRouter.",
                )
            )
        if not 200 <= resposta.status_code < 300:
            return Err(
                ErroIA(
                    codigo=f"http_{resposta.status_code}",
                    mensagem=(f"A OpenRouter respondeu com erro {resposta.status_code}."),
                )
            )
        conteudo = self._extrair_conteudo(resposta)
        if conteudo is None:
            return Err(
                ErroIA(
                    codigo="resposta_invalida",
                    mensagem="A resposta da OpenRouter não veio no formato esperado.",
                )
            )
        return Ok(conteudo)

    @staticmethod
    def _deve_avancar(erro: Erro) -> bool:
        return erro.codigo in _CODIGOS_QUE_AVANCAM or erro.codigo.startswith("http_5")

    @staticmethod
    def _extrair_conteudo(resposta: httpx.Response) -> str | None:
        try:
            decodificado: object = resposta.json()
        except ValueError:
            return None
        if not isinstance(decodificado, dict):
            return None
        opcoes: object = decodificado.get("choices")
        if not isinstance(opcoes, list) or len(opcoes) == 0:
            return None
        primeira: object = opcoes[0]
        if not isinstance(primeira, dict):
            return None
        mensagem: object = primeira.get("message")
        if not isinstance(mensagem, dict):
            return None
        conteudo: object = mensagem.get("content")
        if not isinstance(conteudo, str):
            return None
        return conteudo

    @staticmethod
    def _interpretar_objeto_json(conteudo: str) -> dict[str, object] | None:
        try:
            decodificado: object = json.loads(conteudo)
        except ValueError:
            return None
        if not isinstance(decodificado, dict):
            return None
        objeto: dict[str, object] = {}
        for chave, valor in decodificado.items():
            if not isinstance(chave, str):
                return None
            valor_objeto: object = valor
            objeto[chave] = valor_objeto
        return objeto

    @staticmethod
    def _extrair_intencao(conteudo: str, intencoes: Sequence[str]) -> str | None:
        candidato = conteudo.strip().casefold()
        for intencao in intencoes:
            if intencao.casefold() == candidato:
                return intencao
        return None
