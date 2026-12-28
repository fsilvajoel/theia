# PRD: conector da Tehia com o Muse

_Rascunho. Decisões de produto ficam com o Joel. Legenda: [C] confirmado em fonte pública; [H] hipótese não confirmada._

_Documento de origem, anterior à implementação. O que foi construído está em [conector-muse.md](../conector-muse.md) e na change `conector-muse-gamificacao`. O público atual é o geral, não só quem tem TDAH._

## 1. Resumo e problema

O **Muse** é o agente pessoal de IA da Meta, lançado no Brasil em dezembro de 2026, para maiores de 18 anos, com conversa também pelo WhatsApp [C]. Ele age em nome do usuário (e-mails, reservas, compras) e conversa com serviços de parceiros por **conectores** [C].

Hipótese de valor: o adulto com TDAH que já usa o Muse como "assistente de tudo" poderia ter a Tehia (captura de tarefas, lembretes em até 3 toques, "bateria do dia") dentro dele, sem trocar de conversa nem decorar comandos. Para quem tem TDAH, cada app ou conversa extra é atrito.

Problema que a feature resolve: hoje a Tehia só alcança quem inicia conversa com o número dela. O conector abriria um segundo ponto de entrada (o assistente que a pessoa já usa) e permitiria que o Muse leia e crie tarefas e lembretes da Tehia.

Esta feature é **exploratória**. Antes de qualquer código, validar elegibilidade e política (seção 6 e 8).

## 2. Objetivos e não objetivos

**Objetivos**
- O1. Permitir que o usuário, pelo Muse, crie uma tarefa/lembrete na Tehia e consulte "o que tenho hoje".
- O2. Manter o domínio da Tehia (tarefas, lembretes, tom) como única fonte da verdade; o Muse é só um canal ou cliente.
- O3. Respeitar as regras de produto: tom acolhedor, sem culpa, frases curtas.
- O4. Poder ser desligado por flag sem afetar o fluxo atual pelo Evolution/Meta Cloud API.

**Não objetivos**
- N1. Nenhum dado de saúde passa pelo conector. A "bateria do dia" não é dado de saúde: é percepção do usuário, opcional, tratada como dado comum e pode passar pelo conector, atrás de `bateria_ativa` (ver RNF-03).
- N2. Nenhum trabalho de protocolo de crise (fora desta entrega).
- N3. Não alegar tratar TDAH nem mexer em medicação, em nenhum texto devolvido ao Muse.
- N4. Não guardar áudio: se o Muse entregar voz, transcrever e descartar; preferir só texto.
- N5. Não substituir o canal WhatsApp da Tehia nem a migração para a Meta Cloud API.
- N6. Não construir marketplace, painel novo nem pagamento dentro do Muse.

## 3. Como pode funcionar

### 3.1 O que se sabe do Muse
- [C] Disponível em iOS, Android, muse.ai e WhatsApp (e Messenger/Instagram); 18+; gratuito com limite semanal e planos pagos.
- [C] Roda numa "Muse Secure VM" na nuvem que guarda credenciais dos serviços conectados; o usuário aprova ações sensíveis.
- [C] Há mais de 20 parceiros locais no lançamento brasileiro (compras, viagens, beleza etc.); a lista fica nas configurações e é liberada aos poucos. O texto oficial **não menciona** API, MCP nem programa de desenvolvedores.
- [Parcial] Fontes de imprensa e blogs apontam um programa de conectores de terceiros (portal em muse.ai/platform, conectores via MCP, revisão funcional, de segurança e jurídica pela Meta; exemplo: conector da Zapier). Não consegui abrir a página oficial do programa; tratar como **não confirmado oficialmente** [H].
- [H] Se o conector é por MCP/OAuth, a Tehia expõe um servidor MCP com poucas ferramentas e cada usuário autoriza a própria conta.
- [H] Limites de uso, custo para o parceiro, critério de aceitação e se um conector de lembretes/saúde-adjacente é aceito: desconhecidos.

### 3.2 Fluxo de ponta a ponta (alvo)

```
Usuário ──(texto/voz)──> Muse (WhatsApp ou app)
                           │ decide chamar o conector "Tehia" (com aprovação do usuário)
                           ▼
              Servidor de conector da Tehia (MCP/HTTPS, autenticado por OAuth do usuário)
                           │ traduz a chamada em caso de uso do domínio
                           ▼
        Domínio Tehia (captura, tarefas, lembretes)  ──> Postgres
                           │ lembrete vence
                           ▼
        CanalPort ──> Evolution (hoje) / Meta Cloud API (versão oficial) ──> WhatsApp da Tehia
```

O que cada lado faz:
- **Muse:** entende o pedido em linguagem natural, pede aprovação, chama a ferramenta, mostra a resposta.
- **Conector Tehia:** autentica, valida, aplica consentimento e flags, chama casos de uso, devolve texto curto no tom da Tehia.
- **Domínio Tehia:** regras de lembrete (3 toques, teto inteligente), sem IA para interpretar respostas.
- **Entrega do lembrete:** continua pelo número da Tehia via `CanalPort`; o Muse não dispara lembretes (ele não é canal de saída confiável nem garantido).

### 3.3 Onde fica a porta de canal
A porta existente é `CanalPort` (`src/tehia/shared/portas/canal.py`): `enviar_texto`, `enviar_imagem`, `perguntar` e `normalizar`. O conector **não** deve ser um `CanalPort` na opção recomendada, porque o Muse é chamador (cliente) e não pipe de mensagens. Ele entra como **adaptador de entrada** novo ao lado do webhook Evolution (nova rota/app em `src/tehia/apps/api/`), reaproveitando os mesmos casos de uso. Só nas opções B e C o Muse viraria um canal (implementação de `CanalPort`), exigindo estender a porta (identidade do remetente, sem `perguntar` por enquete).

## 4. Opções de arquitetura

### Opção A: Tehia como conector (servidor MCP) do Muse, só tarefas
Servidor MCP/HTTPS com 3 a 4 ferramentas: `criar_tarefa`, `listar_hoje`, `concluir_tarefa`, `adiar_lembrete`. Lembretes seguem saindo pelo WhatsApp da Tehia.
- Prós: menor superfície; sem dado de saúde; reaproveita domínio; reversível por flag; combina com o jeito "gerencial" do Muse.
- Contras: depende de a Meta aceitar o conector; usuário precisa ter Muse e vincular conta; experiência dividida (cria no Muse, lembra no WhatsApp da Tehia).
- Custo: baixo a médio (servidor, OAuth, vínculo de conta, testes). Sem custo por mensagem.
- Risco: médio (aprovação e política da Meta; identidade/vínculo entre conta Muse e telefone da Tehia).
- Dependências: programa de conectores aberto a nós [H]; revisão de segurança; política de privacidade e termos; vínculo por código de uso único enviado no WhatsApp.

### Opção B: Muse como canal extra da Tehia (conversa completa dentro do Muse)
A Tehia conversa por inteiro (onboarding, captura, lembretes, ranking) como "espaço" ou agente dentro do Muse; o Muse faz a ponte de mensagens.
- Prós: um só lugar para o usuário; potencial de aquisição.
- Contras: perde controle de tom e de tempo (o Muse reescreve e decide quando chamar); não há garantia de push para lembrete; superfície grande para consentimento e dado de saúde; risco alto de ser visto como assistente de uso geral.
- Custo: alto (nova porta, estados de conversa, testes).
- Risco: alto (política, qualidade do lembrete, privacidade).
- Dependências: Muse oferecer entrega proativa a terceiros [H, não confirmado]; todas da opção A.

### Opção C: Integração via WhatsApp entre os dois números (não oficial, sem programa)
Sem conector oficial: o usuário encaminha mensagens do Muse para a Tehia, ou a Tehia fala com o número do Muse por automação de conta.
- Prós: sem dependência de aprovação; zero desenvolvimento no lado Muse.
- Contras: frágil; automação de conta pode violar termos do WhatsApp e do Muse; sem identidade confiável; experiência ruim.
- Custo: baixo no início, alto em suporte.
- Risco: muito alto (banimento do número da Tehia, LGPD).
- Dependências: nenhuma formal. **Não recomendada.**

### Opção D: Tehia consome o Muse (Muse como "cérebro" ou fonte)
A Tehia chama a Meta Model API (modelos Muse Spark) no lugar de OpenRouter, para quebrar tarefas e responder.
- Prós: não depende de conector; é só troca de provedor de IA (já há `IaPort`).
- Contras: não é um conector com o assistente; custo e privacidade a avaliar; muda a decisão da ADR 0011.
- Custo: baixo a médio (pagamento por token).
- Risco: baixo a médio (dados pessoais saindo para a Meta; precisa de base legal e aviso).
- Dependências: acesso à Model API [H quanto a Brasil e preço].
- Observação: não atende o objetivo desta feature; fica como alternativa lateral.

### Quadro comparativo

| Opção | Valor para o usuário | Esforço | Risco | Depende da Meta aprovar |
|---|---|---|---|---|
| A. Conector MCP de tarefas | médio | baixo/médio | médio | sim |
| B. Canal completo no Muse | alto, incerto | alto | alto | sim, mais |
| C. Ponte não oficial | baixo | baixo | muito alto | não |
| D. Muse como provedor de IA | nenhum direto | baixo | baixo/médio | só acesso à API |

## 5. Recomendação

**Opção A, em duas etapas.**
1. **Etapa 0 (sem código, 1 a 2 semanas):** checar no portal oficial do Muse se existe programa, requisitos e política para conectores de terceiros; ler os termos da WhatsApp Business (a regra de janeiro de 2026 que veda chatbots de uso geral não atinge a Tehia, que é assistente de tarefas específico, mas vale confirmar o texto atual); responder às perguntas da seção 8. Decidir seguir ou arquivar.
2. **Etapa 1 (só se a Etapa 0 passar):** conector somente de tarefas, atrás da flag `muse_ativo`, com vínculo de conta por código de uso único.

Justificativa: é a opção de menor risco e menor esforço que entrega valor real, não toca em dado de saúde, mantém lembrete no canal próprio (que é o produto) e preserva a troca Evolution para Meta Cloud API. Opções B e C aumentam risco sem garantia de entrega do lembrete.

Momento: o congelamento e o Desafio não incluem este item; entra depois, atrás de flag.

## 6. Riscos e mitigações

| Risco | Mitigação |
|---|---|
| Meta não aceita conector de terceiros ou muda regras [H] | Etapa 0 antes de construir; flag; núcleo da Tehia independente do Muse |
| Política de IA no WhatsApp (uso geral vetado desde 15/01/2026, segundo imprensa) | Tehia é assistente de escopo fechado; não oferecer conversa aberta no Muse; revisar termos antes |
| Privacidade e LGPD: nomes, telefones e tarefas passam por terceiro | Dados mínimos; consentimento específico para o Muse; política de privacidade atualizada; sem logs com texto de tarefa |
| Dado de saúde vazar pelo Muse (humor, remédio em texto livre) | Filtro que recusa e não armazena conteúdo de saúde vindo do Muse; texto da tarefa não é analisado para saúde |
| Muse (IA) escreve algo que alegue tratar TDAH | Ferramentas devolvem texto fixo da Tehia; descrição do conector sem alegação clínica |
| Dependência de terceiro e indisponibilidade | Lembretes saem pelo canal próprio; falha do Muse não derruba nada |
| Identidade: vincular o usuário Muse ao telefone da Tehia | Código de uso único via WhatsApp da Tehia; revogação a qualquer momento |
| Custo | Sem custo por mensagem no conector; medir chamadas; limite por usuário |
| Público vulnerável e menores | Exigir 18+ (o Muse já exige); sem coleta extra |
| Sobrecarga e culpa (muitos avisos) | Teto inteligente continua valendo; sem notificação via Muse |

## 7. Requisitos

### Funcionais
- RF-01. O usuário vincula sua conta do Muse à Tehia com código de uso único enviado pelo WhatsApp da Tehia, com consentimento explícito.
- RF-02. Pelo Muse, o usuário cria uma tarefa (com horário opcional) e a Tehia a registra como se viesse do WhatsApp.
- RF-03. Pelo Muse, o usuário lista "o que tenho hoje" e recebe lista curta (até 5 itens, frases curtas).
- RF-04. Pelo Muse, o usuário marca tarefa como feita ou adia 15 minutos; "Fiz" cancela os próximos toques.
- RF-05. Os lembretes continuam saindo pelo canal da Tehia (`CanalPort`), com no máximo 3 toques e teto inteligente.
- RF-06. O usuário desvincula o Muse a qualquer momento (pelo WhatsApp da Tehia ou pelo Muse); os tokens são revogados.
- RF-07. A flag `muse_ativo` desliga o conector sem afetar os demais fluxos.
- RF-08. Pedidos fora do escopo (conversa aberta, saúde, medicação, crise) recebem resposta padrão curta redirecionando para o WhatsApp da Tehia, sem processar o conteúdo.
- RF-09. Pedido de exclusão de dados (LGPD) apaga também o vínculo e o histórico do conector.

### Não funcionais
- RNF-01. Autenticação por OAuth por usuário; tokens de curta duração; segredos só em variáveis de ambiente, nunca no repositório.
- RNF-02. Cada chamada é idempotente e deduplicada (mesma regra do ADR 0023).
- RNF-03. Nenhum campo de saúde é lido, devolvido ou registrado pelo conector. A bateria do dia não é campo de saúde: é percepção do usuário, tratada como dado comum, atrás de `bateria_ativa`.
- RNF-04. Nenhum áudio é guardado; se houver voz, transcrever e descartar.
- RNF-05. Logs sem texto de tarefa e sem telefone em claro.
- RNF-06. Tom: acolhedor, sem culpa, frases curtas, sem alegação terapêutica.
- RNF-07. Limite de chamadas por usuário e por minuto; resposta em até 3 s no p95 para criar/listar tarefas.
- RNF-08. Tipagem forte (sem `any`), testes de domínio com Postgres real, `make verificar` verde antes de qualquer merge.
- RNF-09. Falha do conector não pode atrasar nem perder lembretes.
- RNF-10. Conformidade com a política do programa de conectores da Meta e com LGPD (base legal e aviso específico).

### Critérios de aceite
- CA-01 (RF-01, RF-06). Vincular e desvincular funciona e, depois de desvincular, qualquer chamada do Muse retorna não autorizado.
- CA-02 (RF-02). Criar tarefa pelo Muse gera o mesmo registro e o mesmo lembrete que criar pelo WhatsApp.
- CA-03 (RF-03, RF-04). Listar, concluir e adiar refletem no estado e cancelam toques pendentes.
- CA-04 (RF-07, RNF-09). Com a flag desligada, o conector responde indisponível e os lembretes seguem normais.
- CA-05 (RF-08, RNF-03). Entradas com palavras de saúde, remédio ou crise não geram armazenamento nem resposta clínica.
- CA-06 (RNF-05). Revisão de logs de teste não mostra telefone, texto de tarefa nem segredo.
- CA-07 (RNF-07). Teste de carga leve cumpre o p95.
- CA-08 (Etapa 0). Existe registro por escrito da resposta da Meta (aceita ou não), antes de qualquer implementação.

## 8. Perguntas em aberto para o Joel

1. Seguir com a Etapa 0 (só pesquisa e contato com o programa do Muse) ou arquivar até depois do Desafio?
2. Aceita a recomendação da opção A (só tarefas) ou quer testar valor com a opção B mais ambiciosa?
3. A Tehia pode ser descrita no Muse como assistente de tarefas e lembretes, sem citar TDAH no texto do conector, para reduzir risco de enquadramento como saúde?
4. Quem solicita a participação no programa da Meta (conta de empresa/CNPJ da Tehia)? Já existe conta Meta Business verificada?
5. O vínculo por código de uso único via WhatsApp é aceitável, ou prefere login web (exige tela nova)?
6. Há limite de orçamento ou prazo para esse piloto? Depende do resultado do beta?
7. Usar o Muse como provedor de IA (opção D) deve ser avaliado em separado, ou fica fora?
8. O consentimento LGPD do Muse entra no onboarding atual ou como termo adicional na hora do vínculo?

## 9. Fontes consultadas

- Meta, "Muse, o agente pessoal de IA da Meta, chega ao Brasil": https://about.fb.com/br/news/2026/12/muse-o-agente-pessoal-de-ia-da-meta-chega-ao-brasil/
- Meta, "Conheça o Muse" (lançamento): https://about.fb.com/br/news/2026/09/conheca-o-muse-o-primeiro-agente-de-ia-pessoal-do-mundo-feito-para-todos/
- Tecnoblog, Muse no Brasil: https://tecnoblog.net/noticias/meta-peita-chatgpt-e-libera-agente-24x7-de-graca-no-brasil/
- Tecnoblog, como tirar o Muse do WhatsApp: https://tecnoblog.net/responde/como-tirar-o-muse-do-whatsapp/
- Conectores de terceiros (imprensa e blogs, não oficiais): https://cryptobriefing.com/meta-muse-developer-connector-api-access/ , https://runtimewire.com/article/meta-opens-muse-connectors-developers , https://parallel.ai/articles/meta-muse-custom-integrations , https://zapier.com/blog/zapier-connector-in-muse/
- TechCrunch, anúncios do Muse (23/09/2026): https://techcrunch.com/2026/09/23/everything-new-coming-to-metas-ai-agent-muse/
- TechCrunch, WhatsApp veta chatbots de uso geral: https://techcrunch.com/2025/10/18/whatssapp-changes-its-terms-to-bar-general-purpose-chatbots-from-its-platform
- Respond.io, política de chatbots do WhatsApp: https://respond.io/blog/whatsapp-chatbot-policy-2026
- Documentos internos: `CLAUDE.md`, `docs/etapa3_planoMVP.md` (3.3 e 13), `docs/deploy_homeserver_coolify.md`, `src/tehia/shared/portas/canal.py`.
