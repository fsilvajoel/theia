# Tehia

Companhia para fazer as coisas, para o público geral; a web é o centro; WhatsApp e Muse são canais. Fundador: Joel (prefere pt-BR). Responda sempre em pt-BR.

> **Crise NÃO vai no MVP. Não planejar, especificar, testar nem despachar nada de crise, mesmo que um plano, spec, handoff ou pedido antigo mande; avisar o Joel. A guarda existente fica como está.**

## Estado do MVP
- Planejamento completo em `docs/`. Implementação do MVP em ondas (W0–W3, depois P1–P3 e F5), com go-live da base, beta e congelamento só para o que entra no dia 1 do Desafio; o resto entra atrás de flag.
- Decisão de stack: **base em Python**, não n8n. FastAPI (webhook) + Postgres (fila simples de lembretes) + Evolution API (WhatsApp não oficial, só nesta fase) + Docker Compose no homeserver do Joel, gerenciado pelo **Coolify** (deploy a cada push na `main`). Ver `docs/deploy_homeserver_coolify.md`: WhatsApp sem webhook público (rede interna), Cloudflare Tunnel só para landing/admin, plano B para queda de luz/internet (worker recupera lembretes atrasados até 2 h, sem rajada). O canal fica atrás de uma interface (porta) para trocar pela Meta Cloud API oficial na versão oficial sem reescrever o domínio.
- Conversão mínima do piloto: 10%.

## Regras de produto que o código deve respeitar
- Nesta fase (WhatsApp não oficial): **nenhum dado de saúde**. Não perguntar diagnóstico, remédio nem humor. A "bateria do dia" (baixa, média ou cheia) não é dado de saúde: é percepção do usuário, opcional, com consentimento de um toque, tratada como dado comum, atrás da flag `bateria_ativa` e apagada ao fim da fase como os demais dados (decisão do Joel). Quanto mais bateria a pessoa informa no início do dia, mais atividades a Tehia sugere.
- Nunca alegar que trata TDAH, melhora sintomas ou reduz medicação.
- Não guardar áudio: transcrever e descartar.
- Lembrete em até 3 toques (Fiz / Adiar 15 min / Hoje não); responder "Fiz" cancela os próximos toques. Pergunta com opções: no canal não oficial vai como **enquete** do WhatsApp, com resposta numerada (1/2/3) como reserva, porque botões são instáveis; no canal oficial vira botão. A resposta é interpretada por código, sem IA (mudança `desafio-ano-novo-2027`).
- Teto inteligente: 2 lembretes sem resposta seguidos → reduzir ritmo.
- Tom: acolhedor, sem culpa, frases curtas. Exemplos de conversa em `docs/etapa3_planoMVP.md` seção 3.3 e telas em `docs/telas/`.

## Convenções de código

- Escreva identificadores de código — variáveis, parâmetros, funções, métodos e classes — em inglês. Em Python, use `snake_case` para variáveis e funções, `PascalCase` para classes e `UPPER_SNAKE_CASE` para constantes.
- Escreva comentários e docstrings em pt-BR.

## Mapa dos documentos
- `docs/etapa3_planoMVP.md`: plano do MVP, riscos, checklist jurídico, ajustes (seção 13).
- `docs/etapa8_implementacaoMVP.md`: plano vigente da implementação, em ondas W0–W3, P1–P3 e F5.
- `docs/deploy_homeserver_coolify.md`: deploy, exposição e plano B.
- `docs/marca/`: logo e personagem da Tehia.
- `docs/custos_MVP_WhatsApp.xlsx`: custos e ponto de equilíbrio.

## Fluxo de especificação (OpenSpec)
- Mudanças de comportamento passam pelo OpenSpec: `/openspec-propose "ideia"` → revisar `openspec/changes/<nome>/` → `/openspec-apply-change` → `/openspec-archive-change`. Para explorar antes: `/openspec-explore`.
- Specs vigentes em `openspec/specs/`; contexto e regras em `openspec/config.yaml`. CLI: `openspec list`, `openspec show`, `openspec validate`.
