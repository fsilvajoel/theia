# Design

## Context

MC-10 já prevê detector determinístico sem IA, normalização e lista `termos_v1.toml` marcada como rascunho até revisão de psicólogo. O requisito de crise é fixo: palavras-chave, mensagem com CVV 188 e SAMU 192, pausa de lembretes e alerta humano. Esta change formaliza quem revisa e como se controla a versão.

## Goals / Non-Goals

**Goals:**
- Exigir revisão por psicólogo identificado e aprovação registrada antes da ativação.
- Versionar a lista aprovada e ligar cada sinal à versão usada.
- Impedir release com falso negativo no corpus de avaliação aprovado; aceitar falsos positivos como custo explícito.
- Manter dados de teste sintéticos e protocolo de crise sem IA.

**Non-Goals:**
- Produzir a lista de termos ou substituir o julgamento do profissional.
- Provar detecção perfeita fora do corpus revisado.
- Alterar resposta fixa, fluxo de crise, alertas ou contatos de emergência.

## Decisions

### 1. Gate profissional bloqueante

Um psicólogo revisa e aprova a lista e o corpus de avaliação antes que uma versão deixe o estado de rascunho. O revisor e o responsável pelo corpus são configuráveis no gerenciamento do sistema; a aprovação registrada deve corresponder a uma revisão real e não pode ser inferida apenas pelo preenchimento dos campos.

Alternativa descartada: ativar a lista de rascunho e tratar a revisão como melhoria futura.

### 2. Versões imutáveis

Cada versão aprovada recebe identificador único, data, responsável, resumo das alterações e referência aos resultados dos testes. Alterações geram nova versão; eventos guardam apenas identificador da versão e termo técnico, sem o texto detectado.

Alternativa descartada: editar a lista aprovada in-place, o que impede auditoria de qual regra estava ativa.

### 3. Critério de aceite assimétrico

O corpus aprovado deve conter casos positivos e negativos sintéticos revisados pelo profissional. Falsos positivos são registrados e podem ser aceitos; qualquer falso negativo nesse corpus bloqueia aprovação e ativação até correção e nova revisão. Este critério não promete ausência absoluta de falsos negativos fora do corpus.

Alternativa descartada: uma métrica agregada que compense falso negativo com acertos em outros exemplos.

### 4. Protocolo fixo e sem IA

Uma detecção aprovada continua acionando a resposta fixa CVV 188/SAMU 192, pausa lembretes e alerta humano. A classificação e o protocolo não chamam IA nem podem ser desligados por flag.

Alternativa descartada: delegar desempate ou aconselhamento ao modelo de linguagem.

## Risks / Trade-offs

- A disponibilidade do psicólogo é bloqueadora para ativação; usar rascunho como produção não é alternativa aceitável.
- O corpus tem limites e não representa toda formulação possível; revisão, monitoramento humano e protocolo fixo continuam necessários.
- A documentação de revisão não deve registrar conversa real ou informação pessoal.

## Configuration

Os campos de revisor, responsável pelo corpus e referência da aprovação são administrados por `gerenciamento-configuracoes-operacionais`. Se estiverem ausentes, a lista permanece em rascunho e não pode ser ativada. Configurar identidade não substitui a revisão profissional.
