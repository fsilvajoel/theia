# Telas do produto (mockups)

Produto: **Tê** (nome provisório, o mesmo da persona do plano de MVP), secretária digital no WhatsApp para adultos com TDAH.
Todas as conversas usam uma interface de mensageiro genérica, com a faixa "Ilustração: conversa no WhatsApp", sem logo nem identidade visual oficial do WhatsApp. Nomes e dados são fictícios.

| Arquivo | O que mostra |
|---|---|
| 01_onboarding.png | Primeira conversa: consentimento LGPD em 4 linhas simples (Aceito/Ler mais), opcionais de saúde e relatório, horários de check-in e silêncio, conexão da Google Agenda só leitura. |
| 02_checkin_manha.png | Check-in das 8h com compromissos e até 3 tarefas, caminho "Hoje tô sem energia" (escolher uma só) e "o que falta hoje?". |
| 03_lembrete_escalonado.png | Lembrete em 1, 2 e 3 toques (Fiz / Adiar 15 min / Hoje não), aviso "saia em 20 min" vindo da agenda e teto inteligente que reduz o ritmo. |
| 04_brain_dump.png | Áudio vira lista confirmada por botões, "quebra isso" vira passos de minutos e captura rápida por texto. |
| 05_sequencia_sem_culpa.png | Resumo da semana "5 de 7 dias" com folga, reentrada sem culpa após dias parado e check-ins de remédio e humor só como registro. |
| 06_aliado.png | A usuária convida a mãe e escolhe o que ela vê; a mãe recebe só conquistas e manda um recado de volta. |
| 07_wrapped_mensal.png | Página e card de stories (9:16) com o mês em números, sem nenhum dado de saúde. |
| 08_pagina_paciente_web.png | Página web do paciente no celular: histórico, "meu mês" e resumo pré-consulta para mostrar na sessão. |
| 09_painel_profissional.png | Painel web da psicóloga (1440x900): pacientes com consentimento, adesão semanal, humor autorrelatado, notas privadas e exportar resumo, com aviso "dados autorrelatados, não diagnósticos". |
| 10_vitrine_vertentes.png | O mesmo motor em três vitrines (TDAH, mentor de concurso, personal trainer) e a tabela de módulos reaproveitados. |
| 11_landing_page.png | Landing page para psicólogos (1440 de largura, página inteira): proposta de valor, como funciona, frases seguras, preço R$19,90–29,90 com 14 dias grátis. |

Fontes editáveis (HTML/CSS sem dependências e scripts Python que os geram) em `fonte/`. Para regerar um PNG:
`google-chrome --headless=new --no-sandbox --disable-gpu --hide-scrollbars --window-size=1600,1000 --screenshot=saida.png file:///caminho/arquivo.html`
(1440x900 para o painel; 1440x2870 para a landing).
