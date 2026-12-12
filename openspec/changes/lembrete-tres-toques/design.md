# Design

## Context

As regras de produto e o cenário de indisponibilidade estão em `docs/etapa8_implementacaoMVP.md` §2 e `docs/deploy_homeserver_coolify.md` §5. O fluxo deve usar a fila persistente e as portas já planejadas, nunca contornar o motor. A resposta “Fiz” também pode alimentar TD-01, mas a pontuação permanece responsabilidade daquele card.

## Goals / Non-Goals

**Goals:**
- Tornar cada ocorrência idempotente, limitada a três envios e cancelável por “Fiz”.
- Recuperar apenas ocorrências elegíveis, com idade calculada pelo horário original e sem rajadas.
- Aplicar o teto de dois lembretes consecutivos sem resposta sem linguagem de culpa.
- Garantir que crise pausa os lembretes antes de qualquer mensagem proativa.

**Non-Goals:**
- Redesenhar `CanalPort`, `FilaPort`, MC-18 ou a persistência-base de agendamentos.
- Fixar parâmetros de cadência no código ou decidir valores operacionais pelo Joel.
- Executar chamadas de IA para interpretar resposta ou decidir crise.

## Decisions

### 1. Uma ocorrência, no máximo três envios

Cada lembrete mantém seu identificador de ocorrência e contador de envios. Resposta “Fiz” conclui a ocorrência e cancela toda chave de envio ainda pendente; duplicatas de evento não geram envio ou conclusão repetida. Os três envios referem-se ao total da ocorrência, inclusive se houver adiamento.

Alternativa descartada: contar somente os envios da agenda original, permitindo que cada adiamento crie envios ilimitados. Isso contradiz o limite de três toques.

### 2. Respostas fechadas, sem IA

“Fiz”, “Adiar 15 min” e “Hoje não” são opções da pergunta; resposta numerada (1/2/3) permanece reserva quando a enquete não estiver disponível. A resposta é resolvida pelo identificador/pergunta aberta, por código. “Adiar 15 min” desloca o próximo envio elegível em 15 minutos, sem exceder três envios; “Hoje não” encerra os envios da ocorrência no dia local.

Alternativa descartada: pedir à IA que classifique texto livre como resposta do lembrete. Texto livre segue a cascata normal do motor.

### 3. Teto após duas ausências consecutivas

Duas ocorrências consecutivas sem resposta ativam redução de ritmo, registrada de modo determinístico e aplicada a envios futuros. O parâmetro é configurável pelo gerenciamento do sistema. Sem configuração válida, o recurso não pode ser ativado; nenhum valor estimado fica embutido no código.

Alternativa descartada: inventar intervalo ou quantidade de lembretes reduzidos como padrão de produto ou exigir novo deploy para ajustar a política.

### 4. Recuperação limitada e sem rajada

Ao reconciliar a fila depois de uma indisponibilidade, comparar o horário devido com o relógio do worker. Enviar somente lembretes ainda válidos com atraso de até 2 h; os mais antigos são marcados como expirados e não enviados. A reconciliação é idempotente e nunca reproduz toques já enviados. O espaçamento operacional entre vários lembretes elegíveis é configurável pelo gerenciamento do sistema; sem valor válido, a recuperação permanece desativada em vez de liberar rajada.

Alternativa descartada: liberar todos os jobs vencidos imediatamente ou deslocar atrasos acima de 2 h para o próximo check-in; ambas contrariam o plano B vigente.

### 5. Crise tem precedência

A guarda de crise existente interrompe o fluxo normal, pausa lembretes e envia apenas o protocolo fixo com CVV 188 e SAMU 192, além do alerta humano. Nenhuma IA participa dessa decisão e nenhum envio de lembrete pode ocorrer enquanto a pausa estiver ativa.

## Risks / Trade-offs

- Corrida entre resposta e disparo pode enviar toque indevido; verificar estado e registrar envio atomicamente/idempotentemente antes do efeito externo.
- A redução de ritmo sem parâmetro aprovado não deve ser ativada; seu default é conservador e bloqueia ativação, não falha para maior frequência.
- A janela de recuperação reduz perda de lembretes, mas pode omitir ocorrências antigas; informar isso de forma neutra no fluxo operacional, sem reproduzir rajadas.

## Configuration

Os parâmetros de redução após duas ausências e espaçamento de recuperação são governados por `gerenciamento-configuracoes-operacionais`. Antes do painel de janeiro, podem ser definidos pelo mecanismo operacional de configuração S9 (`ConfiguracaoPort`, tabela SQL ou ambiente), com validação e registro de alteração.
