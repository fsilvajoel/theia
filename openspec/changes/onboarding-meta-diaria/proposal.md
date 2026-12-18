# Meta diária no fim do onboarding (D3)

## Problema
O onboarding (`modulos/usuarios/fluxos/onboarding.py`) termina após consentimento, nome e horário. A decisão D3 troca a pergunta das metas de 2027 no dia 1 pela meta diária, mas o fluxo não pergunta meta nenhuma. A meta só aparece no check-in (`PerguntaMetaSQL`), o que deixa o dia 1 sem meta.

## Resultado esperado
- Depois do horário, a Tehia pergunta a meta diária em pontos, com o padrão (`META_PADRAO`) como sugestão e opção de pular.
- Valor inválido repete a pergunta com limite de tentativas, como no passo do horário.
- A meta escolhida vale já para o dia 1; pular usa o padrão.
- A mensagem "concluído" sai depois dessa pergunta.

## Migração
Nenhuma prevista (usa `dias.meta`). Se precisar de coluna, faixa B (0025-0030).
