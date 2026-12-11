# Tehia

Secretária digital no WhatsApp para adultos com TDAH no Brasil. Fundador: Joel (prefere pt-BR). Responda sempre em pt-BR.

## Estado (07/12/2026)
- Planejamento completo em `docs/`. Implementação do MVP começando agora.
- Decisão de stack (07/12): **base em Python**, não n8n. FastAPI (webhook) + Postgres (fila simples de lembretes) + Evolution API (WhatsApp não oficial, só nesta fase) + Docker Compose no homeserver do Joel, gerenciado pelo **Coolify** (deploy a cada push na `main`). Ver `docs/deploy_homeserver_coolify.md`: WhatsApp sem webhook público (rede interna), Cloudflare Tunnel só para landing/admin, backup a cada 6 h, plano B para queda de luz/internet (worker recupera lembretes atrasados até 2 h, sem rajada). O canal fica atrás de uma interface (porta) para trocar pela Meta Cloud API oficial em janeiro sem reescrever o domínio.
- Conversão mínima do piloto: 10%.

## Regras de produto que o código deve respeitar
- Nesta fase (WhatsApp não oficial): **nenhum dado de saúde**. Não perguntar diagnóstico, remédio nem humor.
- Nunca alegar que trata TDAH, melhora sintomas ou reduz medicação.
- Protocolo de crise fixo, sem IA: palavras-chave → mensagem com CVV 188 e SAMU 192, pausa lembretes, alerta para revisão humana.
- Não guardar áudio: transcrever e descartar.
- Lembrete em até 3 toques (Fiz / Adiar 15 min / Hoje não); responder "Fiz" cancela os próximos toques. Respostas numeradas (1/2/3), porque botões são instáveis na conexão não oficial.
- Teto inteligente: 2 lembretes sem resposta seguidos → reduzir ritmo.
- Tom: acolhedor, sem culpa, frases curtas. Exemplos de conversa em `docs/etapa3_planoMVP.md` seção 3.3 e telas em `docs/telas/`.

## Mapa dos documentos
- `docs/projetoTDH.md`: pesquisa, modelo de negócio, concorrentes, BeConfident e go-to-market.
- `docs/etapa3_planoMVP.md`: plano do MVP, riscos, checklist jurídico, ajustes (seção 13).
- `docs/etapa8_implementacaoMVP.md`: plano vigente da implementação (F1 a F5).
- `docs/arquitetura/motor_arquitetura.md`: arquitetura de referência (C4, ADRs). Escrita para TypeScript; a decisão de 07/12 trocou para Python, o resto vale.
- `docs/pesquisa/`: evidências clínicas, vertente de psicólogos, síntese de decisão (`sintese_decisao.md`), riscos e oportunidades, Meu Assessor, acompanhamento TDAH.
- `docs/deploy_homeserver_coolify.md`: deploy, exposição, backup e plano B.
- `docs/marca/`: logo e personagem da Tehia.
- `docs/custos_MVP_WhatsApp.xlsx`: custos e ponto de equilíbrio.

## Fluxo de especificação (OpenSpec)
- Mudanças de comportamento passam pelo OpenSpec: `/openspec-propose "ideia"` → revisar `openspec/changes/<nome>/` → `/openspec-apply-change` → `/openspec-archive-change`. Para explorar antes: `/openspec-explore`.
- Specs vigentes em `openspec/specs/`; contexto e regras em `openspec/config.yaml`. CLI: `openspec list`, `openspec show`, `openspec validate`.
