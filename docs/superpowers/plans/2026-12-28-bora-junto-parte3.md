# Bora junto, parte 3: retrospectiva e cobrança

Specs: `docs/superpowers/specs/2026-12-28-retrospectiva-design.md` e `2026-12-28-cobranca-design.md`.
Valem as recomendações das seções "Decisões do dono". Este arquivo fixa as interfaces e vence as specs se houver diferença.

## Regras de todas as frentes

- Nenhuma leitura de tarefa (texto, horário, quantidade) em `desafios`, `cards` ou `cobranca`.
- Nada de crise, saúde ou humor. Frases curtas, sem culpa e sem gênero.
- Identificadores em inglês; comentários e docstrings em pt-BR, curtos. Tipos completos, sem `Any` nem `any`.
- Flags desligadas por padrão. Desligada: rota responde 404 e a tela esconde a função.
- `RETROSPECTIVA_ATIVA` e `COBRANCA_ATIVA` exigem `DESAFIOS_ATIVOS`. `COBRANCA_ATIVA` exige também as três variáveis do Mercado Pago. Faltando algo, api e worker não sobem (padrão atual das outras flags).
- Nenhuma credencial, CPF real, domínio ou IP no repositório. Nenhuma chamada real ao provedor.

## Variáveis

`RETROSPECTIVA_ATIVA`, `RETROSPECTIVA_SITE` (opcional, texto do rodapé), `COBRANCA_ATIVA`, `MERCADO_PAGO_TOKEN`, `MERCADO_PAGO_SEGREDO_AVISO`, `MERCADO_PAGO_URL_AVISO`.

## Migrações

`0029_cartao_desafio` (após a última, `0028`) e `0030_cobrancas` (após `0029`). Na frente F4, `down_revision` aponta para a `0028` até a integração; quem integra troca para `0029`.

## Retrospectiva

`src/tehia/shared/portas/challenge_card.py`:

```python
class CardFormat(StrEnum):
    TALL = "alto"        # 1080x1920
    SQUARE = "quadrado"  # 1080x1080

@dataclass(frozen=True, slots=True)
class ChallengeCardContent:
    title: str                  # "Leitura · 21 dias"
    period: str                 # "03/02 a 23/02"
    headline: str               # "Juntos somamos 68 dias ativos" | "Fizemos 21 dias de Leitura"
    goal_reached: bool          # desenha "Meta batida"
    nicknames: tuple[str, ...]  # ordem alfabética, até 10; vazia: sem a linha "Com"
    my_points: str | None       # "Marquei 14 de 21 dias"
    site: str | None

class ChallengeCardRendererPort(Protocol):
    def render(self, content: ChallengeCardContent, card_format: CardFormat) -> bytes: ...
```

O renderizador é `ChallengeCardRenderer` em `src/tehia/modulos/cards/infra/challenge_renderer.py`.
Em `nicknames`: os outros que autorizaram, mais o meu só com `apelido=1` (a minha autorização vale para o cartão dos outros).

| Rota | Resposta |
|---|---|
| `GET /api/desafios/{id}/cartao?pontos=0\|1&apelido=0\|1` | 200 `{available: bool, available_from: "AAAA-MM-DD", text: string \| null, authorized: bool}`; `text` nulo antes do prazo |
| `GET /api/desafios/{id}/cartao.png?formato=alto\|quadrado&pontos=&apelido=` | `image/png`; 409 `ainda_nao`; 422; 429 (20 a cada 15 min por conta) |
| `POST /api/desafios/{id}/cartao/autorizar` `{on: bool}` | 204; vale em qualquer fase do desafio |

404 para quem não participa. `available_from` = último dia + 2, no calendário do desafio e no de quem lê (vale o mais tarde).

## Cobrança

`src/tehia/shared/portas/pagamento.py`:

```python
class PaymentStatus(StrEnum):
    PENDING = "pending"; APPROVED = "approved"; CANCELLED = "cancelled"
    REFUNDED = "refunded"; OTHER = "other"

class PaymentUnavailable(Exception): ...   # rede, 5xx, 429 ou resposta ilegível; sem dado pessoal na mensagem
class PaymentRejected(Exception): ...      # o provedor recusou os dados (ex.: documento)

@dataclass(frozen=True, slots=True)
class PixPayment:
    external_id: str
    reference: str              # external_reference = id da nossa cobrança
    status: PaymentStatus
    amount_cents: int
    currency: str               # "BRL"
    copy_paste: str | None
    qr_png_base64: str | None

@dataclass(frozen=True, slots=True)
class PaymentNotice:
    event_id: str
    external_id: str | None     # None: outro tipo de evento, ignorar

class PaymentPort(Protocol):
    async def create_pix(self, *, reference: str, amount_cents: int, description: str,
                         payer_email: str, payer_document: str, expires_at: datetime) -> PixPayment: ...
    async def fetch(self, external_id: str) -> PixPayment | None: ...
    async def find_by_reference(self, reference: str) -> PixPayment | None: ...
    async def cancel(self, external_id: str) -> None: ...
    async def refund(self, external_id: str, *, key: str) -> PaymentStatus: ...
    def read_notice(self, headers: Mapping[str, str], query: Mapping[str, str],
                    body: bytes) -> PaymentNotice | None: ...   # None: assinatura inválida
```

`reference` é também a chave de repetição de `create_pix`. Adaptador: `MercadoPagoPayments` em `src/tehia/adaptadores/pagamento/mercado_pago.py`, construtor `(client: httpx.AsyncClient, token: str, notice_secret: str, notice_url: str)`.

- A cobrança é gravada e **confirmada no banco antes** de chamar o provedor; nenhuma chamada HTTP com transação ou trava aberta.
- QR e copia e cola não são guardados: vêm de `fetch`. `documento`, e-mail e corpo do aviso nunca vão para banco, log ou erro.
- Um só caso de uso, `settle(charge_id, payment)`, serve ao aviso, ao "Já paguei" e ao worker. Só libera aprovado, BRL, 2990 centavos e referência nossa. A liberação passa por uma porta implementada sobre `ManageChallenges.release`.
- Apagar conta não chama o provedor: zera os vínculos; o worker cancela depois a cobrança aberta sem desafio.
- Paga sem ter o que liberar vira `a_devolver`; valor ou moeda errada, `divergente`. Sem devolução automática.
- Comandos de operação: listar as que pedem conferência e `estornar <código>`. Liberar à mão com cobrança aberta cancela a cobrança; se ela já foi paga, vira `a_devolver`.
- Com a flag desligada e credencial presente, avisos e conferência periódica das cobranças abertas continuam.

| Rota | Resposta |
|---|---|
| `GET /api/desafios/{id}/cobranca` | 200 `Charge` |
| `POST /api/desafios/{id}/cobranca` `{document}` | 200 `Charge`; 409 `ja_liberado`; 422 `documento_invalido`; 503 `pagamento_indisponivel`; 429 |
| `POST /api/desafios/{id}/cobranca/conferir` | 200 `Charge`; 503; 429 |
| `POST /pagamentos/aviso/mercadopago` | 200; 401 assinatura; 413; 500 para reenvio |

`Charge = {state: "none" | "open" | "paid" | "review", amount_cents: number, copy_paste: string | null, qr_png_base64: string | null, expires_at: string | null}`.
`none`: nenhuma, vencida ou criação sem resposta (repetir usa a mesma cobrança ainda válida). `review`: divergente ou a devolver. 404 para quem não é dono e com a flag desligada.

## Frentes

| Frente | Branch | Arquivos |
|---|---|---|
| F1 Regras e rotas do cartão | `p3/cartao-api` | porta, `modulos/desafios`, 0029, `apps/`, `settings`, testes |
| F2 Desenho do cartão | `p3/cartao-desenho` | porta (cópia exata) e `modulos/cards`, testes |
| F3 Tela do cartão | `p3/cartao-tela` | `portal/` |
| F4 Regras e rotas da cobrança | `p3/cobranca-api` | porta, `modulos/cobranca`, 0030, `apps/`, `settings`, testes |
| F5 Mercado Pago | `p3/cobranca-mp` | porta (cópia exata) e `adaptadores/pagamento`, testes |
| F6 Tela da cobrança | `p3/cobranca-tela` | `portal/` |
| F7 Termo, OpenSpec e guia | `p3/docs` | `docs/`, `openspec/`, termo |
