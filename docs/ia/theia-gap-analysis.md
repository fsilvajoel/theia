# Arquitetura atual

O Theia adota um monólito modular em Python. FastAPI recebe webhooks e o worker processa mensagens e tarefas agendadas no mesmo repositório, com PostgreSQL como persistência central e Procrastinate como mecanismo de fila.

A arquitetura é organizada em quatro grandes conjuntos:

- `apps`: composição da API e do worker.
- `modulos`: módulos de negócio como conversa, crise, usuários, captura, lembretes e pontuação.
- `shared`: contratos de domínio, máquina de estados, ações, resultados e portas compartilhadas.
- `adaptadores`: implementações de banco, Evolution, fila e futuras integrações externas.

O desenho atual separa entradas e efeitos externos por portas. Fluxos são descritos como máquinas por passos que recebem uma entrada, o estado atual e o contexto temporal, e devolvem uma lista de ações. O executor separa a fase transacional da fase de efeitos externos.

O canal Evolution já possui normalização de texto e áudio, deduplicação por identificador externo e enfileiramento assíncrono. PostgreSQL guarda o estado da conversa, ações executadas, mensagens recebidas e eventos de domínio.

A intenção arquitetural inclui uma IA limitada a tarefas estruturadas, como extração de tarefas e transcrição. O IAPort e o TranscricaoPort já existem como contratos, mas os adaptadores concretos de OpenRouter, Groq e o sistema completo de extração ainda dependem de evolução conforme os cards planejados.

Existe uma distância entre documentação e implementação efetiva: muitos componentes descritos no motor de arquitetura e nos OpenSpec/planos estão especificados, mas ainda não aparecem como módulos ou adaptadores concretos no código atual.

# Pontos fortes

## Determinismo antes da IA

O projeto já define uma ordem de decisão coerente com a segurança do produto: crise, opção, comando, fluxo ativo, cadastro, regra, IA e fallback. Isso impede que o modelo exerça autoridade sobre riscos e ações críticas.

## Guardas de crise

O detector de crise é síncrono, puro e determinístico. Ele normaliza texto, encontra termos versionados e devolve somente um identificador do termo e uma versão da lista, sem propagar o texto original para logs ou para o modelo.

## Separação de efeitos

Fluxos não chamam canal, fila ou banco diretamente. Eles emitam ações declarativas como `EnviarTexto`, `Perguntar`, `SalvarEstado`, `Agendar`, `Pausar` e `RegistrarEvento`.

O executor transacional usa essa separação para persistir estado e eventos antes de executar efeitos externos. O desenho reduz acoplamento e cria uma unidade clara para idempotência e reconciliação.

## Estado pequeno e validado

O estado da conversa contém somente fluxo, passo, dados estruturados e datas de atualização e expiração. Os dados possuem limite de tamanho e tipos permitidos. Isso impede que o histórico bruto de mensagens seja usado como estado principal.

## Respostas localizadas por chave

O projeto separa texto do comportamento. Textos são definidos por chaves e variáveis em um catálogo TOML, não incorporados diretamente em ações ou fluxos.

## Contratos por porta

O domínio usa interfaces como canal, fila, IA, transcrição, crise, pausa, perguntas e eventos. Isso permite substituir provedores e testar os fluxos sem a infraestrutura real.

## Arquitetura orientada a invariantes

Há padrão de resultado tipado, agregação de erros, validações repetíveis e entidades com objetos de valor. A estratégia favorece falhas explícitas e evita exceções dispersas.

## Fluxo seguro de mensagens

A entrada passa por normalização, validação de remetente e identificador, deduplicação e enfileiramento antes do processamento. O canal só aceita texto ou áudio conhecido e ignora tipos não suportados.

# Limitações

## Ausência de um agente LLM efetivamente integrado

Os contratos `IAPort` e `TranscricaoPort` existem, mas não há neste momento uma implementação OpenRouter ou Groq no código. Não existe um prompt sistêmico único consolidado nem uma cadeia completa de nós geradores.

## O roteador não está implementado como componente ativo completo

Os tipos e contratos do motor existem, assim como a máquina de estados e um fluxo de referência. Porém, o fluxo real ainda depende do registro de fluxos, da composição do worker e da implementação do roteador descrita nos cards.

## Pouca cobertura efetiva de fluxos de produto

Atualmente há mais infraestrutura e especificações do que fluxos operacionais finais. Brain dump, check-in, lembrete, onboarding e comandos permanecem em partes planejadas ou exemplares, não como um motor completo conectado ao worker.

## Falta de memória conversacional rica

O estado guarda dados estruturados e nenhum histórico completo de mensagens. Isso é vantajoso para privacidade e contexto curto, mas ainda não existe uma estratégia clara para resumir contexto ou manter memória útil entre estados sem reabrir dados sensíveis.

## Contador de tentativas não está definido no estado atual

O projeto possui validação e TTL, mas não há um campo efetivo de contagem de ambiguidade, reformulação ou escalonamento. Isso limita a criação de política consistente para loops conversacionais.

## Contexto por fluxo ainda pode ficar excessivamente implícito

O estado contém somente dados de tamanho limitado e o passo atual. Dados necessários em cada etapa ainda podem depender da interpretação individual dos fluxos. Não existe, no estado atual, um catálogo formal de campos esperados por passo.

## Extração estruturada ainda não possui maturidade operacional

Os cards preveem Pydantic, limitação diária, pseudonimização e uma nova tentativa após JSON inválido. Esses controles existem como especificação, mas não como uma experiência comprovada no código.

## Confirmação ainda não foi centralizada em um padrão conversacional

Há ações `Perguntar` e exemplos de opções numeradas, mas não existe um padrão completo comprovado para resumir dados extraídos, pedir alteração e confirmar efeito externo antes da execução.

## Tratamento de erro não foi integrado em todas as camadas

O motor prevê erro genérico e limpeza de estado, mas não há uma política consolidada para falhas de IA, quota, timeout de fornecedor, persistência parcial ou inconsistência entre efeito local e externo.

## Histórico de prompts não possui governança explícita

Os textos estão centralizados no catálogo TOML, mas os prompts de IA ainda estão definidos principalmente em documentação e cards. Isso pode permitir que prompt, schema e texto evoluam sem o mesmo nível de rastreabilidade.

# Componentes equivalentes ao IclinicAgentAi

## Máquina de estados por fluxo

O Theia já possui `FluxoPorPassos` e estado persistido com fluxo e passo. Isso é equivalente à separação de etapas do IclinicAgentAi.

## Nós especializados

As ações e os métodos por passo representam nós especializados. A diferença é que os nós do Theia são orientados a dados estruturados e efeitos declarativos, em vez de chamadas diretas a serviços.

## Prompt por etapa

Os textos `pt_br.toml` são equivalentes aos prompts auxiliares do IclinicAgentAi para resposta ao usuário. Falta uma camada equivalente para prompts fechados de extração e classificação.

## Estado persistido com TTL

`EstadoConversa`, repositório PostgreSQL e TTL de 24 horas são equivalentes ao estado persistido no Redis do projeto de referência.

## Histórico limitado

IclinicAgentAi mantém até dez mensagens no histórico. O Theia preserva apenas dados estruturados, sem histórico conversacional. O modelo do Theia é mais seguro, mas exige estratégias mais explícitas de contexto resumido.

## Portas de provedores

O IclinicAgentAi possui interfaces para IA, clínica e mensagens. O Theia possui portas equivalentes para IA, canal, transcrição, identidade, pausa e eventos, além de guardar a intenção em contratos fortes.

## Casos de uso tipados

Os casos de uso do Theia representam entradas e saídas por objetos tipados e resultados. Isso corresponde aos casos de uso e DTOs Pydantic do projeto de referência.

## Confirmação antes da ação

IclinicAgentAi exige confirmação antes de agendar. O Theia já possui a ação `Perguntar` e os fluxos planejados prevêem confirmação antes de salvar ou alterar dados.

## Resposta rápida com processamento assíncrono

O webhook do Theia registra deduplicação e enfileira o processamento. IclinicAgentAi usa resposta HTTP rápida e background task. O Theia avança esse padrão com fila persistente e idempotência.

## Validação de dados estruturados

IclinicAgentAi valida CPF e telefone no domínio. O Theia valida estado, peso de tarefa e resultados estruturados por contratos próprios. A diferença principal é que os validadores do Theia ainda abrangem menos entidades de produto.

# Oportunidades de melhoria

## Completar a cadeia de roteamento por etapas

O roteador pode consolidar explicitamente os estados existentes: crise, opções abertas, comandos, fluxo ativo, cadastro, regra, IA e fallback. A cascata já está planejada e deve preservar a precedência determinística.

## Introduzir contexto estruturado por passo

Cada fluxo pode declarar quais dados estão presentes, quais faltam e qual validação deve ser aplicada antes de transitar. Isso combina o estado pequeno do Theia com a coleta explícita de dados do projeto de referência.

## Criar resumos de contexto controlados

Para fluxos mais longos, o estado pode guardar um resumo curto, objetivos pendentes e dados já validados. O histórico não precisa ser armazenado integralmente.

## Adotar prompts sistêmicos e auxiliares separados

O Theia pode manter um prompt-base de segurança e persona e combinar prompts específicos para extração de tarefas, classificação e quebra de tarefa. Os prompts podem depender de contextos como hora local e lista de dados já coletados.

## Padronizar limites de ambiguidade

O estado pode registrar número de tentativas por fluxo e passo. A partir de um limite, o sistema pode reformular a pergunta, apresentar opções ou encaminhar a intervenção humana.

## Consolidar um contrato de extração

Os dados extraídos pela IA podem usar esquemas Pydantic que validem descrição, prazo, peso e limites. Valores inválidos podem ser excluídos individualmente, enquanto o usuário recebe uma explicação estruturada.

## Separar geração de texto de criação de efeitos

A IA pode produzir candidatos estruturados, resumos ou opções. Os casos de uso devem decidir se há dados suficientes e executar persistência ou agendamento. A confirmação continua fora da responsabilidade direta do modelo.

## Padronizar confirmação antes de ações externas

Captura de tarefas, quebra de tarefa, cancelamento e reagendamento podem seguir o mesmo princípio: mostrar o que será feito, aceitar uma confirmação positiva ou permitir alteração.

## Acrescentar recuperação por degradação

Falha da IA pode levar a uma pergunta mais simples, a regras locais ou a uma resposta fixa. Falha de transcrição pode pedir nova captura ou texto. Falha externa pode ser registrada e reconciliada sem perder o estado.

## Usar o histórico de ações como auditoria

Os eventos já representam fatos de domínio sem texto livre. A evolução pode registrar decisões de rota, ambiguidades, tentativas e confirmações em dados estruturados adequados à observabilidade.

## Centralizar classificação de intenção como operação auxiliar

Quando o fluxo ativo não estiver claro, a classificação pode separar intenção de execução. O resultado deve ser limitado a uma lista conhecida e usado apenas como entrada do roteador.

## Padronizar DTOs por caso de uso

Entradas e saídas dos casos de uso podem concentrar descrição, dados coletados, validações, status da operação e metadados necessários para retry. Isso melhora consistência entre módulos.

## Consolidar o catálogo de textos e os prompts

A versão do fluxo, o schema da IA e o prompt usado podem formar um conjunto rastreável. Isso evita que mudanças em texto ou formato invalidem testes e contratos já existentes.

# Riscos técnicos

## IA assumir decisões críticas

Mesmo com a arquitetura determinística planejada, uma integração mal composta pode permitir que a IA altere estado, confirme ações ou ignore consentimentos. A fronteira entre linguagem e execução precisa permanecer explícita.

## Alucinação sobre estado externo

Uma resposta pode parecer concreta mesmo sem dados consultados em agenda, tarefas ou lembretes. Dados efetivos precisam continuar vindo de portas e casos de uso.

## Vazamento de dados sensíveis em prompts

Texto não pseudonimizado, dados pessoais ou áudio retidos podem violar privacidade e requisitos legais. Telefone, e-mail e nomes devem ser controlados antes do processamento.

## Expansão inadequada do estado

Colocar todo o histórico ou texto livre no estado pode superar os limites do modelo, aumentar custo e transformar dados temporários em registros permanentes.

## Divergência entre fluxo, prompt e schema

O prompt pode pedir uma estrutura que o Pydantic não aceita, ou o fluxo pode esperar dados que o modelo nunca fornece. As três superfícies devem evoluir com testes sincronizados.

## Risco de loop infinito

Mensagens ambíguas podem manter o usuário no mesmo passo sem progresso. O limite de tentativas e a estratégia de escalonamento são necessários antes da ativação ampla da IA.

## Risco de efeitos duplicados

Webhook, worker e chamadas externas podem ser reexecutados. Estado, perguntas, filas e efeitos precisam compartilhar chaves idempotentes além da deduplicação inicial da mensagem.

## Falha parcial entre sistemas

Uma tarefa pode ser persistida antes de um lembrete ser criado ou vice-versa. A separação por fases ajuda, mas ainda exige reconciliação e ações canceláveis.

## Dependência excessiva de fornecedor

OpenRouter, Groq e canais podem falhar ou mudar limites. Cada integração precisa de timeout, resposta degradada e possibilidade de substituição sem alteração do domínio.

## Implementação parcial de módulos planejados

O repositório apresenta especificações extensas que ainda não têm implementação completa. Pode haver divergência entre a documentação arquitetural, os cards OpenSpec e o comportamento efetivo no código.

## Complexidade crescente dos fluxos

A combinação de onboarding, captura, lembrete, crise, consentimento e múltiplas vertentes pode aumentar o número de estados e transições. Cada novo fluxo deve permanecer pequeno e registrado explicitamente.

## Ambiguidade em opções e respostas

Botões, enquetes e texto numerado podem produzir interpretações diferentes em canais distintos. A normalização precisa identificar a opção de forma inequívoca e descartar votos retirados ou substituídos.
