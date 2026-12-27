import json
import time
from collections.abc import Sequence

import httpx
import structlog

from tehia.adaptadores.openrouter.cliente import OpenRouterCliente
from tehia.shared.erros import Erro
from tehia.shared.portas.ia import ErroIA
from tehia.shared.resultado import Err, Ok, Resultado

_log = structlog.get_logger()

MODELO_PRINCIPAL_PADRAO = "openai/gpt-6-luna"
MODELO_RESERVA_PADRAO = "google/gemma-4-26b-a4b-it"

# Proteções de dados da ADR 0011 enviadas à OpenRouter em toda chamada de chat:
# zdr = zero data retention, data_collection = nega coleta de dados,
# require_parameters = só usa provedor que aceite todos os parâmetros enviados.
PROVIDER_ZDR = {
    "zdr": True,
    "data_collection": "deny",
    "require_parameters": True,
}


class OpenRouterIA:
    """Adaptador da porta de IA sobre a OpenRouter.

    Recebe um ``OpenRouterCliente`` já pronto (injeção; os testes usam
    ``httpx.MockTransport`` no cliente). Se o modelo principal falhar com 429,
    5xx ou timeout, tenta o modelo de reserva uma única vez.
    """

    def __init__(
        self,
        cliente: OpenRouterCliente,
        *,
        modelo_principal: str = MODELO_PRINCIPAL_PADRAO,
        modelo_reserva: str = MODELO_RESERVA_PADRAO,
    ) -> None:
        self._cliente = cliente
        self._modelo_principal = modelo_principal
        self._modelo_reserva = modelo_reserva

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
        objeto = self._interpretar_objeto_json(resultado.valor)
        if objeto is None:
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
        nome = self._extrair_intencao(resultado.valor, intencoes)
        if nome is None:
            return Err(
                ErroIA(
                    codigo="intencao_invalida",
                    mensagem="A resposta da OpenRouter não é o nome de uma intenção válida.",
                )
            )
        return Ok(nome)

    def __repr__(self) -> str:
        return (
            f"OpenRouterIA(modelo_principal={self._modelo_principal!r}, "
            f"modelo_reserva={self._modelo_reserva!r})"
        )

    def _pedir(self, sistema: str, usuario: str, *, formato_json: bool) -> Resultado[str, ErroIA]:
        resultado = self._pedir_ao_modelo(
            self._modelo_principal, sistema, usuario, formato_json=formato_json
        )
        if isinstance(resultado, Ok):
            return resultado
        if not self._deve_usar_reserva(resultado.erro):
            return resultado
        _log.info(
            "ia.reserva",
            provedor="openrouter",
            modelo=self._modelo_reserva,
            codigo=resultado.erro.codigo,
        )
        return self._pedir_ao_modelo(
            self._modelo_reserva, sistema, usuario, formato_json=formato_json
        )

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
    def _deve_usar_reserva(erro: Erro) -> bool:
        return erro.codigo in {"timeout", "transporte", "http_429"} or erro.codigo.startswith(
            "http_5"
        )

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
